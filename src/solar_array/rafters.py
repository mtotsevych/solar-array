"""Rafter grid: produces rafter x-positions within a requested x-range."""

from __future__ import annotations

import math
from collections.abc import Iterator

from solar_array.config import RafterConfig

# Tolerance used when checking whether a rafter falls exactly on an interval
# boundary. Keeps floating-point arithmetic from excluding "should-be-valid"
# positions, e.g. rafter at exactly x_min + edge_clearance.
_BOUNDARY_EPS: float = 1e-9


class RafterGrid:
    """A grid of evenly-spaced vertical rafters.

    The grid is infinite in both directions; callers query it for the
    rafter x-positions intersecting a particular range.
    """

    def __init__(self, config: RafterConfig) -> None:
        self._config = config

    @property
    def spacing(self) -> float:
        return self._config.spacing

    @property
    def first_x(self) -> float:
        return self._config.first_x

    def positions_in_range(
        self, x_min: float, x_max: float,
    ) -> Iterator[float]:
        """Yield rafter x-positions in the closed interval [x_min, x_max].

        Positions are yielded in ascending order. If ``x_max < x_min`` the
        iterator is empty.
        """
        if x_max < x_min:
            return
        first = self._config.first_x
        spacing = self._config.spacing
        n_start = math.ceil((x_min - first) / spacing - _BOUNDARY_EPS)
        n_end = math.floor((x_max - first) / spacing + _BOUNDARY_EPS)
        for n in range(n_start, n_end + 1):
            yield first + n * spacing
