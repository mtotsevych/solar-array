"""Public service entry point: :class:`SolarArrayCalculator`."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from solar_array.config import (
    PANEL_HEIGHT,
    PANEL_WIDTH,
    JointConstraints,
    MountConstraints,
    RafterConfig,
)
from solar_array.exceptions import InvalidPanelError
from solar_array.joint_calculator import JointCalculator
from solar_array.models import CalculationResult, Panel
from solar_array.mount_calculator import MountCalculator
from solar_array.rafters import RafterGrid

PanelLike = Panel | Mapping[str, Any]


class SolarArrayCalculator:
    """High-level service that computes mounts and joints for a panel layout.

    The calculator is constructed once with the structural configuration
    (rafter spacing, mount and joint constraints, panel dimensions) and can
    be reused for any number of inputs.

    Example::

        calculator = SolarArrayCalculator()
        result = calculator.calculate(
            [{"x": 0, "y": 0}, {"x": 45.05, "y": 0}]
        )
        # result.mounts, result.joints
    """

    def __init__(
        self,
        rafter_config: RafterConfig | None = None,
        mount_constraints: MountConstraints | None = None,
        joint_constraints: JointConstraints | None = None,
        panel_width: float = PANEL_WIDTH,
        panel_height: float = PANEL_HEIGHT,
    ) -> None:
        if panel_width <= 0 or panel_height <= 0:
            raise InvalidPanelError(
                "Panel width and height must be positive "
                f"(got width={panel_width}, height={panel_height})."
            )

        self._rafter_grid = RafterGrid(rafter_config or RafterConfig())
        self._mount_constraints = mount_constraints or MountConstraints()
        self._joint_constraints = joint_constraints or JointConstraints()
        self._panel_width = panel_width
        self._panel_height = panel_height

        self._mount_calculator = MountCalculator(
            self._rafter_grid,
            self._mount_constraints,
            self._joint_constraints,
        )
        self._joint_calculator = JointCalculator(self._joint_constraints)

    def calculate(self, panels: Iterable[PanelLike]) -> CalculationResult:
        """Calculate mounts and joints for the given panels.

        ``panels`` may be either fully-constructed :class:`Panel` instances or
        mappings with ``x`` and ``y`` keys; in the latter case panel width
        and height are taken from this calculator's configuration.

        Args:
            panels: An iterable of panels. Must not be ``None``.

        Returns:
            A :class:`CalculationResult` with mounts and joints.

        Raises:
            InvalidPanelError: If the input is malformed, contains
                overlapping panels, or violates a structural constraint.
        """
        if panels is None:
            raise InvalidPanelError("panels must not be None.")

        materialized = self._materialize_panels(panels)
        self._reject_overlaps(materialized)

        mounts = self._mount_calculator.calculate(materialized)
        joints = self._joint_calculator.calculate(materialized)
        return CalculationResult(mounts=tuple(mounts), joints=tuple(joints))

    # Internal

    def _materialize_panels(self, panels: Iterable[PanelLike]) -> list[Panel]:
        result: list[Panel] = []
        for index, item in enumerate(panels):
            if isinstance(item, Panel):
                result.append(item)
                continue
            if isinstance(item, Mapping):
                try:
                    x = float(item["x"])
                    y = float(item["y"])
                except KeyError as exc:
                    raise InvalidPanelError(
                        f"Panel at index {index} is missing key "
                        f"{exc.args[0]!r}."
                    ) from exc
                except (TypeError, ValueError) as exc:
                    raise InvalidPanelError(
                        f"Panel at index {index} has non-numeric coordinates."
                    ) from exc
                width = float(item.get("width", self._panel_width))
                height = float(item.get("height", self._panel_height))
                try:
                    result.append(Panel(x=x, y=y, width=width, height=height))
                except ValueError as exc:
                    raise InvalidPanelError(
                        f"Panel at index {index} is invalid: {exc}"
                    ) from exc
                continue
            raise InvalidPanelError(
                f"Panel at index {index} is of unsupported type "
                f"{type(item).__name__!r}; expected Panel or Mapping."
            )
        return result

    @staticmethod
    def _reject_overlaps(panels: list[Panel]) -> None:
        """Cheap O(n^2) overlap check — adequate for realistic input sizes."""
        for i, a in enumerate(panels):
            for b in panels[i + 1 :]:
                if _rectangles_overlap(a, b):
                    raise InvalidPanelError(
                        f"Panels at ({a.x}, {a.y}) and ({b.x}, {b.y}) overlap."
                    )


def _rectangles_overlap(a: Panel, b: Panel) -> bool:
    """Return True if two axis-aligned panels have a non-zero overlap area."""
    return (
        a.left < b.right
        and b.left < a.right
        and a.top < b.bottom
        and b.top < a.bottom
    )
