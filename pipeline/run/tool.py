"""Run a tool that is installed in the project environment (pipeline/.venv), on any computer.

    python pipeline/run/tool.py pytest pipeline/tests -q
    python pipeline/run/tool.py ruff format --check pipeline
    python pipeline/run/tool.py lint-imports
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def find(name: str) -> str:
    for folder in (ROOT / "pipeline/.venv/Scripts", ROOT / "pipeline/.venv/bin"):
        for candidate in (folder / f"{name}.exe", folder / name):
            if candidate.is_file():
                return str(candidate)
    return name


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python pipeline/run/tool.py <tool> [arguments]")
        return 2
    return subprocess.call([find(sys.argv[1]), *sys.argv[2:]], cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
