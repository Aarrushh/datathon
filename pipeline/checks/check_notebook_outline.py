"""Check the owner's to-do outline in the five notebooks (task T-033, decisions D-029 and D-031).

The outline is one markdown cell at the very top of each notebook. Its first line is
    ## OWNER TO-DO OUTLINE (remove before submission)

    python pipeline/checks/check_notebook_outline.py            every notebook must have the cell
    python pipeline/checks/check_notebook_outline.py --absent   no notebook may have it (final check)

Both modes exit with an error when a notebook is missing or cannot be read, so a pass never
comes from an absent input. The script only reads the notebooks.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOKS = ROOT / "pipeline" / "analysis" / "notebooks"
MARK = "## OWNER TO-DO OUTLINE (remove before submission)"
# Per notebook: the text the outline cell must hold besides its first line.
EXPECTED = {
    "NB1_lines_fleet.ipynb": [],
    "NB2a_depots.ipynb": ["### Depot part"],
    "NB2b_roadmap.ipynb": ["### Roadmap part"],
    "NB3_benchmark.ipynb": [],
    "NB4_integration_sim.ipynb": ["Not decided yet"],
}

results: list[tuple[bool, str, str]] = []


def check(name: str, ok: bool, detail: str) -> bool:
    """Record one pass or fail with its detail; main() exits with an error if anything failed."""
    results.append((bool(ok), name, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    return bool(ok)


def read_cells(name: str) -> list[tuple[str, str]] | None:
    """The (cell type, text) of every cell, or None when the notebook cannot be read."""
    path = NOTEBOOKS / name
    try:
        cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    out = []
    for cell in cells:
        source = cell.get("source", "")
        text = source if isinstance(source, str) else "".join(source)
        out.append((cell.get("cell_type", ""), text))
    return out


def first_line(text: str) -> str:
    return text.split("\n", 1)[0].strip()


def check_present(name: str, cells: list[tuple[str, str]], parts: list[str]) -> None:
    kind, text = cells[0] if cells else ("", "")
    at_top = kind == "markdown" and first_line(text) == MARK
    check(
        f"{name} starts with the outline cell",
        at_top,
        "first cell is the outline"
        if at_top
        else f"first cell is {kind or 'absent'} and starts with {first_line(text)[:60]!r}",
    )
    holding = [i for i, (_, t) in enumerate(cells) if MARK in t]
    check(
        f"{name} has the outline once",
        len(holding) == 1,
        f"{len(holding)} cell(s) hold the outline line",
    )
    for part in parts:
        check(
            f"{name} outline holds {part!r}",
            at_top and part in text,
            "found" if at_top and part in text else "not found in the first cell",
        )


def check_absent(name: str, cells: list[tuple[str, str]]) -> None:
    holding = [i for i, (_, t) in enumerate(cells) if MARK in t]
    check(
        f"{name} has no outline cell",
        not holding,
        "none found" if not holding else f"still in cell(s) {holding}",
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check the owner's to-do outline cell in the five notebooks."
    )
    parser.add_argument(
        "--absent",
        action="store_true",
        help="final check: fail when any notebook still has the outline cell",
    )
    args = parser.parse_args()
    results.clear()
    for name, parts in EXPECTED.items():
        cells = read_cells(name)
        if not check(
            f"{name} can be read",
            cells is not None,
            "read" if cells is not None else f"missing or unreadable in {NOTEBOOKS}",
        ):
            continue
        if args.absent:
            check_absent(name, cells)
        else:
            check_present(name, cells, parts)
    failed = [r for r in results if not r[0]]
    print(f"{len(results) - len(failed)} passed, {len(failed)} failed")
    return 1 if failed or not results else 0


if __name__ == "__main__":
    sys.exit(main())
