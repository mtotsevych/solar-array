"""Configuration constants and value objects.

All numeric defaults match the task specification.
"""

from __future__ import annotations

from dataclasses import dataclass

from solar_array.exceptions import InvalidConfigurationError

PANEL_WIDTH: float = 44.7
"""Default panel width (units)."""

PANEL_HEIGHT: float = 71.1
"""Default panel height (units)."""


@dataclass(frozen=True, slots=True)
class MountConstraints:
    """Geometric constraints for placing structural supports (mounts).

    Attributes:
        edge_clearance: A support cannot be placed closer than this many units
            from the left or right edge of the panel it sits on.
        cantilever_limit: The first/last support of a continuous segment of
            panels cannot be further than this many units from the segment's
            respective edge.
        span_limit: The distance between any two consecutive supports on a
            single panel cannot exceed this value.
    """

    edge_clearance: float = 2.0
    cantilever_limit: float = 16.0
    span_limit: float = 48.0

    def __post_init__(self) -> None:
        if self.edge_clearance < 0:
            raise InvalidConfigurationError(
                "edge_clearance must be non-negative."
            )
        if self.cantilever_limit <= 0:
            raise InvalidConfigurationError(
                "cantilever_limit must be positive."
            )
        if self.span_limit <= 0:
            raise InvalidConfigurationError("span_limit must be positive.")


@dataclass(frozen=True, slots=True)
class JointConstraints:
    """Geometric constraints for placing inter-panel joints.

    Attributes:
        horizontal_gap_threshold: Two side-by-side panels in the same row need
            a joint between them if their horizontal gap is *less* than this
            value. The same threshold defines what counts as a "continuous
            segment" of panels for the mount calculation.
        vertical_gap_threshold: Joints from two adjacent rows are merged into a
            single shared joint if the vertical gap between rows is *less*
            than this value (i.e. "adjacent borders").
    """

    horizontal_gap_threshold: float = 1.0
    vertical_gap_threshold: float = 1.0

    def __post_init__(self) -> None:
        if self.horizontal_gap_threshold <= 0:
            raise InvalidConfigurationError(
                "horizontal_gap_threshold must be positive."
            )
        if self.vertical_gap_threshold <= 0:
            raise InvalidConfigurationError(
                "vertical_gap_threshold must be positive."
            )


@dataclass(frozen=True, slots=True)
class RafterConfig:
    """Configuration of the vertical rafter grid.

    Rafters are vertical lines parallel to the y-axis, spaced ``spacing``
    units apart, with the first rafter at ``first_x``.
    """

    spacing: float = 16.0
    first_x: float = 0.0

    def __post_init__(self) -> None:
        if self.spacing <= 0:
            raise InvalidConfigurationError("Rafter spacing must be positive.")
