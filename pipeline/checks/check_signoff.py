"""Proof V-13: the sign-off record lists 4 of 4 notebooks, each with one named person and its hypothesis.

    python pipeline/checks/check_signoff.py

The record is pipeline/checks/signoff.csv, one row per notebook (NB1 to NB4; NB2 is the two files
NB2a and NB2b, decision D-031), with the columns
    notebook, files, hypothesis, signed_by, signed_on

What it checks:
    the record holds exactly NB1, NB2, NB3 and NB4, each once
    every notebook file a row names exists, was executed and has no error cell
    the hypothesis is written out, and its label (H1, H2, H3) is one the notebook itself prints
    signed_by is the name of one person: not empty, not a placeholder, not two names, not an agent
    signed_on is a date written YYYY-MM-DD, not in the future

A sign-off needs a person. Nobody signs for someone else, so this check fails until four people
have each put their own name and date in the record. The script only reads.
"""

from __future__ import annotations

import csv
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need

RECORD = ROOT / "pipeline" / "checks" / "signoff.csv"
NOTEBOOKS = ROOT / "pipeline" / "analysis" / "notebooks"
COLUMNS = ["notebook", "files", "hypothesis", "signed_by", "signed_on"]
EXPECTED = ["NB1", "NB2", "NB3", "NB4"]
PLACEHOLDER = re.compile(
    r"^(-+|\?+|tbd|tba|todo|none|n/?a|name|name needed|your name|person \d|unknown|x+)$",
    re.I,
)
NOT_A_PERSON = re.compile(
    r"\b(claude|codex|gpt|chatgpt|copilot|gemini|agent|assistant|ai|bot|llm|groundwork)\b",
    re.I,
)
TWO_NAMES = re.compile(r"[,;/&+]|\band\b", re.I)
LABEL = re.compile(r"\bH[1-9]\b")


def notebook_state(path: Path) -> tuple[str, str]:
    """(what is wrong with the executed notebook or '', every text and printed line of it)."""
    try:
        cells = json.loads(path.read_text(encoding="utf-8")).get("cells", [])
    except (OSError, json.JSONDecodeError) as error:
        return f"cannot be read: {error}", ""
    code = [
        c
        for c in cells
        if c.get("cell_type") == "code" and "".join(c.get("source", [])).strip()
    ]
    text = []
    for cell in cells:
        text.append("".join(cell.get("source", [])))
        for output in cell.get("outputs", []):
            text.append("".join(output.get("text", [])))
            text.append("".join(output.get("data", {}).get("text/plain", [])))
    if not code:
        return "has no code cell", "\n".join(text)
    not_run = sum(c.get("execution_count") is None for c in code)
    errors = sum(
        any(o.get("output_type") == "error" for o in c.get("outputs", [])) for c in code
    )
    problem = []
    if not_run:
        problem.append(f"{not_run} code cell(s) not executed")
    if errors:
        problem.append(f"{errors} error cell(s)")
    return "; ".join(problem), "\n".join(text)


def person_problem(name: str) -> str:
    """Why the name is not the name of one person, or '' when it is."""
    name = name.strip()
    if not name:
        return "the name field is empty: nobody has signed"
    if PLACEHOLDER.fullmatch(name):
        return f"{name!r} is a placeholder, not a name"
    if NOT_A_PERSON.search(name):
        return f"{name!r} is not a person: a sign-off needs a person"
    if TWO_NAMES.search(name):
        return f"{name!r} names more than one person: one person signs each notebook"
    if len(name.split()) < 2 or not all(part[0].isalpha() for part in name.split()):
        return f"{name!r} is not a first name and a family name"
    return ""


def date_problem(value: str) -> str:
    value = value.strip()
    if not value:
        return "the date field is empty"
    try:
        day = datetime.date.fromisoformat(value)
    except ValueError:
        return f"{value!r} is not a date written YYYY-MM-DD"
    if day > datetime.date.today():
        return f"{value} is in the future"
    return ""


def main() -> None:
    need(RECORD, "the sign-off record")
    need(NOTEBOOKS, "the notebooks folder")
    with open(RECORD, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        header = list(reader.fieldnames or [])
    if not check(
        "the sign-off record has its columns",
        header == COLUMNS,
        ", ".join(header)
        if header == COLUMNS
        else f"found {header}, expected {COLUMNS}",
    ):
        finish()
    listed = [(row["notebook"] or "").strip() for row in rows]
    check(
        "the record lists 4 of 4 notebooks, each once",
        sorted(listed) == EXPECTED,
        f"{len(set(listed) & set(EXPECTED))} of 4 listed: {', '.join(listed)}",
    )
    signed = 0
    for row in rows:
        notebook = (row["notebook"] or "").strip()
        files = [f.strip() for f in (row["files"] or "").split(";") if f.strip()]
        states = {name: notebook_state(NOTEBOOKS / name) for name in files}
        absent = [name for name in files if not (NOTEBOOKS / name).is_file()]
        check(
            f"{notebook}: the notebook file(s) it names exist",
            bool(files) and not absent,
            ", ".join(files)
            if files and not absent
            else f"missing: {absent or 'no file named'}",
        )
        broken = [f"{name}: {state[0]}" for name, state in states.items() if state[0]]
        check(
            f"{notebook}: executed from top to bottom with no error cell",
            bool(files) and not absent and not broken,
            "; ".join(broken) if broken else f"{len(files)} file(s)",
        )
        hypothesis = (row["hypothesis"] or "").strip()
        labels = set(LABEL.findall(hypothesis))
        printed = set()
        for _, text in states.values():
            printed |= set(LABEL.findall(text))
        check(
            f"{notebook}: the hypothesis the notebook answers is written out",
            len(hypothesis) >= 20 and bool(labels) and labels <= printed,
            f"{sorted(labels)} in the record, {sorted(printed)} in the notebook"
            if hypothesis
            else "the hypothesis field is empty",
        )
        who = person_problem(row["signed_by"] or "")
        when = date_problem(row["signed_on"] or "")
        if check(
            f"{notebook}: signed off by one named person, with the date",
            not who and not when,
            "; ".join(p for p in (who, when) if p)
            or f"{row['signed_by'].strip()} on {row['signed_on'].strip()}",
        ):
            signed += 1
    check(
        "4 of 4 notebooks are signed off by 1 person each",
        signed == 4 and sorted(listed) == EXPECTED,
        f"{signed} of 4 signed",
    )
    finish()


if __name__ == "__main__":
    main()
