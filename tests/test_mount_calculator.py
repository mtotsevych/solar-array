"""Tests for the MountCalculator."""

from __future__ import annotations

import pytest

from solar_array.config import (
    PANEL_HEIGHT,
    PANEL_WIDTH,
    JointConstraints,
    MountConstraints,
    RafterConfig,
)
from solar_array.exceptions import InvalidPanelError
from solar_array.models import Panel
from solar_array.mount_calculator import MountCalculator
from solar_array.rafters import RafterGrid


def _calc(
    mount_constraints: MountConstraints | None = None,
    joint_constraints: JointConstraints | None = None,
    rafter_config: RafterConfig | None = None,
) -> MountCalculator:
    return MountCalculator(
        rafters=RafterGrid(rafter_config or RafterConfig()),
        mount_constraints=mount_constraints or MountConstraints(),
        joint_constraints=joint_constraints or JointConstraints(),
    )


def _panel(x: float, y: float) -> Panel:
    return Panel(x=x, y=y, width=PANEL_WIDTH, height=PANEL_HEIGHT)


def test_single_panel_produces_supports_inside_valid_range():
    panels = [_panel(0, 0)]
    mounts = _calc().calculate(panels)
    # Panel spans [0, 44.7]; valid x range [2, 42.7]; rafters at 16, 32.
    assert [(m.x, m.y) for m in mounts] == [(16, 0), (32, 0)]


def test_supports_respect_edge_clearance():
    """A rafter exactly at the panel's edge is not a valid support."""
    panels = [_panel(0, 0)]
    # With edge clearance 0, the rafter at x=0 itself becomes valid.
    relaxed = MountConstraints(edge_clearance=0)
    mounts = _calc(mount_constraints=relaxed).calculate(panels)
    assert mounts[0].x == 0


def test_full_segment_from_task_example_has_expected_counts():
    """Top row of the task example: x = 0, 45.05, 90.1, 135.15."""
    panels = [
        _panel(0, 0),
        _panel(45.05, 0),
        _panel(90.1, 0),
        _panel(135.15, 0),
    ]
    mounts = _calc().calculate(panels)
    xs = [m.x for m in mounts]
    # Panel 0 -> [16, 32]; Panel 1 -> [48, 64, 80]; Panel 2 -> [96, 112, 128];
    # Panel 3 -> [144, 160, 176]. Total 11.
    assert xs == [16, 32, 48, 64, 80, 96, 112, 128, 144, 160, 176]
    # All on top edge.
    assert all(m.y == 0 for m in mounts)


def test_cantilever_violation_raises():
    """A segment that ends >16 units past its rightmost support is invalid."""
    # Panel of width 60, valid x range [2, 58]. With rafters at 0/16 we'd
    # get supports at 16, 32, 48. The right cantilever is 60 - 48 = 12 — fine.
    # Tighten the cantilever limit to force a violation.
    tight = MountConstraints(cantilever_limit=5)
    panel = Panel(x=0, y=0, width=60, height=10)
    with pytest.raises(InvalidPanelError, match="Cantilever limit"):
        _calc(mount_constraints=tight).calculate([panel])


def test_span_violation_raises():
    """Force two consecutive supports more than span_limit apart."""
    tight = MountConstraints(span_limit=10)  # rafter spacing is 16
    panels = [_panel(0, 0)]
    with pytest.raises(InvalidPanelError, match="Span limit"):
        _calc(mount_constraints=tight).calculate(panels)


def test_no_supports_in_segment_raises():
    """A panel so narrow that no rafter lies inside the valid range fails."""
    tiny = Panel(x=1, y=0, width=2, height=10)  # valid range [3, 1] — empty
    with pytest.raises(InvalidPanelError, match="No rafters"):
        _calc().calculate([tiny])


def test_isolated_panels_treated_as_separate_segments():
    """Row two of the example: two non-adjacent panels each need their own
    cantilever budget."""
    panels = [_panel(0, 71.6), _panel(135.15, 71.6)]
    mounts = _calc().calculate(panels)
    xs = sorted({m.x for m in mounts})
    # Panel at x=0: rafters at 16, 32. Panel at x=135.15: 144, 160, 176.
    assert xs == [16, 32, 144, 160, 176]


def test_output_is_sorted_top_left_to_bottom_right():
    panels = [_panel(0, 71.6), _panel(0, 0)]
    mounts = _calc().calculate(panels)
    assert mounts[0].y == 0
    assert mounts[-1].y == 71.6
