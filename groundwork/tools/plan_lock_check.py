#!/usr/bin/env python3
"""Groundwork plan lock: only the planning branch may change the plan.

The plan is everything in groundwork/ except questions/ and evidence/.
groundwork/env.json names the planning branch: {"planning_branch": "main"}.

Usage:
    python plan_lock_check.py            check this branch (exit 1 if it changed the plan)
    python plan_lock_check.py --hook     Claude Code PreToolUse hook: reads the tool call as
                                         JSON on stdin, exit 2 blocks an edit to the plan

On the planning branch everything is allowed. On any other branch, a change to the
plan fails the check, whether it is committed or not.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

OPEN_FOLDERS = ("groundwork/questions/", "groundwork/evidence/")


def git(root: Path, *args: str) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return None
    # rstrip only: 'git status --porcelain' lines start with meaningful spaces.
    return r.stdout.rstrip() if r.returncode == 0 else None


def find_root(start: Path) -> Path:
    top = git(start, "rev-parse", "--show-toplevel")
    return Path(top) if top else start


def planning_branch(root: Path) -> str | None:
    path = root / "groundwork" / "env.json"
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8")).get("planning_branch")
    except (json.JSONDecodeError, AttributeError):
        return None
    return value if isinstance(value, str) and value.strip() else None


def current_branch(root: Path) -> str | None:
    return git(root, "rev-parse", "--abbrev-ref", "HEAD")


def is_plan(rel: str) -> bool:
    rel = rel.replace("\\", "/")
    return rel.startswith("groundwork/") and not rel.startswith(OPEN_FOLDERS)


def changed_files(root: Path, base: str) -> set[str]:
    files: set[str] = set()
    merge_base = git(root, "merge-base", base, "HEAD")
    if merge_base:
        files |= set((git(root, "diff", "--name-only", merge_base, "HEAD") or "").splitlines())
    for line in (git(root, "status", "--porcelain", "--untracked-files=all") or "").splitlines():
        path = line[3:].split(" -> ")[-1].strip().strip('"')
        if path:
            files.add(path)
    return files


def check(root: Path) -> list[str]:
    """Problems found on this branch. An empty list means the plan is untouched."""
    planning = planning_branch(root)
    if planning is None:
        return ["groundwork/env.json is missing or has no planning_branch"]
    branch = current_branch(root)
    if branch == planning:
        return []
    touched = sorted(f for f in changed_files(root, planning) if is_plan(f))
    return [
        f"{f} was changed on branch '{branch}' - the plan may only change on '{planning}'. "
        "If the plan is unclear or wrong, write a question in groundwork/questions/ and stop."
        for f in touched
    ]


def hook(root: Path) -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    tool_input = data.get("tool_input") or {}
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not target:
        return 0
    planning = planning_branch(root)
    if planning is None or current_branch(root) == planning:
        return 0
    try:
        rel = Path(target).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return 0
    if is_plan(rel):
        print(
            f"Blocked: {rel} is part of the plan, and the plan may only change on branch '{planning}'. "
            "Do not work around this. If the plan is unclear or wrong, write "
            "groundwork/questions/Q-xxx.md (what is unclear, the options you see, what you are blocked on) and stop.",
            file=sys.stderr,
        )
        return 2
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail if this branch changed the Groundwork plan.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--hook", action="store_true")
    args = parser.parse_args()
    root = find_root(Path(args.root).resolve())
    if args.hook:
        return hook(root)
    problems = check(root)
    if problems:
        print(f"Plan lock: FAIL ({len(problems)} problem(s))")
        for p in problems:
            print(f"  {p}")
        return 1
    print("Plan lock: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
