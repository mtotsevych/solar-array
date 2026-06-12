"""Tests for the RafterGrid."""

from __future__ import annotations

import pytest

from solar_array.config import RafterConfig
from solar_array.exceptions import InvalidConfigurationError
from solar_array.rafters import RafterGrid


def test_default_spacing_yields_expected_positions():
    grid = RafterGrid(RafterConfig())
    assert list(grid.positions_in_range(0, 64)) == [0, 16, 32, 48, 64]


def test_inclusive_boundaries_handle_floating_point_noise():
    grid = RafterGrid(RafterConfig(spacing=16, first_x=0))
    # 32.0 is exactly on the boundary; must be included.
    assert 32 in list(grid.positions_in_range(2, 32))
    # 32.0 + tiny epsilon should be excluded.
    assert 32 not in list(grid.positions_in_range(2, 31.9))


def test_empty_range_when_min_above_max():
    grid = RafterGrid(RafterConfig())
    assert list(grid.positions_in_range(50, 10)) == []


def test_offset_first_rafter():
    grid = RafterGrid(RafterConfig(spacing=16, first_x=7))
    assert list(grid.positions_in_range(0, 50)) == [7, 23, 39]


def test_range_with_no_rafters_returns_empty():
    grid = RafterGrid(RafterConfig(spacing=16, first_x=0))
    # Between 1 and 15, no rafter is present.
    assert list(grid.positions_in_range(1, 15)) == []


def test_invalid_spacing_is_rejected():
    with pytest.raises(InvalidConfigurationError):
        RafterConfig(spacing=0)
    with pytest.raises(InvalidConfigurationError):
        RafterConfig(spacing=-1)


def test_panel_valid_range_in_example():
    """For the task's example panel at x=0 with width 44.7 and edge
    clearance 2, rafters at 0/16 spacing produce supports at x=16 and x=32.
    """
    grid = RafterGrid(RafterConfig())
    positions = list(grid.positions_in_range(0 + 2, 0 + 44.7 - 2))
    assert positions == [16, 32]
