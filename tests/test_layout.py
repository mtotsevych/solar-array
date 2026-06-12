"""Tests for layout grouping helpers."""

from __future__ import annotations

from solar_array.config import PANEL_HEIGHT, PANEL_WIDTH
from solar_array.layout import group_into_rows, split_into_segments
from solar_array.models import Panel


def _panel(x: float, y: float) -> Panel:
    return Panel(x=x, y=y, width=PANEL_WIDTH, height=PANEL_HEIGHT)


def test_group_into_rows_empty_input():
    assert group_into_rows([]) == []


def test_group_into_rows_sorts_top_to_bottom_left_to_right():
    panels = [
        _panel(100, 0),
        _panel(0, 71.6),
        _panel(0, 0),
        _panel(100, 71.6),
    ]
    rows = group_into_rows(panels)
    assert len(rows) == 2
    assert [p.x for p in rows[0]] == [0, 100]
    assert rows[0][0].y == 0
    assert [p.x for p in rows[1]] == [0, 100]
    assert rows[1][0].y == 71.6


def test_group_tolerates_small_y_jitter():
    """Panels whose y differs by floating-point noise stay in one row."""
    panels = [_panel(0, 0), _panel(50, 0.0001), _panel(100, -0.0001)]
    rows = group_into_rows(panels)
    assert len(rows) == 1
    assert len(rows[0]) == 3


def test_group_separates_distinct_rows():
    # vertical distance 71.6 > tolerance
    panels = [_panel(0, 0), _panel(0, 71.6)]
    rows = group_into_rows(panels)
    assert len(rows) == 2


def test_split_into_segments_single_segment():
    row = [_panel(0, 0), _panel(45.05, 0), _panel(90.1, 0)]
    segments = split_into_segments(row, gap_threshold=1.0)
    assert len(segments) == 1
    assert len(segments[0]) == 3


def test_split_into_segments_breaks_on_large_gap():
    """Row two of the task example: x=0 and x=135.15 are far apart."""
    row = [_panel(0, 71.6), _panel(135.15, 71.6)]
    segments = split_into_segments(row, gap_threshold=1.0)
    assert len(segments) == 2
    assert len(segments[0]) == 1
    assert len(segments[1]) == 1


def test_split_into_segments_threshold_is_strict():
    """Gap exactly equal to the threshold splits the segment."""
    row = [_panel(0, 0), _panel(PANEL_WIDTH + 1.0, 0)]  # gap == 1.0
    segments = split_into_segments(row, gap_threshold=1.0)
    assert len(segments) == 2
