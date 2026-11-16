"""research-fleet: extract text from a PDF with pypdf and print lines matching a regex (with page numbers).

Usage: python -I rf_pdf_grep.py PDF_PATH REGEX [context_lines] [out_txt]
If out_txt is given, the full extracted text is also saved there (page markers included).
Read-only: the PDF is parsed for text, nothing in it is executed.
"""
import io
import re
import sys

from pypdf import PdfReader

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

pdf, pattern = sys.argv[1], sys.argv[2]
ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 0
out = sys.argv[4] if len(sys.argv) > 4 else None
pat = re.compile(pattern, re.I)

reader = PdfReader(pdf)
print("pages:", len(reader.pages))
full = []
for n, page in enumerate(reader.pages, start=1):
    try:
        text = page.extract_text() or ""
    except Exception as exc:
        text = ""
        print("page", n, "extract error", exc)
    full.append("\n=== page %d ===\n%s" % (n, text))
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if pat.search(line):
            lo, hi = max(0, i - ctx), min(len(lines), i + ctx + 1)
            print("[p%d] %s" % (n, " / ".join(s.strip() for s in lines[lo:hi])[:700]))
if out:
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("".join(full))
