"""Tests for the JointCalculator."""

from __future__ import annotations

from solar_array.config import PANEL_HEIGHT, PANEL_WIDTH, JointConstraints
from solar_array.joint_calculator import JointCalculator
from solar_array.models import Panel


def _panel(x: float, y: float) -> Panel:
    return Panel(x=x, y=y, width=PANEL_WIDTH, height=PANEL_HEIGHT)


def test_no_joints_for_single_panel():
    joints = JointCalculator(JointConstraints()).calculate([_panel(0, 0)])
    assert joints == []


def test_joint_between_two_adjacent_panels_top_and_bottom():
    panels = [_panel(0, 0), _panel(PANEL_WIDTH + 0.35, 0)]  # gap 0.35 < 1
    joints = JointCalculator(JointConstraints()).calculate(panels)
    # Two candidate positions: top of row (y=0) and bottom (y=PANEL_HEIGHT).
    assert len(joints) == 2
    expected_x = PANEL_WIDTH + 0.35 / 2.0
    assert all(abs(j.x - expected_x) < 1e-6 for j in joints)
    ys = sorted(j.y for j in joints)
    assert ys == [0, PANEL_HEIGHT]


def test_no_joint_when_gap_exceeds_threshold():
    panels = [_panel(0, 0), _panel(PANEL_WIDTH + 5, 0)]  # gap = 5 > 1
    joints = JointCalculator(JointConstraints()).calculate(panels)
    assert joints == []


def test_threshold_is_strict_upper_bound():
    panels = [_panel(0, 0), _panel(PANEL_WIDTH + 1.0, 0)]  # gap == 1.0
    joints = JointCalculator(JointConstraints()).calculate(panels)
    assert joints == []


def test_shared_joint_when_two_rows_align():
    """A 2x2 grid of panels with minimal row gap: the inner joint merges into
    one (the spec's "up to 4 panels" case)."""
    # Row 1 at y=0, Row 2 at y=PANEL_HEIGHT + 0.5; gap = 0.5 < threshold.
    second_y = PANEL_HEIGHT + 0.5
    panels = [
        _panel(0, 0),
        _panel(PANEL_WIDTH + 0.35, 0),
        _panel(0, second_y),
        _panel(PANEL_WIDTH + 0.35, second_y),
    ]
    joints = JointCalculator(JointConstraints()).calculate(panels)
    # Expected unique joints:
    #   * one at top of row 1 (y = 0)
    #   * one shared between rows (y midpoint of PANEL_HEIGHT and second_y)
    #   * one at bottom of row 2 (y = second_y + PANEL_HEIGHT)
    ys = sorted(j.y for j in joints)
    assert len(joints) == 3
    assert ys[0] == 0
    assert abs(ys[1] - (PANEL_HEIGHT + second_y) / 2.0) < 1e-9
    assert ys[2] == second_y + PANEL_HEIGHT


def test_no_sharing_when_rows_too_far_apart():
    """If vertical gap >= threshold, joints stay separate at panel edges."""
    second_y = PANEL_HEIGHT + 5.0  # gap = 5.0 > threshold (1.0)
    panels = [
        _panel(0, 0),
        _panel(PANEL_WIDTH + 0.35, 0),
        _panel(0, second_y),
        _panel(PANEL_WIDTH + 0.35, second_y),
    ]
    joints = JointCalculator(JointConstraints()).calculate(panels)
    ys = sorted({j.y for j in joints})
    assert ys == [0, PANEL_HEIGHT, second_y, second_y + PANEL_HEIGHT]


def test_unshared_seam_when_only_one_row_has_adjacency():
    """Task example case: row 1 has 4 adjacent panels, row 2 has a big gap.
    Bottom joints of row 1 do not merge with anything below."""
    panels = [
        # Row 1: 4 adjacent panels.
        _panel(0, 0),
        _panel(45.05, 0),
        _panel(90.1, 0),
        _panel(135.15, 0),
        # Row 2: 2 panels with a wide gap between them — no seam at the
        # same x as row 1's seams.
        _panel(0, 71.6),
        _panel(135.15, 71.6),
    ]
    joints = JointCalculator(JointConstraints()).calculate(panels)
    # Row 1 has 3 seams. Each produces a top and bottom candidate joint.
    # Row 2 contributes no seams, so no merging.
    assert len(joints) == 6
    ys = {round(j.y, 6) for j in joints}
    assert ys == {0.0, round(PANEL_HEIGHT, 6)}
