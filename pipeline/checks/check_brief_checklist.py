"""Proof V-14: the brief checklist holds every requirement for each of the 5 deliverables, and
100 % are marked met.

    python pipeline/checks/check_brief_checklist.py

The checklist is pipeline/checks/brief_checklist.csv, one row per requirement, with the columns
    deliverable   1 to 5 (code, output files, BI visualisation, report, pitch)
    item          D<deliverable>-<number>, unique
    requirement   the requirement in short words
    brief_text    the words of the brief that set it, copied exactly (spaces may differ)
    status        met or not met
    evidence      for a met row: the files that show it, separated by ;
    proof         for a met row, when a proof shows it: the proof IDs (V-xx), separated by ;
    note          for a row not met: what is missing

What it checks, against pipeline/run/docs/brief.txt:
    1. every row's brief_text is in the brief's section for its deliverable (5.1 to 5.5)
    2. completeness: every sentence of those sections that sets a requirement (it holds one of the
       words in REQUIREMENT_WORDS) contains the brief_text of at least one row, so no requirement
       of the brief is left off; each deliverable has at least one row
    3. a met row has evidence: every file it names exists and is not empty, and every proof it
       names is run here (its command from groundwork/verification.md) and passes
    4. 100 % of the rows of each deliverable are marked met

The script only reads; the proofs it runs only read too.
"""

from __future__ import annotations

import csv
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need

CHECKLIST = ROOT / "pipeline" / "checks" / "brief_checklist.csv"
BRIEF = ROOT / "pipeline" / "run" / "docs" / "brief.txt"
VERIFICATION = ROOT / "groundwork" / "verification.md"
DELIVERABLES = {
    "1": "code",
    "2": "output files",
    "3": "BI visualisation",
    "4": "report",
    "5": "pitch",
}
SECTION_STARTS = [
    "5.1 Deliverable 1",
    "5.2 Deliverable 2",
    "5.3 Deliverable 3",
    "5.4 Deliverable 4",
    "5.5 Deliverable 5",
    "6. Evaluation Criteria",
]
SECTION_AFTER = "All deliverables must be submitted"
REQUIREMENT_WORDS = re.compile(
    r"\b(must|submit|include|exactly|required|do not|at least|provide|should)\b", re.I
)
SENTENCE_END = re.compile(r"(?<=[.;:])\s+(?=[A-Z0-9])")
COLUMNS = [
    "deliverable",
    "item",
    "requirement",
    "brief_text",
    "status",
    "evidence",
    "proof",
    "note",
]
MET, NOT_MET = "met", "not met"
PROOF_TIMEOUT_S = 3600
MIN_TEXT = 15


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def sections() -> dict[str, str]:
    text = re.sub(r"\s+", " ", need(BRIEF, "the brief").read_text(encoding="utf-8"))
    start = text.find(SECTION_AFTER)
    marks = [text.find(head, start) for head in SECTION_STARTS]
    if not check(
        "the brief has sections 5.1 to 5.5",
        start >= 0 and all(m >= 0 for m in marks),
        marks,
    ):
        finish()
    return {str(n + 1): text[marks[n] : marks[n + 1]] for n in range(5)}


def proof_commands() -> dict[str, str]:
    commands = {}
    for line in (
        need(VERIFICATION, "the proofs table").read_text(encoding="utf-8").splitlines()
    ):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and re.fullmatch(r"V-\d+", cells[0]):
            commands[cells[0]] = cells[4].strip("`")
    return commands


def run_proof(proof: str, commands: dict[str, str], seen: dict[str, bool]) -> bool:
    if proof in seen:
        return seen[proof]
    command = commands.get(proof, "")
    script = next((t for t in command.split() if t.endswith(".py")), "")
    ok = False
    if (
        script
        and script != "pipeline/checks/check_brief_checklist.py"
        and (ROOT / script).is_file()
    ):
        args = command.split()
        args[0] = sys.executable if args[0] == "python" else args[0]
        try:
            ok = (
                subprocess.run(
                    args, cwd=ROOT, capture_output=True, timeout=PROOF_TIMEOUT_S
                ).returncode
                == 0
            )
        except subprocess.TimeoutExpired:
            ok = False
    check(f"proof {proof} passes", ok, command or "no such proof")
    seen[proof] = ok
    return ok


def main() -> None:
    brief = sections()
    with open(
        need(CHECKLIST, "the brief checklist"), encoding="utf-8-sig", newline=""
    ) as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        header = list(reader.fieldnames or [])
    if not check("the checklist has its columns", header == COLUMNS, f"found {header}"):
        finish()
    items = [r["item"] for r in rows]
    check("every item is unique", len(items) == len(set(items)), f"{len(items)} items")

    misplaced = [
        r["item"]
        for r in rows
        if len(flat(r["brief_text"])) < MIN_TEXT
        or flat(r["brief_text"]) not in flat(brief.get(r["deliverable"], ""))
    ]
    check(
        "every brief_text is copied from its deliverable's section",
        not misplaced,
        f"not found: {misplaced[:10]}",
    )

    commands, seen = proof_commands(), {}
    for number, name in DELIVERABLES.items():
        mine = [r for r in rows if r["deliverable"].strip() == number]
        texts = [flat(r["brief_text"]) for r in mine if r["brief_text"].strip()]
        sentences = [
            s for s in SENTENCE_END.split(brief[number]) if REQUIREMENT_WORDS.search(s)
        ]
        uncovered = [s[:70] for s in sentences if not any(t in flat(s) for t in texts)]
        check(
            f"deliverable {number} ({name}): every requirement of the brief is listed",
            mine and not uncovered,
            f"{len(sentences) - len(uncovered)} of {len(sentences)} requirement sentences listed"
            + (f"; not listed: {uncovered[:3]}" if uncovered else ""),
        )
        bad, met = [], 0
        for r in mine:
            status = r["status"].strip().lower()
            if status not in (MET, NOT_MET):
                bad.append(f"{r['item']}: status {r['status']!r}")
                continue
            if status == NOT_MET:
                continue
            files = [f.strip() for f in r["evidence"].split(";") if f.strip()]
            proofs = [p.strip() for p in r["proof"].split(";") if p.strip()]
            absent = [
                f
                for f in files
                if not (ROOT / f).exists()
                or ((ROOT / f).is_file() and not (ROOT / f).stat().st_size)
            ]
            failed = [p for p in proofs if not run_proof(p, commands, seen)]
            if not files and not proofs:
                bad.append(f"{r['item']}: marked met with no evidence")
            elif absent or failed:
                bad.append(
                    f"{r['item']}: evidence missing {absent} or proof failing {failed}"
                )
            else:
                met += 1
        check(
            f"deliverable {number}: every met row has its evidence",
            not bad,
            "; ".join(bad[:5]),
        )
        check(
            f"deliverable {number} ({name}): 100 % of requirements met",
            mine and met == len(mine),
            f"{met} of {len(mine)} met ({(met / len(mine) * 100 if mine else 0):.0f} %)",
        )
    finish()


if __name__ == "__main__":
    main()
