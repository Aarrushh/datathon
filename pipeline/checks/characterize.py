"""Record what the code produces today, and compare any later run with it (task T-001).

The reference copy covers three groups of results:
    files        the four Files, pipeline/analysis/files/File_1.csv to File_4.csv
    handoff      the handoff tables, every file directly in pipeline/analysis/handoff/
    day_replay   the day-replay tables, every file in pipeline/analysis/handoff/sim/

For every file it holds a checksum and the size. For every CSV table it also holds the key numbers:
the number of rows, the column names in order, and per column either the sum, smallest and largest
value (a column where every filled cell is a number) or the count of filled and of different values.

The checksum is SHA-256. For text files (.csv, .json, .geojson) it is taken after Windows line
endings are turned into plain ones, because git hands out the same file with different line endings
on different computers. Pictures are checksummed byte for byte.

    python pipeline/checks/characterize.py --record    save the reference copy (refuses to replace one)
    python pipeline/checks/characterize.py --compare   compare today's results with the reference copy

--compare exits with an error when anything differs, when a file is missing or new, or when the
reference copy is absent or empty. It never writes anything.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = Path(__file__).resolve().parent / "golden" / "reference.json"
GROUPS = {
    "files": (
        "pipeline/analysis/files",
        ["File_1.csv", "File_2.csv", "File_3.csv", "File_4.csv"],
    ),
    "handoff": ("pipeline/analysis/handoff", None),
    "day_replay": ("pipeline/analysis/handoff/sim", None),
}
TEXT_SUFFIXES = {".csv", ".json", ".geojson"}
NUMBER = re.compile(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?")


def group_paths(folder: str, names: list[str] | None) -> list[Path]:
    """The files of one group: the named ones, or every file directly in the folder."""
    base = ROOT / folder
    if names is not None:
        return [base / n for n in names]
    return sorted(p for p in base.iterdir() if p.is_file()) if base.is_dir() else []


def content(path: Path) -> bytes:
    data = path.read_bytes()
    if path.suffix.lower() in TEXT_SUFFIXES:
        data = data.replace(b"\r\n", b"\n")
    return data


def plain(value: Decimal) -> str:
    """One spelling per number, so 1.50 and 1.5 are recorded the same way."""
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def column_numbers(cells: list[str]) -> dict:
    filled = [c.strip() for c in cells if c.strip() != ""]
    if filled and all(NUMBER.fullmatch(c) for c in filled):
        values = [Decimal(c) for c in filled]
        return {
            "kind": "number",
            "filled": len(filled),
            "sum": plain(sum(values, Decimal(0))),
            "min": plain(min(values)),
            "max": plain(max(values)),
        }
    return {"kind": "text", "filled": len(filled), "different": len(set(filled))}


def table_numbers(data: bytes) -> dict:
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")))
    header, body = (rows[0], rows[1:]) if rows else ([], [])
    columns = {}
    for i, name in enumerate(header):
        columns[name] = column_numbers([r[i] if i < len(r) else "" for r in body])
    return {"rows": len(body), "column_names": header, "columns": columns}


def describe(path: Path) -> dict:
    data = content(path)
    entry = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    if path.suffix.lower() == ".csv":
        entry["key_numbers"] = table_numbers(data)
    return entry


def snapshot() -> tuple[dict, list[str]]:
    """Today's results, and the problems that stop them from being a full record."""
    result, problems = {}, []
    for group, (folder, names) in GROUPS.items():
        paths = group_paths(folder, names)
        if not paths:
            problems.append(f"{group}: no files found in {folder}")
        entries = {}
        for p in paths:
            if not p.is_file():
                problems.append(f"{group}: {p.name} is missing")
            elif p.stat().st_size == 0:
                problems.append(f"{group}: {p.name} is empty")
            else:
                entries[p.name] = describe(p)
        result[group] = entries
    return result, problems


def flatten(value, prefix: str = "") -> dict:
    if isinstance(value, dict):
        out = {}
        for key, inner in value.items():
            out.update(flatten(inner, f"{prefix}.{key}" if prefix else str(key)))
        return out
    return {prefix: value}


def differences(reference: dict, today: dict) -> list[str]:
    out = []
    for group in sorted(set(reference) | set(today)):
        was, now = reference.get(group, {}), today.get(group, {})
        for name in sorted(set(was) | set(now)):
            label = f"{group}/{name}"
            if name not in now:
                out.append(f"{label}: in the reference copy, not produced today")
            elif name not in was:
                out.append(f"{label}: produced today, not in the reference copy")
            elif was[name] != now[name]:
                a, b = flatten(was[name]), flatten(now[name])
                for key in sorted(set(a) | set(b)):
                    if a.get(key) != b.get(key):
                        out.append(
                            f"{label}: {key} was {a.get(key)!r}, is now {b.get(key)!r}"
                        )
    return out


def record() -> int:
    if REFERENCE.exists():
        print(
            f"FAIL  a reference copy already exists at {REFERENCE.relative_to(ROOT).as_posix()}; it is not replaced"
        )
        return 1
    today, problems = snapshot()
    if problems:
        for p in problems:
            print("FAIL  " + p)
        return 1
    REFERENCE.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"groups": today}, indent=1, ensure_ascii=False) + "\n"
    with open(REFERENCE, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print(
        f"recorded {sum(len(g) for g in today.values())} files in {REFERENCE.relative_to(ROOT).as_posix()}"
    )
    return 0


def compare() -> int:
    if not REFERENCE.is_file():
        print(f"FAIL  no reference copy at {REFERENCE.relative_to(ROOT).as_posix()}")
        return 1
    try:
        reference = json.loads(REFERENCE.read_text(encoding="utf-8")).get("groups")
    except (json.JSONDecodeError, AttributeError) as error:
        print(f"FAIL  the reference copy cannot be read: {error}")
        return 1
    if not isinstance(reference, dict) or not all(reference.get(g) for g in GROUPS):
        print("FAIL  the reference copy is empty or has a group without files")
        return 1
    today, problems = snapshot()
    found = problems + differences(reference, today)
    compared = sum(len(g) for g in reference.values())
    for line in found:
        print("FAIL  " + line)
    print(
        f"compared {compared} files with the reference copy | differences: {len(found)}"
    )
    return 1 if found else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Record today's results, or compare a later run with the record."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--record", action="store_true", help="save the reference copy")
    mode.add_argument(
        "--compare",
        action="store_true",
        help="compare today's results with the reference copy",
    )
    args = parser.parse_args()
    return record() if args.record else compare()


if __name__ == "__main__":
    sys.exit(main())
