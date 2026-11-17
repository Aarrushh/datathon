"""The one command for this project (groundwork/verification.md).

A thin wrapper around groundwork/tools/verify.py, which holds the logic.
    python pipeline/run/verify.py           run every stage
    python pipeline/run/verify.py --quick   run the fast stages only (decision D-010)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "groundwork" / "tools" / "verify.py"
QUICK_STAGES = ["format", "lint", "imports", "tests"]


def main() -> int:
    args = sys.argv[1:]
    if "--quick" in args:
        return max(subprocess.call([sys.executable, str(TOOL), "--stage", stage]) for stage in QUICK_STAGES)
    return subprocess.call([sys.executable, str(TOOL), *args])


if __name__ == "__main__":
    sys.exit(main())
