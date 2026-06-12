# Solar Array Mounts & Joints Calculator

A Python service that calculates structural support (**mount**) positions and
inter-panel **joint** positions for a solar panel array installed on a regular
rafter grid.

The service takes a list of panel top-left coordinates and returns two
collections:

- **Mounts** — points where the array is anchored to the rafters,
- **Joints** — connector centres where neighbouring panels meet.

All business rules from the original task description (edge clearance,
cantilever limit, span limit, horizontal joint requirement, and shared
multi-row joints) are enforced.

## Project layout

```
solar-array/
├── src/solar_array/
│   ├── models.py             # Point, Panel, CalculationResult (frozen dataclasses)
│   ├── config.py             # Panel dimensions and MountConstraints / JointConstraints / RafterConfig
│   ├── exceptions.py         # SolarArrayError hierarchy
│   ├── rafters.py            # RafterGrid — rafter x positions in a given x-range
│   ├── layout.py             # Row grouping + continuous-segment splitting
│   ├── mount_calculator.py   # Mount placement with cantilever / span validation
│   ├── joint_calculator.py   # Joint placement with cross-row sharing
│   └── service.py            # SolarArrayCalculator — public entry point
├── examples/
│   └── run_example.py        # Reproduces the task example
├── tests/                    # 48 pytest unit + integration tests
├── Dockerfile                # Multi-stage: builder → runtime → dev
├── docker-compose.yml        # `example`, `tests`, `lint` services
├── .dockerignore
├── .flake8                   # PEP 8 line-length and ignores
├── pyproject.toml
└── README.md
```

### Design notes (SOLID)

- **Single responsibility per module.** Rafter geometry, layout grouping,
  mount calculation, and joint calculation each live in their own module and
  expose a small, focused public surface.
- **Open / closed via configuration.** Every numeric rule
  (panel dimensions, rafter spacing, first rafter x, edge clearance, cantilever,
  span limit, joint gap threshold) lives in a frozen value object in
  `config.py`. Behaviour is changed by passing a different config, not by
  editing the calculators.
- **Dependency inversion in the service.** `SolarArrayCalculator` is wired
  with concrete `MountCalculator` and `JointCalculator` instances, but the
  service depends only on their public methods — the components are easy to
  replace in tests or downstream code.
- **Errors are first-class.** Invalid inputs raise typed exceptions
  (`InvalidPanelError`, `InvalidConfigurationError`) deriving from a common
  `SolarArrayError`, so callers can catch the whole family or a specific case.

## Assumptions

The task leaves a few degrees of freedom. The choices made here are explicit
and easy to change via `RafterConfig` / `MountConstraints` / `JointConstraints`:

1. **First rafter at x = 0.** Configurable through `RafterConfig.first_x`.
   Tests cover non-zero offsets.
2. **Mount y-coordinate = panel top edge** (`panel.y`). The task constrains
   only the x position of mounts; choosing the top edge gives a deterministic,
   physically meaningful y value (one mount per (panel, valid rafter)).
3. **Continuous segment = horizontal gap < 1.** The same `1.0` threshold the
   task uses for joints is used to decide whether two panels in the same row
   form a continuous segment for cantilever purposes.
4. **Cross-row joint sharing.** A bottom-row joint and a top-row joint at the
   same x are merged into a single shared joint whenever the vertical gap
   between the two rows is below `JointConstraints.vertical_gap_threshold`
   (default `1.0`). The merged joint's y is the midpoint between the two
   participating edges.
5. **Row grouping tolerance.** Panels are considered to be in the same row
   when their `y` values are within `0.5` of each other (well below the panel
   height of `71.1`).

## Installation

The project targets **Python 3.13**.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

`pip install -e ".[dev]"` installs the package in editable mode together with
the `pytest` development dependency.

## Docker

A multi-stage `Dockerfile` is included with two named targets:

- **`runtime`** — slim production image (`python:3.13-slim` + the installed
  wheel + `examples/`). The default `CMD` runs the example script.
- **`dev`** — extends `runtime` with `pytest` and the `tests/` directory. The
  default `CMD` runs the full test suite.

Direct `docker` usage:

```bash
# Run the example
docker build --target runtime -t solar-array:latest .
docker run --rm solar-array:latest

# Run the tests
docker build --target dev -t solar-array:dev .
docker run --rm solar-array:dev
```

Or via `docker compose` for a one-line UX:

```bash
docker compose run --rm example   # → examples/run_example.py
docker compose run --rm tests     # → pytest -v
docker compose run --rm lint      # → flake8 src/ tests/ examples/
```

The image runs as a non-root `app` user and does not carry build tooling or
the source tree — only the installed wheel and the example script.

## Running the example

```bash
python examples/run_example.py
```

This reproduces the task example (10 panels in 3 rows) and prints the result.
A `examples/example_output.json` file is written next to the script for easy
inspection. For the task input the expected output is:

| Quantity | Count |
| -------- | ----- |
| Mounts   | 27    |
| Joints   | 12    |

## Running the test suite

```bash
pytest
```

Pytest is configured in `pyproject.toml` and discovers the `tests/` directory
automatically. The full suite contains 48 tests covering models, rafter
geometry, layout grouping, mount validation, joint placement (including
cross-row sharing), and end-to-end integration with the task example.

## Linting

The project follows classic PEP 8 (79-character lines). Configuration lives
in `.flake8` at the repository root.

```bash
flake8 src/ tests/ examples/
```

The codebase is kept clean of warnings; CI / pre-commit hooks can rely on a
zero-exit-code run as the gate.

## Public API

```python
from solar_array import SolarArrayCalculator

panels = [
    {"x": 0,      "y": 0},   {"x": 45.05,  "y": 0},
    {"x": 90.1,   "y": 0},   {"x": 135.15, "y": 0},
    {"x": 0,      "y": 71.6},                       {"x": 135.15, "y": 71.6},
    {"x": 0,      "y": 143.2}, {"x": 45.05, "y": 143.2},
    {"x": 90.1,   "y": 143.2}, {"x": 135.15, "y": 143.2},
]

result = SolarArrayCalculator().calculate(panels)

for mount in result.mounts:
    print(mount.x, mount.y)

for joint in result.joints:
    print(joint.x, joint.y)
```

`calculate()` accepts either a list of `Panel` dataclasses or a list of
mappings with at least `x` and `y` keys. Width and height fall back to the
defaults from `config.py` (44.7 × 71.1) when not provided.

Custom configuration:

```python
from solar_array import (
    SolarArrayCalculator,
    RafterConfig,
    MountConstraints,
    JointConstraints,
)

calc = SolarArrayCalculator(
    rafter_config=RafterConfig(spacing=16.0, first_x=4.0),
    mount_constraints=MountConstraints(
        edge_clearance=2.0, cantilever_limit=16.0, span_limit=48.0,
    ),
    joint_constraints=JointConstraints(
        horizontal_gap_threshold=1.0, vertical_gap_threshold=1.0,
    ),
)
```

## Error handling

Invalid inputs raise typed exceptions, all derived from `SolarArrayError`:

- **`InvalidPanelError`** — overlapping panels, malformed panel dicts, or a
  panel that admits no mount placement satisfying the cantilever / span / edge
  clearance rules.
- **`InvalidConfigurationError`** — non-positive panel dimensions, negative
  thresholds, non-positive rafter spacing, etc.

```python
from solar_array import SolarArrayCalculator, InvalidPanelError

try:
    SolarArrayCalculator().calculate([{"x": 0, "y": 0}, {"x": 10, "y": 0}])
except InvalidPanelError as exc:
    print("Rejected:", exc)
```
