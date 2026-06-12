"""Solar array mount & joint calculator.

Public API entry point is :class:`SolarArrayCalculator`.
"""

from __future__ import annotations

from solar_array.config import (
    PANEL_HEIGHT,
    PANEL_WIDTH,
    JointConstraints,
    MountConstraints,
    RafterConfig,
)
from solar_array.exceptions import (
    InvalidConfigurationError,
    InvalidPanelError,
    SolarArrayError,
)
from solar_array.models import CalculationResult, Panel, Point
from solar_array.service import SolarArrayCalculator

__all__ = [
    "PANEL_HEIGHT",
    "PANEL_WIDTH",
    "CalculationResult",
    "InvalidConfigurationError",
    "InvalidPanelError",
    "JointConstraints",
    "MountConstraints",
    "Panel",
    "Point",
    "RafterConfig",
    "SolarArrayCalculator",
    "SolarArrayError",
]
