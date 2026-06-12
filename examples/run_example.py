"""Run the calculator against the example data from the task description.

Usage (from the repository root)::

    python examples/run_example.py

The script prints all mount and joint positions sorted by (y, x).
"""

from __future__ import annotations

import json
from pathlib import Path

from solar_array import SolarArrayCalculator

# Example data taken verbatim from the task description.
TASK_EXAMPLE_PANELS: list[dict[str, float]] = [
    {"x": 0, "y": 0}, {"x": 45.05, "y": 0}, {"x": 90.1, "y": 0},
    {"x": 0, "y": 71.6}, {"x": 135.15, "y": 0}, {"x": 135.15, "y": 71.6},
    {"x": 0, "y": 143.2}, {"x": 45.05, "y": 143.2}, {"x": 135.15, "y": 143.2},
    {"x": 90.1, "y": 143.2},
]


def main() -> None:
    calculator = SolarArrayCalculator()
    result = calculator.calculate(TASK_EXAMPLE_PANELS)

    print(f"Input panels: {len(TASK_EXAMPLE_PANELS)}")
    print(f"Mounts: {len(result.mounts)}")
    print(f"Joints: {len(result.joints)}")
    print()

    print("== Mounts ==")
    for m in result.mounts:
        print(f"  ({m.x:7.3f}, {m.y:7.3f})")

    print()
    print("== Joints ==")
    for j in result.joints:
        print(f"  ({j.x:7.3f}, {j.y:7.3f})")

    # Also dump to JSON next to the script for easy inspection.
    out_path = Path(__file__).with_name("example_output.json")
    payload = {
        "mounts": [{"x": m.x, "y": m.y} for m in result.mounts],
        "joints": [{"x": j.x, "y": j.y} for j in result.joints],
    }
    out_path.write_text(json.dumps(payload, indent=2))
    print(f"\nWritten: {out_path}")


if __name__ == "__main__":
    main()
