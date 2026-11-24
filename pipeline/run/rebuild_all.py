"""rebuild_all: the one command that rebuilds everything in order (layer L-08).

    python pipeline/run/rebuild_all.py                   run the steps in order
    python pipeline/run/rebuild_all.py --with-evidence   also run the evidence table builders
    python pipeline/run/rebuild_all.py --from-builders   also run the notebook builders first
    python pipeline/run/rebuild_all.py --notebooks       run only the five notebooks
    python pipeline/run/rebuild_all.py --list            print the steps without running them

The steps, in order (decision D-027: only steps that exist today and need no internet):
    evidence       the evidence table builders, which read the saved raw copies in
                   pipeline/evidence/data_raw/. A script that downloads is never run.
                   They run only with --with-evidence (decision D-028), because they
                   write over rows that were added to their tables by hand.
    notebooks      the execution of each of the five notebooks (decision D-031: NB2 is NB2a
                   and NB2b, and NB2b reads the tables NB2a saves). The notebook builders run
                   only with --from-builders (decision D-030, rule R-15), because a builder
                   regenerates its notebook and overwrites the edits of its owner.
    checks         the stage checks that only read: the ones that open the internet and the
                   ones that write the assumptions register are left out.
    deliverables   the story page, the report and the pitch.

There is no register step yet, because no script that merges the register exists.

Every step runs with the project environment (pipeline/.venv) as its own process. The run stops
at the first step that fails, with a plain message. No step may use the internet: each process
is started with a web proxy that does not exist, so a download attempt fails instead of fetching
newer data than the saved copies.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOKS = ROOT / "pipeline" / "analysis" / "notebooks"
NOTEBOOK_TIMEOUT_S = 3600
NO_INTERNET = {
    "HTTP_PROXY": "http://127.0.0.1:9",
    "HTTPS_PROXY": "http://127.0.0.1:9",
    "ALL_PROXY": "http://127.0.0.1:9",
    "NO_PROXY": "",
}

# (group, kind, target). kind "script": a Python file, relative to the project folder.
# kind "notebook": a file in pipeline/analysis/notebooks/ that is executed in place.
STEPS = [
    ("evidence", "script", "pipeline/evidence/madrid/src_madrid_profile.py"),
    ("evidence", "script", "pipeline/evidence/depots/depots_build_tables.py"),
    ("evidence", "script", "pipeline/evidence/fleet/rf_build_tables.py"),
    ("evidence", "script", "pipeline/evidence/peers/peers_build_tables.py"),
    ("notebooks", "script", "pipeline/analysis/lines/nb1_build.py"),
    ("notebooks", "notebook", "NB1_lines_fleet.ipynb"),
    ("notebooks", "script", "pipeline/analysis/depots/nb2_depots_build.py"),
    ("notebooks", "notebook", "NB2a_depots.ipynb"),
    ("notebooks", "script", "pipeline/analysis/plan/nb2_roadmap_build.py"),
    ("notebooks", "notebook", "NB2b_roadmap.ipynb"),
    ("notebooks", "script", "pipeline/analysis/benchmark/nb3_build.py"),
    ("notebooks", "notebook", "NB3_benchmark.ipynb"),
    ("notebooks", "script", "pipeline/analysis/integration/nb4_build.py"),
    ("notebooks", "notebook", "NB4_integration_sim.ipynb"),
    ("checks", "script", "pipeline/checks/stage/check_A_factors.py"),
    ("checks", "script", "pipeline/checks/stage/check_A_files.py"),
    ("checks", "script", "pipeline/checks/stage/check_A_fleet.py"),
    ("checks", "script", "pipeline/checks/stage/check_A_h1.py"),
    ("checks", "script", "pipeline/checks/stage/check_A_miteco2.py"),
    ("checks", "script", "pipeline/checks/stage/check_A_power.py"),
    ("checks", "script", "pipeline/checks/stage/check_A_refday.py"),
    ("checks", "script", "pipeline/checks/stage/check_B_duties.py"),
    ("checks", "script", "pipeline/checks/stage/check_B_fleet.py"),
    ("checks", "script", "pipeline/checks/stage/check_B_lines.py"),
    ("checks", "script", "pipeline/checks/stage/check_B_notebook.py"),
    ("checks", "script", "pipeline/checks/stage/check_C_annex.py"),
    ("checks", "script", "pipeline/checks/stage/check_C_files.py"),
    ("checks", "script", "pipeline/checks/stage/check_C_notebook.py"),
    ("checks", "script", "pipeline/checks/stage/check_D_file1.py"),
    ("checks", "script", "pipeline/checks/stage/check_D_helsinki.py"),
    ("checks", "script", "pipeline/checks/stage/check_D_notebooks.py"),
    ("checks", "script", "pipeline/checks/stage/check_D_sim.py"),
    ("deliverables", "script", "pipeline/deliverables/page/build_simulation.py"),
    ("deliverables", "script", "pipeline/deliverables/report/build_report.py"),
    ("deliverables", "script", "pipeline/deliverables/pitch/build_deck.py"),
]


def is_evidence(step: tuple[str, str, str]) -> bool:
    return step[0] == "evidence"


def is_builder(step: tuple[str, str, str]) -> bool:
    """True for a notebook builder: a script that regenerates a notebook."""
    return step[0] == "notebooks" and step[1] == "script"


def skip_option(step: tuple[str, str, str]) -> str:
    """The option that makes a step that is skipped by default run."""
    return "--from-builders" if is_builder(step) else "--with-evidence"


def project_python() -> str:
    """The Python of the project environment, or the one running this script when there is none."""
    for candidate in (
        ROOT / "pipeline/.venv/Scripts/python.exe",
        ROOT / "pipeline/.venv/bin/python",
    ):
        if candidate.is_file():
            return str(candidate)
    return sys.executable


def describe(kind: str, target: str) -> str:
    if kind == "notebook":
        return f"execute pipeline/analysis/notebooks/{target}"
    return f"run {target}"


def command(kind: str, target: str) -> tuple[list[str], Path]:
    """The command of one step and the folder it runs in."""
    python = project_python()
    if kind == "notebook":
        return (
            [
                python,
                "-m",
                "nbconvert",
                "--to",
                "notebook",
                "--execute",
                "--inplace",
                target,
                f"--ExecutePreprocessor.timeout={NOTEBOOK_TIMEOUT_S}",
            ],
            NOTEBOOKS,
        )
    return [python, "-I", str(ROOT / target)], ROOT


def notebook_problems(name: str) -> list[str]:
    """What stops an executed notebook from counting: an error cell, or a code cell that did not run."""
    path = NOTEBOOKS / name
    try:
        cells = json.loads(path.read_text(encoding="utf-8")).get("cells", [])
    except (OSError, json.JSONDecodeError, AttributeError) as error:
        return [f"{name} cannot be read: {error}"]
    code_cells = [
        c
        for c in cells
        if c.get("cell_type") == "code" and "".join(c.get("source", [])).strip()
    ]
    problems = []
    if not code_cells:
        problems.append(f"{name} has no code cell")
    for number, cell in enumerate(code_cells, 1):
        if cell.get("execution_count") is None:
            problems.append(f"{name}: code cell {number} was not executed")
        if any(o.get("output_type") == "error" for o in cell.get("outputs", [])):
            problems.append(f"{name}: code cell {number} ended with an error")
    return problems


def run_step(kind: str, target: str) -> list[str]:
    """Run one step. Returns the problems; an empty list means the step passed."""
    if kind == "script" and not (ROOT / target).is_file():
        return [f"{target} does not exist"]
    if kind == "notebook" and not (NOTEBOOKS / target).is_file():
        return [f"pipeline/analysis/notebooks/{target} does not exist"]
    args, folder = command(kind, target)
    code = subprocess.call(args, cwd=folder, env={**os.environ, **NO_INTERNET})
    if code != 0:
        return [f"the command ended with exit code {code}"]
    return notebook_problems(target) if kind == "notebook" else []


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Rebuild everything in order: evidence, notebooks, checks, deliverables."
    )
    parser.add_argument(
        "--list", action="store_true", help="print the steps without running them"
    )
    parser.add_argument(
        "--with-evidence",
        action="store_true",
        help="also run the evidence table builders, which are skipped by default",
    )
    parser.add_argument(
        "--notebooks",
        action="store_true",
        help="run only the five notebooks",
    )
    parser.add_argument(
        "--from-builders",
        action="store_true",
        help="also run the notebook builders, which are skipped by default "
        "because they regenerate the notebooks and overwrite the owners' edits",
    )
    args = parser.parse_args()
    in_scope = [s for s in STEPS if s[0] == "notebooks"] if args.notebooks else STEPS
    skipped = [
        s
        for s in in_scope
        if (is_evidence(s) and not args.with_evidence)
        or (is_builder(s) and not args.from_builders)
    ]
    steps = [s for s in in_scope if s not in skipped]
    total = len(steps)
    if args.list:
        for step in skipped:
            group, kind, target = step
            print(
                f"skipped   {group:<12}  {describe(kind, target)}  "
                f"(skipped by default, runs only with {skip_option(step)})"
            )
        for number, (group, kind, target) in enumerate(steps, 1):
            print(f"{number:>2} of {total}  {group:<12}  {describe(kind, target)}")
        print(f"{total} steps listed, {len(skipped)} skipped by default, none run")
        return 0
    for step in skipped:
        group, kind, target = step
        print(
            f"SKIPPED  {group}: {describe(kind, target)} (runs only with {skip_option(step)})"
        )
    started = time.time()
    for number, (group, kind, target) in enumerate(steps, 1):
        print(
            f"STEP {number} of {total}  {group}: {describe(kind, target)}", flush=True
        )
        step_started = time.time()
        problems = run_step(kind, target)
        seconds = time.time() - step_started
        if problems:
            for problem in problems:
                print(f"FAIL  step {number} of {total}  {group}: {problem}")
            print(
                f"rebuild stopped at step {number} of {total} ({describe(kind, target)}); "
                f"the {total - number} step(s) after it were not run"
            )
            return 1
        print(f"PASS  step {number} of {total}  in {seconds:.0f} s", flush=True)
    print(
        f"rebuild finished: {total} of {total} steps passed in {time.time() - started:.0f} s"
        f" | skipped by default: {len(skipped)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
