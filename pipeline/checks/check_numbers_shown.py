"""Proof V-16: every number shown in the story page, the report and the pitch equals the value in
the four files or the analysis tables.

    python pipeline/checks/check_numbers_shown.py

Files looked for (name patterns, the first in name order):
    PAGE     pipeline/output/                 *story*.html, Madrid_*.html     (task T-028)
    BI PAGE  pipeline/output/                 EMT_BI_*.html                   (task T-047)
    REPORT   pipeline/deliverables/report/    Analytical_Report*.pdf          (task T-029)
    PITCH    pipeline/deliverables/pitch/     pitch_outline*.md               (tasks T-030, T-041:
                                               the pitch is spoken over the page, D-060)
    DECK     pipeline/output/                 Pitch_*.pptx                    (task T-062, D-088: its slide
                                               text and its speaker notes)
Values: every number in pipeline/analysis/files/*.csv and in every table under
pipeline/analysis/handoff/ (.csv and .json).

What counts as a number shown: a number in the visible text (for HTML: the text outside <script>
and <style> tags and outside tags; for the PDF: its text; for the deck: the text of every slide and its
notes), with its thousands separators removed.
Left out, because they are names or dates and not results: a number joined to a letter, a hyphen
or an underscore (H1, V-04, File_2, NB2, S1), a year from YEAR_LOW to YEAR_HIGH written without
decimals, a date or a clock time, and a whole number up to SMALL (counts written in a sentence).

What matches: the shown number equals a value at the precision it is shown with (half a unit of
its last digit), after the scale it is written with: % (the value or the value x 100), k
(thousand), M or million (million), bn or billion (billion).
Every number shown must match; the check lists the ones that do not, for each document.
The script only reads.
"""

from __future__ import annotations

import csv
import html
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need, need_match

ANALYSIS = ROOT / "pipeline" / "analysis"
DOCUMENTS = {
    "story page": (ROOT / "pipeline" / "output", ("*story*.html", "Madrid_*.html")),
    "BI page": (ROOT / "pipeline" / "output", ("EMT_BI_*.html",)),
    "report": (
        ROOT / "pipeline" / "deliverables" / "report",
        ("Analytical_Report*.pdf",),
    ),
    "pitch": (ROOT / "pipeline" / "deliverables" / "pitch", ("pitch_outline*.md",)),
    "pitch deck": (ROOT / "pipeline" / "output", ("Pitch_*.pptx",)),
}
YEAR_LOW, YEAR_HIGH = 1990, 2100
SMALL = 10
SCALES = {
    "k": 1e3,
    "thousand": 1e3,
    "m": 1e6,
    "million": 1e6,
    "mn": 1e6,
    "bn": 1e9,
    "billion": 1e9,
}
NUMBER = re.compile(
    r"(?<![\w\-./:])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?![\w\-/:])"
    r"(\s?%|\s?(?:k|m|mn|bn|million|billion|thousand)\b)?",
    re.I,
)
SHOWN_LIST = 8


def numbers_in(value: object, out: list[float]) -> None:
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        out.append(float(value))
    elif isinstance(value, dict):
        for one in value.values():
            numbers_in(one, out)
    elif isinstance(value, list):
        for one in value:
            numbers_in(one, out)
    elif isinstance(value, str):
        try:
            out.append(float(value))
        except ValueError:
            pass


def value_pool() -> np.ndarray:
    values: list[float] = []
    tables = sorted((ANALYSIS / "files").glob("*.csv")) + sorted(
        (ANALYSIS / "handoff").rglob("*.csv")
    )
    for path in tables:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            for row in csv.reader(handle):
                numbers_in(row, values)
    for path in sorted((ANALYSIS / "handoff").rglob("*.json")):
        try:
            numbers_in(json.loads(path.read_text(encoding="utf-8")), values)
        except (json.JSONDecodeError, UnicodeDecodeError):
            check(f"{path.name} can be read", False, "not JSON")
    pool = np.unique(np.abs(np.array(values, dtype=float)))
    check(
        "the files and analysis tables hold values",
        pool.size > 0,
        f"{pool.size:,} distinct values",
    )
    return pool


def visible_text(path: Path) -> str:
    if path.suffix == ".pdf":
        import pymupdf

        with pymupdf.open(path) as doc:
            return "\n".join(page.get_text() for page in doc)
    if path.suffix == ".pptx":
        from pptx import Presentation

        parts = []
        for slide in Presentation(path).slides:
            parts += [
                shape.text_frame.text for shape in slide.shapes if shape.has_text_frame
            ]
            if slide.has_notes_slide:
                parts.append(slide.notes_slide.notes_text_frame.text)
        return "\n".join(parts)
    text = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return html.unescape(text)


def shown_numbers(text: str) -> list[tuple[str, float, float, str]]:
    """(as written, value, half a unit of its last digit, scale) for each number shown."""
    out = []
    for m in NUMBER.finditer(text):
        whole, frac, unit = (
            m.group(1),
            m.group(2) or "",
            (m.group(3) or "").strip().lower(),
        )
        value = float(whole.replace(",", "") + frac)
        if not frac and not unit and (YEAR_LOW <= value <= YEAR_HIGH or value <= SMALL):
            continue
        half = 0.5 * 10 ** -(len(frac) - 1 if frac else 0)
        out.append((m.group(0).strip(), value, half, unit))
    return out


def matches(pool: np.ndarray, value: float, half: float, unit: str) -> bool:
    targets = []
    if unit == "%":
        targets = [(value, half), (value / 100, half / 100)]
    elif unit in SCALES:
        targets = [(value * SCALES[unit], half * SCALES[unit]), (value, half)]
    else:
        targets = [(value, half)]
    for target, slack in targets:
        low = np.searchsorted(pool, target - slack - 1e-9, side="left")
        if low < pool.size and pool[low] <= target + slack + 1e-9:
            return True
    return False


def main() -> None:
    pool = value_pool()
    for name, (folder, patterns) in DOCUMENTS.items():
        found = [p for one in patterns for p in sorted(folder.glob(one))]
        if not check(
            f"input present: the {name}",
            found,
            found[0].name
            if found
            else f"no {' or '.join(patterns)} in {folder.relative_to(ROOT).as_posix()}",
        ):
            continue
        need(found[0], f"the {name}")
        shown = shown_numbers(visible_text(found[0]))
        unmatched = [w for w, v, h, u in shown if not matches(pool, v, h, u)]
        check(
            f"the {name}: every number shown equals a value in the files or tables",
            shown and not unmatched,
            f"{len(shown) - len(unmatched)} of {len(shown)} match"
            + (
                f"; not found: {', '.join(unmatched[:SHOWN_LIST])}" if unmatched else ""
            ),
        )
    finish()


if __name__ == "__main__":
    main()
