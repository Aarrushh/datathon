"""Build pipeline/notebooks/NB1_lines_fleet.ipynb from the team notebook EMT_lines_buses1.ipynb.

The original notebook in the project root is only read, never changed.
Cells that still work are copied (some with small, asserted text replacements);
new cells are added for the Gate B tasks (T1-T6, T10, M1-M7).

The builder is three files in this folder:
    nb1_text.py    the narrative text: one entry per new markdown cell
    nb1_logic.py   the logic: one entry per new code cell, and the replacements in copied code cells
    nb1_build.py   this file: the order of the cells, and writing the notebook
Run:  pipeline/.venv/Scripts/python.exe -I pipeline/analysis/lines/nb1_build.py
"""

import sys
from pathlib import Path

import nbformat

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = ROOT / "EMT_lines_buses1.ipynb"
DST = ROOT / "pipeline" / "notebooks" / "NB1_lines_fleet.ipynb"

sys.path.insert(0, str(HERE))
from nb1_logic import LOGIC, PATCHES
from nb1_text import TEXT


def patched(src, pairs):
    for old, new in pairs:
        assert old in src, f"pattern not found: {old[:60]}"
        src = src.replace(old, new)
    return src


def build_cells():
    """The cells of NB1, in order."""
    orig = nbformat.read(SRC, as_version=4)
    O = [c.source for c in orig.cells]
    assert len(O) == 24, len(O)

    cells = []
    used = {"text": set(), "logic": set(), "patches": set()}

    def md(s):
        cells.append(nbformat.v4.new_markdown_cell(s.strip("\n")))

    def code(s):
        cells.append(nbformat.v4.new_code_cell(s.strip("\n")))

    def text(name):
        used["text"].add(name)
        md(TEXT[name])

    def logic(name):
        used["logic"].add(name)
        code(LOGIC[name])

    def patched_logic(number, name):
        used["patches"].add(name)
        code(patched(O[number], PATCHES[name]))

    text("title")

    # 0. settings
    text("settings")
    logic("settings")

    # 1. get the data
    text("get_data")
    logic("get_data")

    # 2. cleaning (kept as is)
    md(O[5])
    code(O[6])

    # 3. reference day
    md(O[7])
    code(O[8])
    text("reference_dates")
    logic("reference_dates")

    # 4. distances (kept)
    md(O[9])
    patched_logic(10, "distances")

    # 5. duties and supply
    md(O[11])
    patched_logic(12, "duties_supply")

    # 6. electricity + CNG factor
    text("co2_factors")
    logic("co2_factors")

    # 7. line table
    text("line_table")
    patched_logic(16, "line_table")

    # 8 to 21: new sections, each one narrative cell followed by one code cell
    for name in (
        "ridership",
        "fleet_baseline",
        "fleet_reconcile",
        "fleet_history",
        "ze_lines",
        "bus_size",
        "duties",
        "energy_strategy",
        "co2_avoided",
        "terminals_flags",
        "reconcile_published",
        "block_sensitivity",
        "range_risk_test",
        "h1_verdict",
        "missing_data",
        "route_shapes",
        "save_handoff",
        "read_back",
        "consistency_checks",
    ):
        text(name)
        logic(name)

    left_out = {
        "text": set(TEXT) - used["text"],
        "logic": set(LOGIC) - used["logic"],
        "patches": set(PATCHES) - used["patches"],
    }
    assert not any(left_out.values()), f"entries not placed in the notebook: {left_out}"
    return cells


def main():
    cells = build_cells()
    nb = nbformat.v4.new_notebook()
    nb.cells = cells
    nb.metadata = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python"},
    }
    DST.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(nb, DST)
    print("written", DST.relative_to(ROOT), "cells:", len(cells))


if __name__ == "__main__":
    main()
