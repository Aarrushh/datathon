"""Proof V-12: the assumptions register has 0 open and 0 failing entries, no repeated ID, and every
tested entry names the script, notebook or file that tested it.

    python pipeline/checks/check_register.py                    the whole register
    python pipeline/checks/check_register.py --owner integration   one topic, before the merge

The register is pipeline/register/assumptions_register.csv (columns id, owner, variable, status,
gate_note, ...). How an entry is read:
    open      status "open" or "needs-team-decision", or no status
    failing   status "tested-fails"
    tested    status that starts with "tested": the entry must name what tested it. The name is
              looked for in gate_note and, when the register has them, in the columns tested_by
              and test. A name is a check script (check_...), a notebook (NB1 to NB4), or a file
              name ending in .py, .ipynb, .csv, .json, .md, .xlsx or .pdf. A named script or
              notebook must exist in the project.

--owner TOPIC checks one topic before merge_register has rebuilt the register (TOPICS below
says which assumptions files belong to which topic). For each assumption of the topic's files in
pipeline/register/assumptions/ the newer of two records counts:
    the topic file's own status, when it says open, fails, tested or verified (a tested row
    must name its test in its status, its sensitivity_check or a tested_by column), and
    otherwise the status of the same owner and variable in the register.
An assumption that is in neither record as tested or decided counts as open.

The script only reads.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need

REGISTER = ROOT / "pipeline" / "register" / "assumptions_register.csv"
ASSUMPTIONS = ROOT / "pipeline" / "register" / "assumptions"
TOPICS = {
    "lines": ["nb1-lines", "src-madrid"],
    "depots": ["nb2-depots", "research-depots"],
    "plan": ["nb2-roadmap", "research-fleet"],
    "benchmark": ["nb3-benchmark", "research-peers"],
    "integration": ["nb4-simulation"],
}
TEST_COLUMNS = ["gate_note", "tested_by", "test"]
TOPIC_TEST_COLUMNS = ["status", "sensitivity_check", "tested_by", "test"]
NAMED = re.compile(
    r"\bcheck_\w+|\bNB[1-4][ab]?\b|[\w-]+\.(?:py|ipynb|csv|json|md|xlsx|pdf)\b"
)
SEARCHED = [
    "pipeline/checks",
    "pipeline/analysis",
    "pipeline/register",
    "pipeline/evidence",
]
NOTEBOOK_FILES = {
    "NB1": "NB1_lines_fleet.ipynb",
    "NB2": "NB2a_depots.ipynb",
    "NB2a": "NB2a_depots.ipynb",
    "NB2b": "NB2b_roadmap.ipynb",
    "NB3": "NB3_benchmark.ipynb",
    "NB4": "NB4_integration_sim.ipynb",
}


def read_rows(path: Path) -> tuple[list[str], list[dict]]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def kind_of(status: str) -> str:
    """open, failing, tested, decided or other, from a status text."""
    s = (status or "").strip().lower()
    if (
        not s
        or s.startswith("open")
        or "needs-team-decision" in s
        or "decision needed" in s
    ):
        return "open"
    if "tested-fails" in s or re.search(r"\bfails?\b", s):
        return "failing"
    if s.startswith(("tested", "verified")):
        return "tested"
    if s.startswith(("team-decided", "decided")):
        return "decided"
    return "other"


_names: set[str] = set()


def project_names() -> set[str]:
    """The names of the scripts and notebooks in the project (file names and names without .py)."""
    if not _names:
        for folder in SEARCHED:
            for path in (ROOT / folder).rglob("*"):
                if path.suffix in (".py", ".ipynb") and path.is_file():
                    _names.update({path.name, path.stem})
    return _names


def test_problem(row: dict, columns: list[str]) -> str:
    """Why a tested entry does not name what tested it, or '' when it does."""
    text = " ".join((row.get(column) or "") for column in columns)
    found = [m.group(0) for m in NAMED.finditer(text)]
    if not found:
        return "names no script, notebook or file"
    for name in found:
        if name in NOTEBOOK_FILES:
            if (ROOT / "pipeline/analysis/notebooks" / NOTEBOOK_FILES[name]).is_file():
                return ""
        elif name.startswith("check_") or name.endswith((".py", ".ipynb")):
            if name in project_names():
                return ""
        else:
            return ""
    return f"names {found[:3]}, which is not in the project"


def label(row: dict) -> str:
    return row.get("id") or f"{row.get('owner', '')}/{row.get('variable', '')}"


def report(rows: list[dict], test_columns: dict[int, list[str]], where: str) -> None:
    """Record the open, failing and unnamed-test checks over rows that carry a '_kind'."""
    total = len(rows)
    still_open = [label(r) for r in rows if r["_kind"] == "open"]
    failing = [label(r) for r in rows if r["_kind"] == "failing"]
    tested = [r for r in rows if r["_kind"] == "tested"]
    unnamed = [
        f"{label(r)}: {problem}"
        for r in tested
        if (problem := test_problem(r, test_columns[id(r)]))
    ]
    check(
        f"{where}: 0 open entries",
        total > 0 and not still_open,
        f"{len(still_open)} of {total} open"
        + (
            f": {', '.join(still_open[:12])}" + (" ..." if still_open[12:] else "")
            if still_open
            else ""
        ),
    )
    check(
        f"{where}: 0 failing entries",
        total > 0 and not failing,
        f"{len(failing)} of {total} failing"
        + (f": {', '.join(failing[:12])}" if failing else ""),
    )
    check(
        f"{where}: every tested entry names the script, notebook or file that tested it",
        total > 0 and not unnamed,
        f"{len(tested) - len(unnamed)} of {len(tested)} tested entries name their test"
        + (f"; first without: {'; '.join(unnamed[:6])}" if unnamed else ""),
    )


def whole_register() -> None:
    header, rows = read_rows(need(REGISTER, "the assumptions register"))
    wanted = ["id", "owner", "variable", "status"]
    if not check(
        "the register has the columns id, owner, variable and status",
        set(wanted) <= set(header),
        ", ".join(header),
    ):
        finish()
    ids = [(row["id"] or "").strip() for row in rows]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    check(
        "no register ID is repeated or empty",
        bool(ids) and not repeated and all(ids),
        f"{len(ids)} entries, {len(set(ids))} IDs"
        + (f"; repeated: {repeated[:8]}" if repeated else ""),
    )
    columns = [c for c in TEST_COLUMNS if c in header]
    for row in rows:
        row["_kind"] = kind_of(row["status"])
    report(rows, {id(row): columns for row in rows}, "the register")


def one_topic(topic: str) -> None:
    owners = TOPICS[topic]
    need(ASSUMPTIONS, "the folder of assumptions files")
    header, register = read_rows(need(REGISTER, "the assumptions register"))
    in_register = {
        ((r.get("owner") or "").strip(), (r.get("variable") or "").strip()): r
        for r in register
    }
    register_columns = [c for c in TEST_COLUMNS if c in header]
    rows, test_columns = [], {}
    for owner in owners:
        topic_header, topic_rows = read_rows(
            need(ASSUMPTIONS / f"{owner}.csv", f"the assumptions file of {owner}")
        )
        if not check(
            f"{owner}.csv has the columns variable and status",
            {"variable", "status"} <= set(topic_header),
            ", ".join(topic_header),
        ):
            continue
        variables = [(r["variable"] or "").strip() for r in topic_rows]
        repeated = sorted({v for v in variables if variables.count(v) > 1})
        check(
            f"{owner}.csv: no variable is repeated or empty",
            bool(variables) and not repeated and all(variables),
            f"{len(variables)} assumptions"
            + (f"; repeated: {repeated[:6]}" if repeated else ""),
        )
        own_columns = [c for c in TOPIC_TEST_COLUMNS if c in topic_header]
        for row in topic_rows:
            variable = (row["variable"] or "").strip()
            entry = {"owner": owner, "variable": variable, **row}
            entry["_kind"] = kind_of(row["status"])
            test_columns[id(entry)] = own_columns
            if entry["_kind"] in ("other", "decided"):
                recorded = in_register.get((owner, variable))
                if recorded is None:
                    entry["_kind"] = "open" if entry["_kind"] == "other" else "decided"
                else:
                    entry = {**recorded, "_kind": kind_of(recorded["status"])}
                    test_columns[id(entry)] = register_columns
            rows.append(entry)
    report(rows, test_columns, f"topic {topic} ({', '.join(owners)})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Check the assumptions register.")
    parser.add_argument(
        "--owner",
        choices=sorted(TOPICS),
        help="check one topic's assumptions, before the register is merged",
    )
    args = parser.parse_args()
    if args.owner:
        one_topic(args.owner)
    else:
        whole_register()
    finish()


if __name__ == "__main__":
    main()
