"""check: the one way a check script records a result (layer L-06, rules R-10 and R-11).

    from pipeline.checks.check import check, finish, need

    table = need(path)                     stops the script now when the file is missing or empty
    check("name", value == 5, f"{value}")   records one pass or fail with its detail
    finish()                                prints the total and stops with an error on any failure

A script that records a failure always ends with an error: finish() does it, and when a script
never reaches finish() the same is done as the script ends. A script that records nothing also
ends with an error, so a pass never comes from a check that did not look at anything.

This module only prints. It never writes a file.
"""

from __future__ import annotations

import atexit
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECKS = ROOT / "pipeline" / "checks"
REEXEC_MARK = "PIPELINE_CHECK_PYTHON"

_results: list[tuple[bool, str, str]] = []
_state = {"finished": False}


def project_python() -> Path | None:
    """The Python of the project environment (pipeline/.venv), when there is one."""
    for candidate in (
        ROOT / "pipeline/.venv/Scripts/python.exe",
        ROOT / "pipeline/.venv/bin/python",
    ):
        if candidate.is_file():
            return candidate
    return None


def use_project_python() -> None:
    """Start the running check script again with the project environment, when it is not in use.

    The proofs are run as `python pipeline/checks/<script>.py`, and `python` may be a Python
    without the project's packages. On a computer without pipeline/.venv (Google Colab) nothing
    happens.
    """
    main = sys.modules.get("__main__")
    script = getattr(main, "__file__", None)
    wanted = project_python()
    if not script or wanted is None or os.environ.get(REEXEC_MARK):
        return
    try:
        Path(script).resolve().relative_to(CHECKS.resolve())
    except ValueError:
        return
    if Path(sys.prefix).resolve() == wanted.parent.parent.resolve():
        return
    code = subprocess.call(
        [str(wanted), str(Path(script).resolve()), *sys.argv[1:]],
        env={**os.environ, REEXEC_MARK: "1"},
    )
    _state["finished"] = True
    sys.stdout.flush()
    os._exit(code)


def say(text: str) -> None:
    """Print one line, also on a console that cannot show every character."""
    try:
        print(text, flush=True)
    except UnicodeEncodeError:
        encoding = sys.stdout.encoding or "ascii"
        print(text.encode(encoding, "replace").decode(encoding), flush=True)


def check(name: str, ok: object, detail: object = "") -> bool:
    """Record one pass or fail with its detail. Returns True when it passed."""
    passed = bool(ok)
    _results.append((passed, str(name), str(detail)))
    say(f"{'PASS' if passed else 'FAIL'}  {name}" + (f"  | {detail}" if detail else ""))
    return passed


def results() -> list[tuple[bool, str, str]]:
    """Every (passed, name, detail) recorded so far."""
    return list(_results)


def reset() -> None:
    """Forget every recorded result (used by the tests, which run several checks in one process)."""
    _results.clear()
    _state["finished"] = False


def finish() -> None:
    """Print the total and stop the script: with an error when a check failed or none was recorded."""
    _state["finished"] = True
    failed = [name for passed, name, _ in _results if not passed]
    say(f"{len(_results) - len(failed)} passed, {len(failed)} failed")
    if not _results:
        say("FAIL  nothing was checked")
        raise SystemExit(1)
    if failed:
        say(
            "What went wrong: " + "; ".join(failed[:8]) + (" ..." if failed[8:] else "")
        )
        raise SystemExit(1)
    raise SystemExit(0)


def need(path: object, what: str = "") -> Path:
    """Stop the script now, with a plain message, when the input is missing or empty."""
    target = Path(str(path))
    try:
        shown = target.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        shown = str(target)
    label = f"{what} ({shown})" if what else shown
    if target.is_dir():
        found = any(target.iterdir())
        problem = "" if found else "the folder is empty"
    elif target.is_file():
        problem = "" if target.stat().st_size > 0 else "the file is empty"
    else:
        problem = "it does not exist"
    if not check(f"input present: {label}", not problem, problem or "found"):
        say(f"Stopped: {label} is needed and {problem}.")
        finish()
    return target


def need_match(folder: object, pattern: str | tuple[str, ...], what: str) -> Path:
    """The first file in `folder` whose name matches a pattern; stops the script when there is none.

    Used for a table another topic saves: the check states the name patterns it looks for.
    The patterns are tried in the order given; within one pattern the first file in name order
    is used. Every file that matched is listed in the printed line.
    """
    base = Path(str(folder))
    patterns = (pattern,) if isinstance(pattern, str) else tuple(pattern)
    found: list[Path] = []
    for one in patterns:
        if base.is_dir():
            found += [
                p for p in sorted(base.glob(one)) if p.is_file() and p not in found
            ]
    pattern = " or ".join(patterns)
    try:
        shown = base.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        shown = str(base)
    ok = check(
        f"input present: {what}",
        bool(found),
        ", ".join(p.name for p in found)
        if found
        else f"no file named {pattern} in {shown}",
    )
    if not ok:
        say(f"Stopped: {what} is needed. Looked for {pattern} in {shown}.")
        finish()
    return need(found[0], what)


def _at_exit() -> None:
    """A script that failed a check but never called finish() still ends with an error."""
    if _state["finished"] or "pytest" in sys.modules:
        return
    if any(not passed for passed, _, _ in _results):
        say("FAIL  the script ended without finish(), and at least one check failed")
        sys.stdout.flush()
        os._exit(1)


atexit.register(_at_exit)
use_project_python()
