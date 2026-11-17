"""Extract text from downloaded PDFs (read only, nothing is executed).

Usage:
    python -I depots_pdf2txt.py FILE.pdf [FILE2.pdf ...]

Writes FILE.txt next to each PDF, with a form feed and a '=== page N ===' marker between pages.
"""

import sys

from pypdf import PdfReader


def main():
    for path in sys.argv[1:]:
        try:
            reader = PdfReader(path)
        except Exception as e:
            print(path, "FAILED", type(e).__name__, e)
            continue
        out = path[:-4] + ".txt"
        n_chars = 0
        with open(out, "w", encoding="utf-8") as f:
            for i, page in enumerate(reader.pages, start=1):
                try:
                    text = page.extract_text() or ""
                except Exception as e:
                    text = "[page %d not extracted: %s]" % (i, type(e).__name__)
                n_chars += len(text)
                f.write("\f=== page %d ===\n" % i)
                f.write(text)
                f.write("\n")
        print(path, "pages", len(reader.pages), "chars", n_chars, "->", out)


if __name__ == "__main__":
    main()
