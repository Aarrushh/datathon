"""Proof V-18: the new-person test record exists, with the name, the date and a yes or no on 6 points.

    python pipeline/checks/check_new_person_test.py

The record is pipeline/checks/new_person_test.md (task T-031 writes it). This script reads these
lines of it, wherever they stand in the file:
    Name: <first name and family name of the person who took the test>
    Date: <YYYY-MM-DD>
    one line per point, starting with the point number 1 to 6 (as "1.", "1)", "| 1 |" or
    "Point 1"), that holds the word yes or the word no

The six points are the ones of success criterion SC-11. The proof asks for a recorded yes or no
on each point, so a recorded "no" passes here; whether 6 of 6 are "yes" is the manual proof V-19,
and this script prints that count. An answer nobody gave is never recorded, so the check fails
until a person has taken the test. The script only reads.
"""

from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need

RECORD = ROOT / "pipeline" / "checks" / "new_person_test.md"
POINTS = {
    1: "what the four files are",
    2: "what the four notebooks are",
    3: "which assumptions were made and why each analysis technique was the right one",
    4: "how the files connect together",
    5: "how the research report fits with everything",
    6: "the framework: built on the given parameters, tested on Madrid, and how it could apply to other cities",
}
FIELD = r"^[\s|*_>-]*{name}[\s*_]*[:|][\s*_|]*(.*?)[\s*_|]*$"
POINT_LINE = re.compile(r"^[\s|*_>#-]*(?:point\s*)?([1-6])\s*[.):|]", re.I)
ANSWER = re.compile(r"\b(yes|no)\b", re.I)
PLACEHOLDER = re.compile(
    r"^(-+|\?+|tbd|tba|todo|none|n/?a|name|unknown|x+|<.*>)$", re.I
)
NOT_A_PERSON = re.compile(
    r"\b(claude|codex|gpt|chatgpt|copilot|gemini|agent|assistant|ai|bot|llm)\b", re.I
)


def field(lines: list[str], name: str) -> str | None:
    """The value written after 'Name:' or 'Date:', or None when the line is absent."""
    pattern = re.compile(FIELD.format(name=name), re.I)
    for line in lines:
        found = pattern.match(line)
        if found:
            return found.group(1).strip()
    return None


def answers(lines: list[str]) -> dict[int, list[str]]:
    """Point number to every yes or no written on a line that starts with that number."""
    found: dict[int, list[str]] = {}
    for line in lines:
        start = POINT_LINE.match(line)
        if start:
            rest = line[start.end() :]
            found.setdefault(int(start.group(1)), []).extend(
                word.lower() for word in ANSWER.findall(rest)
            )
    return found


def main() -> None:
    need(RECORD, "the new-person test record")
    lines = RECORD.read_text(encoding="utf-8-sig").splitlines()
    name = field(lines, "name")
    name_ok = bool(
        name
        and not PLACEHOLDER.fullmatch(name)
        and not NOT_A_PERSON.search(name)
        and len(name.split()) >= 2
    )
    check(
        "the record names the person who took the test",
        name_ok,
        name
        if name_ok
        else f"found {name!r}: a first name and a family name are needed",
    )
    date = field(lines, "date")
    try:
        day = datetime.date.fromisoformat(date or "")
        date_ok = day <= datetime.date.today()
    except ValueError:
        date_ok = False
    check(
        "the record gives the date of the test",
        date_ok,
        date
        if date_ok
        else f"found {date!r}: a past date written YYYY-MM-DD is needed",
    )
    given = answers(lines)
    recorded = 0
    for number, what in POINTS.items():
        words = given.get(number, [])
        ok = len(set(words)) == 1
        recorded += ok
        check(
            f"point {number} has a yes or a no ({what})",
            ok,
            words[0]
            if ok
            else (
                "no line for this point"
                if not words
                else f"both answers found: {words}"
            ),
        )
    yes = sum(
        given.get(n, [""])[0] == "yes"
        for n in POINTS
        if len(set(given.get(n, []))) == 1
    )
    print(
        f"recorded {recorded} of 6 points; {yes} of 6 are yes (6 of 6 is the manual proof V-19)"
    )
    finish()


if __name__ == "__main__":
    main()
