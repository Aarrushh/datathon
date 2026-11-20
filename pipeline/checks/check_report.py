"""Proof V-17: the report PDF is produced by a script, its body is 3 to 5 pages before the annexes,
and it has every section the brief lists.

    python pipeline/checks/check_report.py

Files looked for in pipeline/deliverables/report/ (name patterns):
    REPORT_PDF   Analytical_Report*.pdf    the report (task T-029); the first in name order
    BUILDERS     build_report*.py          the script that produces it

What it checks:
    1. produced by a script: a builder script in the folder names the PDF file (its exact name, or
       its name without the extension together with a .pdf output)
    2. the body is BODY_PAGES pages: the pages before the first page whose text starts a line
       with Annex, Annexes, Appendix or References (that page and the rest are annexes)
    3. every section the brief lists in 5.4 (SECTIONS below) is found in the PDF text, body or
       annexes, by its words

The PDF text is read with PyMuPDF (fitz). The script only reads.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need, need_match

REPORT = ROOT / "pipeline" / "deliverables" / "report"
REPORT_PDF = ("Analytical_Report*.pdf",)
BUILDERS = ("build_report*.py",)
PDF_OUTPUT = re.compile(r"\.pdf(?![a-z0-9_])", re.I)
BODY_PAGES = range(
    3, 6
)  # the brief: a 3 to 5 page report, references and appendices excluded
ANNEX_START = re.compile(
    r"^\s*(annex|annexes|appendix|appendices|references)\b", re.I | re.M
)
# The sections the brief lists in 5.4, each as words that must appear (all of them, any case).
SECTIONS = {
    "methodology": [r"method"],
    "assumptions register": [r"assumptions register"],
    "limitations": [r"limitation"],
    "sources": [r"\bsources\b"],
    "2025 fleet baseline evidence and reconciliation": [r"baseline", r"reconcil"],
    "depot allocation": [r"depot allocation"],
    "active versus stock bus counts": [r"\bactive\b", r"\bstock\b"],
    "connection-MW hypotheses": [r"connection", r"hypothes"],
    "S0 unadjusted and adjusted 2021-2025 pace, with the adjustment factors": [
        r"\bS0\b",
        r"unadjusted",
        r"adjusted",
    ],
    "S1 achievable by 2030 or the earliest credible year": [
        r"\bS1\b",
        r"earliest credible year",
    ],
    "comparison of both scenarios": [r"scenario"],
    "cost methods": [r"cost"],
    "benchmark filtering": [r"benchmark", r"filter"],
    "Lessons for Madrid": [r"lessons for madrid"],
}


def names_pdf(code: str, pdf: Path) -> bool:
    """True when the script names the PDF: its file name, or its stem and a .pdf output."""
    return pdf.name in code or (pdf.stem in code and bool(re.search(PDF_OUTPUT, code)))


def main() -> None:
    import pymupdf as fitz

    pdf = need_match(REPORT, REPORT_PDF, "the report PDF (task T-029)")
    builders = sorted(REPORT.glob(BUILDERS[0]))
    naming = [b for b in builders if names_pdf(b.read_text(encoding="utf-8"), pdf)]
    check(
        "the report PDF is produced by a script that names it",
        bool(naming),
        ", ".join(b.name for b in naming)
        or f"no {BUILDERS[0]} in the folder names {pdf.name}",
    )

    with fitz.open(pdf) as doc:
        pages = [page.get_text() for page in doc]
    first_annex = next(
        (n for n, text in enumerate(pages) if ANNEX_START.search(text)), len(pages)
    )
    check(
        f"the body is {BODY_PAGES.start} to {BODY_PAGES.stop - 1} pages before the annexes",
        first_annex in BODY_PAGES,
        f"{first_annex} body page(s) of {len(pages)}",
    )
    text = "\n".join(pages)
    for section, words in SECTIONS.items():
        absent = [w for w in words if not re.search(w, text, re.I)]
        check(
            f"the report has the section: {section}",
            not absent,
            f"words not found: {absent}" if absent else "found",
        )
    finish()


if __name__ == "__main__":
    main()
