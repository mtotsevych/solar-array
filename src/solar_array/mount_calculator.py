"""Mount (structural support) calculation.

Mounts attach panels to rafters. For each continuous segment of panels we:

1. Collect every rafter position that lies inside the *valid* x-range of a
   panel — i.e. at least ``edge_clearance`` away from both vertical edges.
2. Validate the resulting set against:
   * the *cantilever limit* at the segment's leftmost / rightmost edges, and
   * the *span limit* between consecutive supports on a single panel.

The y-coordinate of every mount is set to the top edge of the panel it sits
on. The choice is made explicitly: the task only constrains the *x* of each
mount, so picking a single deterministic ``y`` per mount keeps the output
unambiguous.
"""

from __future__ import annotations

from solar_array.config import JointConstraints, MountConstraints
from solar_array.exceptions import InvalidPanelError
from solar_array.layout import group_into_rows, split_into_segments
from solar_array.models import Panel, Point
from solar_array.rafters import RafterGrid


class MountCalculator:
    """Calculates mount positions for a list of panels."""

    def __init__(
        self,
        rafters: RafterGrid,
        mount_constraints: MountConstraints,
        joint_constraints: JointConstraints,
    ) -> None:
        self._rafters = rafters
        self._mount_constraints = mount_constraints
        # Joint horizontal threshold defines what counts as a continuous
        # segment of panels (panels joined by a joint share supports'
        # cantilever budget).
        self._segment_gap_threshold = (
            joint_constraints.horizontal_gap_threshold
        )

    def calculate(self, panels: list[Panel]) -> list[Point]:
        """Return all mount positions for ``panels``.

        Raises:
            InvalidPanelError: if any segment of panels cannot satisfy the
                mount-placement constraints.
        """
        mounts: list[Point] = []
        rows = group_into_rows(panels)
        gap_threshold = self._segment_gap_threshold
        for row in rows:
            for segment in split_into_segments(row, gap_threshold):
                mounts.extend(self._mounts_for_segment(segment))
        # Stable, predictable ordering for consumers.
        mounts.sort(key=lambda p: (p.y, p.x))
        return mounts

    # Internal

    def _mounts_for_segment(self, segment: list[Panel]) -> list[Point]:
        """Compute mount points for a single continuous segment of panels."""
        per_panel_xs: list[list[float]] = []
        mounts: list[Point] = []

        for panel in segment:
            x_min = panel.left + self._mount_constraints.edge_clearance
            x_max = panel.right - self._mount_constraints.edge_clearance
            xs = list(self._rafters.positions_in_range(x_min, x_max))
            per_panel_xs.append(xs)
            for x in xs:
                mounts.append(Point(x=x, y=panel.top))

        self._validate_segment(segment, per_panel_xs)
        return mounts

    def _validate_segment(
        self,
        segment: list[Panel],
        per_panel_xs: list[list[float]],
    ) -> None:
        """Check cantilever and span constraints for a single segment."""
        all_xs = [x for xs in per_panel_xs for x in xs]
        if not all_xs:
            raise InvalidPanelError(
                "No rafters fall within the valid range of any panel in the "
                f"segment starting at ({segment[0].x}, {segment[0].y}); "
                "no supports can be placed."
            )

        # Span limit: per single panel only.
        for panel, xs in zip(segment, per_panel_xs, strict=True):
            for prev_x, next_x in zip(xs, xs[1:], strict=False):
                span = next_x - prev_x
                if span > self._mount_constraints.span_limit:
                    raise InvalidPanelError(
                        f"Span limit ({self._mount_constraints.span_limit}) "
                        f"exceeded on panel at ({panel.x}, {panel.y}): "
                        f"consecutive supports at x={prev_x} and x={next_x} "
                        f"(span={span})."
                    )

        # Cantilever limit: only checked at the two outer edges of the segment.
        segment_left = segment[0].left
        segment_right = segment[-1].right
        left_overhang = all_xs[0] - segment_left
        right_overhang = segment_right - all_xs[-1]
        limit = self._mount_constraints.cantilever_limit

        if left_overhang > limit:
            raise InvalidPanelError(
                f"Cantilever limit ({limit}) exceeded at the left edge of the "
                f"segment starting at ({segment[0].x}, {segment[0].y}): the "
                f"leftmost support at x={all_xs[0]} is {left_overhang} units "
                "from the segment edge."
            )
        if right_overhang > limit:
            raise InvalidPanelError(
                f"Cantilever limit ({limit}) exceeded at the right edge "
                f"of the segment ending at "
                f"({segment[-1].x}, {segment[-1].y}): the rightmost "
                f"support at x={all_xs[-1]} is {right_overhang} units "
                "from the segment edge."
            )
