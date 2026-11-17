#!/usr/bin/env python3
"""Groundwork ratchet: existing lint violations may only shrink, never grow.

Usage:
    <lint command> | python ratchet.py check  --baseline groundwork/baseline.json
    <lint command> | python ratchet.py update --baseline groundwork/baseline.json [--init]
    python ratchet.py status --baseline groundwork/baseline.json

Reads lint output on stdin, one violation per line, in either format:
    path:line:col: CODE message            (ruff --output-format concise)
    path:line:col: message [Error/rule]    (eslint --format unix)

Violations are counted per file and rule, so moving a line does not count as new.
    check   exit 1 if any file+rule has more violations than the baseline allows.
    update  rewrite the baseline with today's counts. Refuses if any count grew,
            unless --init is given and the baseline does not exist yet.
    status  print the total the baseline still allows.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

CONCISE_RE = re.compile(r"^(?P<path>.+?):\d+:\d+: (?P<code>[A-Za-z]+\d+)\b")
UNIX_RE = re.compile(r"^(?P<path>.+?):\d+:\d+: .*\[(?:Error|Warning)/(?P<code>[^\]]+)\]\s*$")


def parse(text: str) -> Counter:
    """Count violations as 'path::code'."""
    counts: Counter = Counter()
    for line in text.splitlines():
        m = UNIX_RE.match(line) or CONCISE_RE.match(line)
        if m:
            path = m.group("path").replace("\\", "/").lstrip("./")
            counts[f"{path}::{m.group('code')}"] += 1
    return counts


def load(path: Path) -> dict[str, int]:
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: int(v) for k, v in data.get("counts", {}).items()}


def growth(current: Counter, baseline: dict[str, int]) -> list[str]:
    """Lines describing every file+rule with more violations than allowed."""
    problems = []
    for key in sorted(current):
        allowed = baseline.get(key, 0)
        if current[key] > allowed:
            path, code = key.split("::", 1)
            problems.append(f"{path}: {code} has {current[key]} violation(s), baseline allows {allowed}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="Shrink-only lint baseline.")
    parser.add_argument("command", choices=["check", "update", "status"])
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--init", action="store_true", help="allow 'update' to create the first baseline")
    args = parser.parse_args()
    path = Path(args.baseline)
    baseline = load(path)

    if args.command == "status":
        print(f"Baseline allows {sum(baseline.values())} violation(s) across {len(baseline)} file+rule pair(s).")
        return 0

    current = parse(sys.stdin.read())
    problems = growth(current, baseline)

    if args.command == "check":
        if problems:
            print(f"Ratchet: FAIL ({len(problems)} new or grown)")
            for p in problems:
                print(f"  {p}")
            return 1
        shrunk = sum(baseline.values()) - sum(current.values())
        print(f"Ratchet: PASS ({sum(current.values())} existing violation(s) within the baseline)")
        if shrunk > 0:
            print(f"  {shrunk} fewer than the baseline allows - run 'update' to lock that in.")
        return 0

    if problems and not (args.init and not path.exists()):
        print("Ratchet: refusing to update - the baseline may only shrink.")
        for p in problems:
            print(f"  {p}")
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"version": 1, "counts": dict(sorted(current.items()))}
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Ratchet: baseline now allows {sum(current.values())} violation(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
