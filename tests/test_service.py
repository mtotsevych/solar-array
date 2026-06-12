"""End-to-end tests for the SolarArrayCalculator service."""

from __future__ import annotations

import pytest

from solar_array import (
    CalculationResult,
    InvalidPanelError,
    MountConstraints,
    Panel,
    RafterConfig,
    SolarArrayCalculator,
)

# The example panel layout taken verbatim from the task description.
TASK_EXAMPLE_PANELS: list[dict[str, float]] = [
    {"x": 0, "y": 0}, {"x": 45.05, "y": 0}, {"x": 90.1, "y": 0},
    {"x": 0, "y": 71.6}, {"x": 135.15, "y": 0}, {"x": 135.15, "y": 71.6},
    {"x": 0, "y": 143.2}, {"x": 45.05, "y": 143.2}, {"x": 135.15, "y": 143.2},
    {"x": 90.1, "y": 143.2},
]


@pytest.fixture
def calculator() -> SolarArrayCalculator:
    return SolarArrayCalculator()


def test_task_example_returns_a_result_object(
    calculator: SolarArrayCalculator,
):
    result = calculator.calculate(TASK_EXAMPLE_PANELS)
    assert isinstance(result, CalculationResult)
    assert isinstance(result.mounts, tuple)
    assert isinstance(result.joints, tuple)


def test_task_example_mount_count_matches_expectation(
    calculator: SolarArrayCalculator,
):
    """Hand-computed expectation for the task data.

    Row 1 (y=0)   — 4 contiguous panels: 2 + 3 + 3 + 3 = 11 mounts
    Row 2 (y=71.6) — 2 isolated panels: 2 + 3 = 5 mounts
    Row 3 (y=143.2) — 4 contiguous panels: 11 mounts
    Total: 27 mounts.
    """
    result = calculator.calculate(TASK_EXAMPLE_PANELS)
    assert len(result.mounts) == 27


def test_task_example_joint_count_matches_expectation(
    calculator: SolarArrayCalculator,
):
    """Each row with 4 contiguous panels has 3 seams * 2 (top+bottom) = 6
    candidate joints. Row 1 and row 3 each contribute 6; row 2 contributes 0.
    Vertical gaps between rows (0.5) are below threshold, but row 2 has no
    seams to share with, so nothing merges. Total: 12.
    """
    result = calculator.calculate(TASK_EXAMPLE_PANELS)
    assert len(result.joints) == 12


def test_task_example_first_rafter_choice_does_not_break_anything():
    """Choosing a different first rafter x should still satisfy constraints."""
    calc = SolarArrayCalculator(rafter_config=RafterConfig(first_x=4))
    result = calc.calculate(TASK_EXAMPLE_PANELS)
    assert result.mounts  # non-empty
    # All mount x's should be on the rafter grid (first_x + n*spacing).
    for m in result.mounts:
        offset = (m.x - 4) / 16
        assert abs(offset - round(offset)) < 1e-6


def test_accepts_panel_dataclass_inputs(calculator: SolarArrayCalculator):
    panel = Panel(x=0, y=0, width=44.7, height=71.1)
    result = calculator.calculate([panel])
    assert len(result.mounts) == 2


def test_rejects_overlapping_panels(calculator: SolarArrayCalculator):
    panels = [{"x": 0, "y": 0}, {"x": 10, "y": 0}]  # heavy overlap
    with pytest.raises(InvalidPanelError, match="overlap"):
        calculator.calculate(panels)


def test_rejects_panel_missing_coordinate(calculator: SolarArrayCalculator):
    with pytest.raises(InvalidPanelError, match="missing key"):
        calculator.calculate([{"x": 0}])


def test_rejects_panel_with_non_numeric_value(
    calculator: SolarArrayCalculator,
):
    with pytest.raises(InvalidPanelError, match="non-numeric"):
        calculator.calculate([{"x": "oops", "y": 0}])


def test_rejects_panel_of_unsupported_type(calculator: SolarArrayCalculator):
    with pytest.raises(InvalidPanelError, match="unsupported type"):
        calculator.calculate([("x", 0, "y", 0)])  # type: ignore[list-item]


def test_rejects_none_input(calculator: SolarArrayCalculator):
    with pytest.raises(InvalidPanelError):
        calculator.calculate(None)  # type: ignore[arg-type]


def test_empty_input_yields_empty_result(calculator: SolarArrayCalculator):
    result = calculator.calculate([])
    assert result.mounts == ()
    assert result.joints == ()


def test_custom_constraints_propagate_to_mount_calc():
    calc = SolarArrayCalculator(
        mount_constraints=MountConstraints(span_limit=5),
    )
    with pytest.raises(InvalidPanelError, match="Span limit"):
        calc.calculate([{"x": 0, "y": 0}])


def test_2x2_grid_uses_shared_joint():
    """Two rows of two adjacent panels each with minimal vertical gap:
    the inner top/bottom joints merge into one shared joint."""
    panels = [
        {"x": 0, "y": 0},
        {"x": 45.05, "y": 0},
        {"x": 0, "y": 71.6},
        {"x": 45.05, "y": 71.6},
    ]
    result = SolarArrayCalculator().calculate(panels)
    # Each row produces 1 seam -> 2 candidate joints. With sharing, the
    # bottom-of-upper and top-of-lower merge into one. Total = 3.
    assert len(result.joints) == 3


def test_validation_does_not_change_first_rafter_default():
    """Smoke test confirming the default RafterConfig().first_x == 0 path
    is what the task example expects."""
    calc = SolarArrayCalculator()
    # Mount of the first panel must be at x=16 (closest rafter after x=2).
    result = calc.calculate([{"x": 0, "y": 0}])
    assert {m.x for m in result.mounts} == {16, 32}
