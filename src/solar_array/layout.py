"""Layout helpers: group panels into rows and continuous segments."""

from __future__ import annotations

from solar_array.models import Panel

# Tolerance for considering two top-y values as part of the same row.
# Two panels are in the same row when their top edges differ by no more
# than this value. The default is loose enough to handle floating-point
# noise but tight enough that distinct rows are never confused.
_ROW_Y_TOLERANCE: float = 0.5


def group_into_rows(panels: list[Panel]) -> list[list[Panel]]:
    """Group panels into rows by similarity of their top y-coordinate.

    Rows are returned ordered from top to bottom. Within each row, panels
    are ordered from left to right.

    Two panels are considered to belong to the same row if their ``y``
    values differ by at most a small tolerance.
    """
    if not panels:
        return []

    sorted_panels = sorted(panels, key=lambda p: (p.y, p.x))
    rows: list[list[Panel]] = [[sorted_panels[0]]]
    for panel in sorted_panels[1:]:
        # Compare against the current row's representative y (first panel's y).
        if abs(panel.y - rows[-1][0].y) <= _ROW_Y_TOLERANCE:
            rows[-1].append(panel)
        else:
            rows.append([panel])

    for row in rows:
        row.sort(key=lambda p: p.x)
    return rows


def split_into_segments(
    row: list[Panel], gap_threshold: float
) -> list[list[Panel]]:
    """Split a row of panels into continuous segments.

    Two panels belong to the same segment if their horizontal gap (the
    distance between the right edge of the left panel and the left edge
    of the right panel) is strictly less than ``gap_threshold``.

    The input row is assumed to be already sorted by ``x`` ascending.
    """
    if not row:
        return []
    segments: list[list[Panel]] = [[row[0]]]
    for panel in row[1:]:
        prev = segments[-1][-1]
        gap = panel.x - prev.right
        if gap < gap_threshold:
            segments[-1].append(panel)
        else:
            segments.append([panel])
    return segments
