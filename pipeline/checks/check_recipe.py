"""Proof V-08: the recipe exists and names every city-specific input that the depot and cost steps
read from the settings.

    python pipeline/checks/check_recipe.py

Table looked for in pipeline/analysis/handoff/ (name pattern):
    RECIPE   recipe.csv     saved by NB3 (task T-022): one row per input a city must supply, with
             the columns (NB3's names)
             input             the settings name (as in pipeline/settings/settings.py), or the name
                               of another input
             city_must_supply  yes or no: yes when another city must supply its own value
             what_it_is        what the input is, in words

Which settings the depot and cost steps read is worked out here, from the text of their code and
notebooks (STEP_SOURCES): every settings name that appears in them. The recipe must list each of
those names, and say for each whether a city supplies its own value. Reading the text executes
nothing. The script only reads.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need, need_match
from pipeline.settings import load_settings

HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"
RECIPE = ("recipe.csv",)
CITY_SPECIFIC = "city_must_supply"
MEANING = "what_it_is"
ANALYSIS = ROOT / "pipeline" / "analysis"
STEP_SOURCES = {
    "depot step": [ANALYSIS / "depots", ANALYSIS / "notebooks" / "NB2a_depots.ipynb"],
    "cost step": [ANALYSIS / "plan", ANALYSIS / "notebooks" / "NB2b_roadmap.ipynb"],
}
ANSWERS = {"yes", "no"}


def code_text(path: Path) -> str:
    if path.suffix == ".ipynb":
        cells = json.loads(path.read_text(encoding="utf-8")).get("cells", [])
        return "\n".join(
            "".join(c.get("source", [])) for c in cells if c.get("cell_type") == "code"
        )
    return path.read_text(encoding="utf-8")


def names_read(keys: set[str]) -> dict[str, set[str]]:
    """Settings names that appear in the code of each step."""
    found: dict[str, set[str]] = {}
    for step, places in STEP_SOURCES.items():
        files: list[Path] = []
        for place in places:
            need(place, f"the code of the {step}")
            files += sorted(place.glob("*.py")) if place.is_dir() else [place]
        text = "\n".join(code_text(f) for f in files)
        found[step] = {k for k in keys if re.search(rf"\b{re.escape(k)}\b", text)}
        check(
            f"the {step} reads settings",
            bool(found[step]),
            ", ".join(sorted(found[step])),
        )
    return found


def main() -> None:
    keys = set(load_settings())
    read = names_read(keys)
    table = need_match(HANDOFF, RECIPE, "the recipe (task T-022)")
    with open(table, encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    columns = ["input", CITY_SPECIFIC, MEANING]
    missing = [c for c in columns if rows and c not in rows[0]]
    if not check(
        f"the recipe has the columns {', '.join(columns)}",
        rows and not missing,
        f"missing {missing}",
    ):
        finish()
    listed = {(r["input"] or "").strip(): r for r in rows}
    for step, names in read.items():
        absent = sorted(names - set(listed))
        check(
            f"the recipe names every setting the {step} reads",
            not absent,
            f"{len(names) - len(absent)} of {len(names)} named"
            + (f"; not named: {absent}" if absent else ""),
        )
    unanswered = [
        n
        for n, r in listed.items()
        if (r[CITY_SPECIFIC] or "").strip().lower() not in ANSWERS
    ]
    check(
        f"every recipe row says yes or no to {CITY_SPECIFIC}",
        not unanswered,
        f"not answered: {unanswered[:8]}",
    )
    unexplained = [n for n, r in listed.items() if len((r[MEANING] or "").strip()) < 5]
    check(
        "every recipe row says what the input is",
        not unexplained,
        f"no meaning: {unexplained[:8]}",
    )
    city = [
        n
        for n, r in listed.items()
        if (r[CITY_SPECIFIC] or "").strip().lower() == "yes"
    ]
    check(
        "the recipe names at least one city-specific input",
        bool(city),
        ", ".join(city[:10]),
    )
    finish()


if __name__ == "__main__":
    main()
