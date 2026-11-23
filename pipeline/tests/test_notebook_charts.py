"""Proof V-21 (task T-040, decision D-044): every executed notebook has at least one chart saved.

Each of the five notebooks in pipeline/analysis/notebooks/ must hold at least one code cell whose saved
outputs include an image/png, so the small question each notebook answers is visible as a chart.
"""

import json
from pathlib import Path

import pytest

NOTEBOOKS = Path(__file__).resolve().parents[1] / "analysis" / "notebooks"
FIVE = [
    "NB1_lines_fleet.ipynb",
    "NB2a_depots.ipynb",
    "NB2b_roadmap.ipynb",
    "NB3_benchmark.ipynb",
    "NB4_integration_sim.ipynb",
]


def charts_saved(name):
    """Number of code cells of one notebook with an image/png in their saved outputs."""
    cells = json.loads((NOTEBOOKS / name).read_text(encoding="utf-8"))["cells"]
    return sum(
        1
        for cell in cells
        if cell.get("cell_type") == "code"
        and any("image/png" in out.get("data", {}) for out in cell.get("outputs", []))
    )


def test_the_folder_holds_the_five_notebooks():
    assert sorted(p.name for p in NOTEBOOKS.glob("*.ipynb")) == FIVE


@pytest.mark.parametrize("name", FIVE)
def test_every_notebook_has_a_chart_saved(name):
    assert charts_saved(name) >= 1, (
        f"{name} has no code cell with a saved image/png output"
    )
