"""Tests for Panel/Point/CalculationResult value objects."""

from __future__ import annotations

import dataclasses

import pytest

from solar_array.models import CalculationResult, Panel, Point


def test_panel_geometric_properties():
    panel = Panel(x=10, y=20, width=44.7, height=71.1)
    assert panel.left == 10
    assert panel.right == 54.7
    assert panel.top == 20
    assert panel.bottom == 91.1


def test_panel_rejects_non_positive_dimensions():
    with pytest.raises(ValueError):
        Panel(x=0, y=0, width=0, height=10)
    with pytest.raises(ValueError):
        Panel(x=0, y=0, width=10, height=-1)


def test_panel_is_immutable():
    panel = Panel(x=0, y=0, width=10, height=10)
    with pytest.raises(dataclasses.FrozenInstanceError):
        # setattr keeps the test dynamic so static analyzers don't flag the
        # line as a frozen-dataclass violation -- that violation is exactly
        # what we want to assert at runtime.
        setattr(panel, "x", 5)


def test_point_is_immutable_and_hashable():
    p = Point(x=1, y=2)
    assert hash(p) == hash(Point(x=1, y=2))
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(p, "x", 99)


def test_calculation_result_holds_tuples():
    result = CalculationResult(
        mounts=(Point(x=0, y=0),),
        joints=(Point(x=1, y=1),),
    )
    assert result.mounts[0].x == 0
    assert result.joints[0].y == 1
