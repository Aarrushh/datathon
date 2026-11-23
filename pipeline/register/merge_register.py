"""merge_register: build the assumptions register from each topic's assumptions file (rule R-04).

    python pipeline/register/merge_register.py            rebuild pipeline/register/assumptions_register.csv
    python pipeline/register/merge_register.py --dry-run  print what would change, write nothing

This is the only script that writes the register. Each topic writes its own file in
pipeline/register/assumptions/<owner>.csv (columns variable, value_or_range, class, evidence_url,
why_it_matters, sensitivity_check, model, status). The register keeps one row per owner and variable:

    id               kept from the register; a variable that is new gets the next free AS-nnn
    gate             kept from the register; empty for a new variable (it was not part of a stage gate)
    owner, source_file, and the descriptive columns
                     taken from the topic file, which is the newer record
    builder_status   the topic file's status text
    status, gate_note
                     the newer of two records:
                     - when the topic file's status text is the one the register already holds as
                       builder_status, the topic has not changed since the register entry was reviewed,
                       so the register's status and gate_note are the newer record and are kept (this
                       keeps, for example, a team decision taken after the topic file said "open");
                     - otherwise, when the topic file's status says open, fails, tested or verified:
                       status is its status word (for example "tested: bounded; NB1 section 23c" gives
                       "tested-bounded") and gate_note is the whole status text, which names the test,
                       followed by the register's earlier note;
                     - otherwise, when the topic file's status records a decision ("decided: D-043 ..."
                       or "team-decided: ..."): status is "decided" or "team-decided" and gate_note is
                       the whole status text, which names the decision, followed by the earlier note;
                     - otherwise the status and gate_note already in the register;
                     - a variable that is new and says none of these counts as "decided" (or
                       "team-decided") when the topic file says so, and as "open" otherwise.

An entry that the register holds as failing and the merge would no longer count as failing is
printed on its own line ("LEAVES A REVIEWED FAILURE"), so the change cannot pass unreported.

A register row whose owner and variable are in no topic file is kept as it is. A repeated or empty
variable in one topic file stops the merge. Running the merge twice on the same files changes nothing.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.common.paths import project_root

FOLDER = project_root() / "pipeline" / "register"
REGISTER = FOLDER / "assumptions_register.csv"
ASSUMPTIONS = FOLDER / "assumptions"
COLUMNS = [
    "id",
    "gate",
    "owner",
    "source_file",
    "variable",
    "value_or_range",
    "class",
    "evidence_url",
    "why_it_matters",
    "sensitivity_check",
    "model",
    "builder_status",
    "status",
    "gate_note",
]
DESCRIPTIVE = [
    "value_or_range",
    "class",
    "evidence_url",
    "why_it_matters",
    "sensitivity_check",
    "model",
]
ID_FORMAT = re.compile(r"^AS-(\d+)$")
STATUS_WORD = re.compile(
    r"\btested[-:\s]+(holds|bounded|fails)\b|\b(tested|verified)\b"
)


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


def short_status(status: str) -> str:
    """The status word of a topic's status text: the first 'tested...' or 'verified' in it.

    'tested: bounded; NB1 section 23c' gives 'tested-bounded', 'tested-holds: NB2a section 6' gives
    'tested-holds', 'verified by count' gives 'verified'. The first status word counts, so a result
    text that later quotes a test name with the word 'fails' in it ('the uplift at which a cost check
    first fails: +inf%') does not turn a holding test into a failing one.
    """
    kind = kind_of(status)
    if kind == "open":
        return "open"
    found = STATUS_WORD.search(status.lower())
    if found is None:
        return "tested-fails" if kind == "failing" else "open"
    if found.group(1):
        return f"tested-{found.group(1)}"
    return found.group(2)


def with_earlier_note(topic_status: str, old: dict) -> str:
    """The topic's status text, followed by the register's earlier note so no review is lost.

    A note that already starts with the topic's text is kept as it is, so a second merge with the
    same topic files changes nothing.
    """
    earlier = (old.get("gate_note") or "").strip()
    if earlier.startswith(topic_status):
        return earlier
    if not earlier or earlier == topic_status:
        return topic_status
    return f"{topic_status} | earlier review ({old.get('status') or 'open'}): {earlier}"


def read_rows(path: Path) -> tuple[list[str], list[dict]]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def merge() -> tuple[list[dict], list[str]]:
    """The merged register rows and a list of what changed against the register on disk."""
    _, register = read_rows(REGISTER)
    by_key = {(r["owner"].strip(), r["variable"].strip()): r for r in register}
    numbers = [int(m.group(1)) for r in register if (m := ID_FORMAT.match(r["id"]))]
    next_number = max(numbers, default=0) + 1
    width = max((len(r["id"]) - 3 for r in register), default=3)
    merged = {id(r): dict(r) for r in register}
    added, changes, seen = [], [], set()

    for path in sorted(ASSUMPTIONS.glob("*.csv")):
        owner = path.stem
        header, rows = read_rows(path)
        missing = {"variable", "status", *DESCRIPTIVE} - set(header)
        if missing:
            raise SystemExit(f"{path.name} lacks the columns {sorted(missing)}")
        for row in rows:
            variable = (row["variable"] or "").strip()
            key = (owner, variable)
            if not variable or key in seen:
                raise SystemExit(
                    f"{path.name}: variable {variable!r} is empty or repeated"
                )
            seen.add(key)
            topic_status = (row["status"] or "").strip()
            kind = kind_of(topic_status)
            old = by_key.get(key)
            if old is None:
                entry = {c: "" for c in COLUMNS}
                entry["id"] = f"AS-{next_number:0{width}d}"
                next_number += 1
                if kind == "decided":
                    entry["status"] = topic_status.split(":")[0].split()[0].lower()
                elif kind == "other":
                    entry["status"] = "open"
                else:
                    entry["status"] = short_status(topic_status)
                entry["gate_note"] = topic_status if kind != "other" else ""
                added.append(entry)
            else:
                entry = merged[id(old)]
                unchanged = topic_status == (old.get("builder_status") or "").strip()
                if kind in ("open", "failing", "tested") and not unchanged:
                    entry["status"] = short_status(topic_status)
                    entry["gate_note"] = with_earlier_note(topic_status, old)
                elif kind == "decided" and not unchanged:
                    entry["status"] = topic_status.split(":")[0].split()[0].lower()
                    entry["gate_note"] = with_earlier_note(topic_status, old)
            entry["owner"] = owner
            entry["source_file"] = path.name
            entry["variable"] = variable
            for column in DESCRIPTIVE:
                entry[column] = row[column] or ""
            entry["builder_status"] = topic_status

    rows = [merged[id(r)] for r in register] + added
    for old, new in zip(register, rows):
        diff = [c for c in COLUMNS if (old.get(c) or "") != (new.get(c) or "")]
        if diff:
            changes.append(
                f"{new['id']} changed {', '.join(diff)}"
                + (
                    f": status {old.get('status')!r} -> {new['status']!r}"
                    if "status" in diff
                    else ""
                )
            )
    changes += [
        f"{e['id']} added ({e['owner']}/{e['variable']}): {e['status']}" for e in added
    ]
    changes += [
        f"{new['id']} LEAVES A REVIEWED FAILURE ({new['owner']}/{new['variable']}): "
        f"{old.get('status')!r} -> {new['status']!r}; name the test or decision behind it in the report"
        for old, new in zip(register, rows)
        if kind_of(old.get("status") or "") == "failing"
        and kind_of(new.get("status") or "") != "failing"
    ]
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise SystemExit("the merge would repeat a register ID")
    return rows, changes


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the assumptions register.")
    parser.add_argument(
        "--dry-run", action="store_true", help="print the changes, write nothing"
    )
    args = parser.parse_args()
    rows, changes = merge()
    for line in changes:
        print(line)
    print(f"{len(rows)} entries, {len(changes)} changed or added")
    if args.dry_run:
        return
    with open(REGISTER, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows({c: r.get(c, "") for c in COLUMNS} for r in rows)
    print(f"written {REGISTER.relative_to(project_root())}")


if __name__ == "__main__":
    main()
