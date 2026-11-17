"""Extract text from a downloaded PDF and print pattern matches. Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_pdf_text.py PDF_PATH OUT_TXT [PATTERN] [CONTEXT]

The PDF is read as data only (pypdf text extraction, nothing is executed).
"""

import re
import sys

from pypdf import PdfReader


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    pdf, out = sys.argv[1], sys.argv[2]
    pat = sys.argv[3] if len(sys.argv) > 3 else None
    ctx = int(sys.argv[4]) if len(sys.argv) > 4 else 220
    rd = PdfReader(pdf)
    parts = []
    for i, page in enumerate(rd.pages):
        try:
            t = page.extract_text() or ""
        except Exception as e:  # keep going on a bad page
            t = "[page %d unreadable: %s]" % (i + 1, e)
        parts.append("\n[[page %d]]\n%s" % (i + 1, t))
    text = "".join(parts)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    flat = re.sub(r"\s+", " ", text)
    print("pages", len(rd.pages), "chars", len(flat))
    if pat:
        last = -(10**9)
        for m in re.finditer(pat, flat, flags=re.I):
            if m.start() - last < ctx:
                continue
            last = m.start()
            a, b = max(0, m.start() - ctx), min(len(flat), m.end() + ctx)
            print("...", flat[a:b], "...")
            print("-----")


if __name__ == "__main__":
    main()
