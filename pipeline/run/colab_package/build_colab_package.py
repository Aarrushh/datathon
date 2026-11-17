"""Build the Colab hand-over package (task T-037, decisions D-032 to D-034).

The package is one folder, colab_package/Datathon/, that the user drags into Google Drive. It
holds the overview, a start-here page, the five notebook files, File_1 to File_4 as they stand,
every input the notebooks read, each topic's assumptions files, and a start_state copy of the
notebooks, tables and files. In the package copy of each notebook the owner's outline cell is
replaced by the complete instructions kept in the instructions folder next to this script.

    python pipeline/run/colab_package/build_colab_package.py           build the package
    python pipeline/run/colab_package/build_colab_package.py --check   check the built package

The script only copies files and replaces one markdown cell. It runs no notebook and changes
nothing outside colab_package/. Git does not track colab_package/ (D-032).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PIPELINE = ROOT / "pipeline"
OUT = ROOT / "colab_package" / "Datathon"
BUILT_MARK = ".built_by_build_colab_package"
MARK = "## OWNER TO-DO OUTLINE (remove before submission)"

# Notebook file -> the instructions file that replaces its outline cell.
NOTEBOOKS = {
    "NB1_lines_fleet.ipynb": "NB1.md",
    "NB2a_depots.ipynb": "NB2a.md",
    "NB2b_roadmap.ipynb": "NB2b.md",
    "NB3_benchmark.ipynb": "NB3.md",
    "NB4_integration_sim.ipynb": "NB4.md",
}
WAVE4_TASKS = [f"T-{n:03d}" for n in range(15, 25)]

# The saved raw copies the notebooks open, relative to pipeline/evidence/data_raw/.
RAW_INPUTS = [
    "emt_gtfs/transitemt.zip",
    "emt_supply/2026busoferta.zip",
    "fleet/vehicles.csv",
    "emt_ridership/2026demdialineafranjaanual.csv",
    "emt_calendar/calendar.csv",
    "emt_lines/linesemt.csv",
    "ree/ree_2025_emisiones_nacional_year.json",
    "peers/helsinki/hsl.zip",
    "peers/berlin/vbb_gtfs.zip",
    "peers/brussels/stib_gtfs.zip",
    "peers/paris/IDFM-gtfs.zip",
]
# Whole folders copied as they are, relative to pipeline/.
FOLDERS = [
    "evidence/tables",
    "analysis/handoff",
    "analysis/files",
    "register/assumptions",
]
SINGLE_FILES = ["register/assumptions_register.csv"]
# Project code a notebook imports (the NB2b set-up cell imports the settings and the shared helpers).
CODE_FOLDERS = ["settings", "common"]
# Where a file name written in a notebook may live, relative to the package's pipeline folder.
SEARCH_DIRS = [
    "evidence/data_raw",
    "evidence/tables",
    "analysis/handoff",
    "analysis/handoff/sim",
    "analysis/files",
    "analysis/notebooks",
    ".",
]
FILE_LITERAL = re.compile(r"""["']([^"'\n]+?\.(?:csv|zip|json|geojson|ipynb))["']""")
OPEN_PLACEHOLDER = re.compile(r"\{\{OPEN:([^}]+)\}\}")
OPEN_STATUSES = ("open", "tested-fails")

results: list[tuple[bool, str, str]] = []


def check(name: str, ok: bool, detail: str) -> bool:
    """Record one pass or fail with its detail; main() exits with an error if anything failed."""
    results.append((bool(ok), name, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    return bool(ok)


def cell_text(cell: dict) -> str:
    source = cell.get("source", "")
    return source if isinstance(source, str) else "".join(source)


def open_assumptions_table(owners: list[str]) -> str:
    """A markdown table of the register rows of these owners that are open or failing."""
    with (PIPELINE / "register" / "assumptions_register.csv").open(
        encoding="utf-8", newline=""
    ) as fh:
        rows = [
            r
            for r in csv.DictReader(fh)
            if r["owner"] in owners and r["status"] in OPEN_STATUSES
        ]
    rows.sort(key=lambda r: (owners.index(r["owner"]), r["id"]))

    def clean(text: str) -> str:
        return " ".join(text.replace("|", "/").split())

    lines = [
        "| ID | Assumptions file | What is assumed | Value or range | Status |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['id']} | `{r['source_file']}` | {clean(r['variable'])} | {clean(r['value_or_range'])} | {r['status']} |"
        )
    return "\n".join(lines)


def instructions(md_name: str) -> str:
    """The full instruction text of one notebook: its own file, then the part shared by all."""
    text = (HERE / "instructions" / md_name).read_text(encoding="utf-8").rstrip("\n")
    common = (
        (HERE / "instructions" / "common.md").read_text(encoding="utf-8").strip("\n")
    )
    text = OPEN_PLACEHOLDER.sub(
        lambda m: open_assumptions_table([o.strip() for o in m.group(1).split(",")]),
        text,
    )
    return text + "\n\n" + common


def source_lines(text: str) -> list[str]:
    parts = text.split("\n")
    return [p + "\n" for p in parts[:-1]] + [parts[-1]]


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def build_notebook(name: str, md_name: str, dst_dir: Path) -> bool:
    src = PIPELINE / "analysis" / "notebooks" / name
    if not src.is_file():
        print(
            f"MISSING  {name}: not in pipeline/analysis/notebooks/ (task T-036 makes NB2a and NB2b)"
        )
        return False
    nb = json.loads(src.read_text(encoding="utf-8"))
    cell = {
        "cell_type": "markdown",
        "metadata": {},
        "source": source_lines(instructions(md_name)),
    }
    if nb["cells"] and first_line(cell_text(nb["cells"][0])) == MARK:
        cell["metadata"] = nb["cells"][0].get("metadata", {})
        if "id" in nb["cells"][0]:
            cell["id"] = nb["cells"][0]["id"]
        nb["cells"][0] = cell
    else:
        nb["cells"].insert(0, cell)
    dst_dir.mkdir(parents=True, exist_ok=True)
    (dst_dir / name).write_text(
        json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"notebook {name}: instructions from {md_name}, {len(nb['cells'])} cells, outputs kept"
    )
    return True


def first_line(text: str) -> str:
    return text.split("\n", 1)[0].strip()


def build() -> int:
    if OUT.exists():
        if not (OUT / BUILT_MARK).is_file():
            print(
                f"STOP: {OUT} exists and was not made by this script. Move it away and run again."
            )
            return 1
        shutil.rmtree(OUT)
    pkg = OUT / "pipeline"
    pkg.mkdir(parents=True)
    (OUT / BUILT_MARK).write_text(
        "Made by pipeline/run/colab_package/build_colab_package.py\n", encoding="utf-8"
    )

    copy_file(ROOT / "TEAM_OVERVIEW.md", OUT / "TEAM_OVERVIEW.md")
    copy_file(HERE / "START_HERE.md", OUT / "START_HERE.md")
    for rel in RAW_INPUTS:
        copy_file(
            PIPELINE / "evidence" / "data_raw" / rel,
            pkg / "evidence" / "data_raw" / rel,
        )
    for rel in FOLDERS:
        shutil.copytree(
            PIPELINE / rel,
            pkg / rel,
            ignore=shutil.ignore_patterns("__pycache__", "*.py"),
        )
    for rel in SINGLE_FILES:
        copy_file(PIPELINE / rel, pkg / rel)
    for rel in CODE_FOLDERS:
        shutil.copytree(
            PIPELINE / rel, pkg / rel, ignore=shutil.ignore_patterns("__pycache__")
        )
    if (PIPELINE / "__init__.py").is_file():
        copy_file(PIPELINE / "__init__.py", pkg / "__init__.py")

    built = [
        build_notebook(name, md, pkg / "analysis" / "notebooks")
        for name, md in NOTEBOOKS.items()
    ]

    start = OUT / "start_state"
    for rel in ("analysis/handoff", "analysis/files", "analysis/notebooks"):
        shutil.copytree(pkg / rel, start / rel.split("/")[-1])

    files = [p for p in OUT.rglob("*") if p.is_file()]
    size_mb = sum(p.stat().st_size for p in files) / 1e6
    print(
        f"built {OUT.relative_to(ROOT).as_posix()}: {len(files)} files, {size_mb:.0f} MB"
    )
    if not all(built):
        print("The package is not complete: a notebook is missing (see above).")
        return 1
    return 0


def check_package() -> int:
    pkg = OUT / "pipeline"
    if not check("package folder", pkg.is_dir(), OUT.relative_to(ROOT).as_posix()):
        return 1
    for name in ("START_HERE.md", "TEAM_OVERVIEW.md"):
        check(
            name,
            (OUT / name).is_file() and (OUT / name).stat().st_size > 0,
            "present and not empty",
        )

    for rel in RAW_INPUTS:
        src, dst = (
            PIPELINE / "evidence" / "data_raw" / rel,
            pkg / "evidence" / "data_raw" / rel,
        )
        same = (
            dst.is_file()
            and src.is_file()
            and dst.stat().st_size == src.stat().st_size > 0
        )
        check(
            f"raw input {rel}",
            same,
            "same size as the saved copy" if same else "missing or different",
        )
    for n in range(1, 5):
        rel = f"analysis/files/File_{n}.csv"
        same = (pkg / rel).is_file() and (pkg / rel).read_bytes() == (
            PIPELINE / rel
        ).read_bytes()
        check(
            f"File_{n}.csv",
            same,
            "identical to the file in the repository"
            if same
            else "missing or different",
        )
    register = pkg / "register" / "assumptions_register.csv"
    check("assumptions register", register.is_file(), "present")
    for rel in ("handoff", "files", "notebooks"):
        folder = OUT / "start_state" / rel
        check(
            f"start_state/{rel}",
            folder.is_dir() and any(folder.iterdir()),
            "present and not empty",
        )

    task_homes: dict[str, list[str]] = {t: [] for t in WAVE4_TASKS}
    for name in NOTEBOOKS:
        path = pkg / "analysis" / "notebooks" / name
        if not check(f"{name} present", path.is_file(), "in the package"):
            continue
        cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
        head = cell_text(cells[0])
        ok = (
            cells[0]["cell_type"] == "markdown"
            and first_line(head) == MARK
            and "{{" not in head
        )
        check(
            f"{name} instructions cell",
            ok,
            "first cell, marked, no unfilled placeholder",
        )
        for task in WAVE4_TASKS:
            if re.search(rf"^### \d+\. Task {task}:", head, flags=re.M):
                task_homes[task].append(name)
        missing = sorted(set(unresolved_inputs(cells, pkg)))
        check(
            f"{name} inputs",
            not missing,
            "every file it names is in the package"
            if not missing
            else f"not found: {missing}",
        )
        errors = [
            i
            for i, c in enumerate(cells)
            if c["cell_type"] == "code"
            and any(o.get("output_type") == "error" for o in c.get("outputs", []))
        ]
        check(
            f"{name} saved outputs",
            not errors,
            "no error cell" if not errors else f"error in cells {errors}",
        )
    for task, homes in task_homes.items():
        check(
            f"{task} instructions",
            len(homes) == 1,
            f"in {homes[0]}" if len(homes) == 1 else f"found in {homes}",
        )

    failed = [name for ok, name, _ in results if not ok]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks pass")
    return 1 if failed else 0


def unresolved_inputs(cells: list[dict], pkg: Path) -> list[str]:
    """File names written in the code cells that are nowhere in the package."""
    missing = []
    for cell in cells:
        if cell["cell_type"] != "code":
            continue
        for literal in FILE_LITERAL.findall(cell_text(cell)):
            if "http" in literal or any(ch in literal for ch in "{}*% "):
                continue
            if not any((pkg / folder / literal).is_file() for folder in SEARCH_DIRS):
                missing.append(literal)
    return missing


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build or check the Colab hand-over package."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="check the built package and change nothing",
    )
    args = parser.parse_args()
    return check_package() if args.check else build()


if __name__ == "__main__":
    sys.exit(main())
