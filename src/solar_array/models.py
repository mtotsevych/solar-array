"""Domain models for the solar array calculator."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Point:
    """An immutable 2D point used for both mount and joint positions."""

    x: float
    y: float


@dataclass(frozen=True, slots=True)
class Panel:
    """A rectangular solar panel positioned by its top-left corner.

    The panel is axis-aligned. ``x`` and ``y`` describe the top-left corner;
    the panel extends ``width`` units to the right and ``height`` units down.
    """

    x: float
    y: float
    width: float
    height: float

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError(
                "Panel width and height must be positive "
                f"(got width={self.width}, height={self.height})."
            )

    @property
    def left(self) -> float:
        return self.x

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def top(self) -> float:
        return self.y

    @property
    def bottom(self) -> float:
        return self.y + self.height


@dataclass(frozen=True, slots=True)
class CalculationResult:
    """The outcome of a solar array calculation.

    Contains two distinct collections of positions:

    - ``mounts``: points where the panel system attaches to rafters.
    - ``joints``: unique center positions of connectors between panels.
    """

    mounts: tuple[Point, ...]
    joints: tuple[Point, ...]
