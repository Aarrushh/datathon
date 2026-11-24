"""Produce the report PDF from the report written in Word (task T-029, decision D-061).

    python pipeline/deliverables/report/build_report_pdf.py

Reads   pipeline/deliverables/report/Report_The_Datathoners.docx
Writes  pipeline/deliverables/report/Analytical_Report_The_Datathoners.pdf

The report is written by hand in Word; this script only exports it, so the PDF that is checked and
submitted is always the one made from the document beside it. It uses Microsoft Word when it is
installed, and LibreOffice otherwise. It changes no text and no number.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "Report_The_Datathoners.docx"
PDF = HERE / "Analytical_Report_The_Datathoners.pdf"
WORD_PDF_FORMAT = 17  # Word's own number for "save as PDF"


def with_word() -> bool:
    """Export with Microsoft Word, driven from PowerShell. False when Word is not there."""
    shell = shutil.which("powershell") or shutil.which("pwsh")
    if not shell:
        return False
    script = (
        "$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
        f"$d = $w.Documents.Open('{SOURCE}', $false, $true); "
        f"$d.SaveAs2('{PDF}', {WORD_PDF_FORMAT}); $d.Close($false); $w.Quit()"
    )
    done = subprocess.run(
        [shell, "-NoProfile", "-Command", script], capture_output=True, text=True
    )
    return done.returncode == 0 and PDF.is_file()


def with_libreoffice() -> bool:
    """Export with LibreOffice. False when it is not there."""
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        return False
    done = subprocess.run(
        [
            office,
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(HERE),
            str(SOURCE),
        ],
        capture_output=True,
        text=True,
    )
    made = HERE / (SOURCE.stem + ".pdf")
    if done.returncode == 0 and made.is_file():
        made.replace(PDF)
    return PDF.is_file()


def main() -> None:
    if not SOURCE.is_file():
        sys.exit(f"The report is not there: {SOURCE}")
    before = PDF.stat().st_mtime if PDF.is_file() else 0
    if not (with_word() or with_libreoffice()) or PDF.stat().st_mtime <= before:
        sys.exit(
            "The PDF was not written: neither Microsoft Word nor LibreOffice could export the report."
        )
    print(f"wrote {PDF.name} ({PDF.stat().st_size / 1e6:.2f} MB) from {SOURCE.name}")


if __name__ == "__main__":
    main()
