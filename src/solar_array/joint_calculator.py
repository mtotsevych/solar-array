"""Joint calculation.

A *joint* is a connector required between two side-by-side panels whose
horizontal gap is strictly less than
``JointConstraints.horizontal_gap_threshold``.

Each such horizontal seam produces two candidate joints — one at the top
edge of the row of panels and one at the bottom edge. Candidate joints from
two adjacent rows that line up at the same ``x`` are merged into a single
shared joint (the "up to 4 panels" case from the spec) when the vertical
gap between rows is below ``JointConstraints.vertical_gap_threshold``. The
merged joint's ``y`` is the midpoint of the merged cluster.
"""

from __future__ import annotations

from dataclasses import dataclass

from solar_array.config import JointConstraints
from solar_array.layout import group_into_rows
from solar_array.models import Panel, Point

# Tolerance used to group candidate joints by x-coordinate. Two seams from
# different rows are considered "at the same x" if their seam centres differ
# by less than this value. Keeps floating-point noise from blocking a merge.
_X_GROUP_TOLERANCE: float = 1e-6


@dataclass(frozen=True, slots=True)
class _Seam:
    """A horizontal seam between two adjacent panels in a single row."""

    x_center: float
    y_top: float
    y_bottom: float


class JointCalculator:
    """Calculates unique joint center positions between panels."""

    def __init__(self, constraints: JointConstraints) -> None:
        self._constraints = constraints

    def calculate(self, panels: list[Panel]) -> list[Point]:
        """Return all unique joint center positions for ``panels``."""
        rows = group_into_rows(panels)
        seams = self._find_seams(rows)
        candidates = self._seams_to_candidate_joints(seams)
        return self._merge_close_joints(candidates)

    # Internal

    def _find_seams(self, rows: list[list[Panel]]) -> list[_Seam]:
        """Find every horizontal seam in every row."""
        threshold = self._constraints.horizontal_gap_threshold
        seams: list[_Seam] = []
        for row in rows:
            for left, right in zip(row, row[1:], strict=False):
                gap = right.left - left.right
                # Negative gap == panels overlap — that is a layout error,
                # not a joint situation. We treat it as "no joint".
                if 0 <= gap < threshold:
                    seams.append(
                        _Seam(
                            x_center=(left.right + right.left) / 2.0,
                            # When the two panels in the seam have slightly
                            # different y / height, the joint sits in the
                            # shared vertical band of the panels.
                            y_top=max(left.top, right.top),
                            y_bottom=min(left.bottom, right.bottom),
                        )
                    )
        return seams

    def _seams_to_candidate_joints(self, seams: list[_Seam]) -> list[Point]:
        """Each seam contributes two candidate joints (top + bottom corner)."""
        candidates: list[Point] = []
        for seam in seams:
            candidates.append(Point(x=seam.x_center, y=seam.y_top))
            candidates.append(Point(x=seam.x_center, y=seam.y_bottom))
        return candidates

    def _merge_close_joints(self, candidates: list[Point]) -> list[Point]:
        """Merge candidate joints that share an x and have neighbouring ys."""
        if not candidates:
            return []

        # Group by x using a small tolerance. We use a representative x
        # (the average of the cluster) so floating noise can't separate
        # otherwise-identical seam x values.
        sorted_by_x = sorted(candidates, key=lambda p: (p.x, p.y))
        x_groups: list[list[Point]] = [[sorted_by_x[0]]]
        for p in sorted_by_x[1:]:
            if abs(p.x - x_groups[-1][-1].x) <= _X_GROUP_TOLERANCE:
                x_groups[-1].append(p)
            else:
                x_groups.append([p])

        merged: list[Point] = []
        vertical_threshold = self._constraints.vertical_gap_threshold

        for group in x_groups:
            # Representative x is the average within the cluster.
            x_rep = sum(p.x for p in group) / len(group)
            ys = sorted(p.y for p in group)
            cluster: list[float] = [ys[0]]
            for y in ys[1:]:
                if y - cluster[-1] < vertical_threshold:
                    cluster.append(y)
                else:
                    y_avg = sum(cluster) / len(cluster)
                    merged.append(Point(x=x_rep, y=y_avg))
                    cluster = [y]
            y_avg = sum(cluster) / len(cluster)
            merged.append(Point(x=x_rep, y=y_avg))

        merged.sort(key=lambda p: (p.y, p.x))
        return merged
