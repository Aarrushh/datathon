"""research-fleet: download one public URL, keep the raw bytes, and write a text-only copy.

Usage:
    python -I rf_fetch.py URL OUT_DIR NAME

Writes OUT_DIR/NAME.<ext> (raw bytes, untouched) and OUT_DIR/NAME.txt (visible text for HTML,
extracted text for PDF). Appends one row to pipeline/evidence/data_raw/rf_fetch_log.csv.
Nothing downloaded is ever executed. No login, no API key.
"""

import csv
import datetime as dt
import io
import os
import subprocess
import sys
import tempfile
from html.parser import HTMLParser

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
)
SKIP = {"script", "style", "noscript", "svg", "head"}
BLOCK = {
    "p",
    "div",
    "br",
    "li",
    "tr",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "td",
    "th",
    "article",
    "section",
}
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "..", "data_raw", "rf_fetch_log.csv")


class TextOnly(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.depth += 1
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP and self.depth > 0:
            self.depth -= 1
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.depth == 0:
            self.parts.append(data)


def html_to_text(html):
    p = TextOnly()
    p.feed(html)
    lines = [" ".join(l.split()) for l in "".join(p.parts).splitlines()]
    return "\n".join(l for l in lines if l)


def pdf_to_text(path):
    from pypdf import PdfReader

    out = []
    for n, page in enumerate(PdfReader(path).pages, start=1):
        try:
            out.append("\n=== page %d ===\n%s" % (n, page.extract_text() or ""))
        except Exception as exc:
            out.append("\n=== page %d === (extract error %s)\n" % (n, exc))
    return "".join(out)


def main():
    url, out_dir, name = sys.argv[1], sys.argv[2], sys.argv[3]
    # Optional 4th argument "plain": identify as a plain research client and send no browser headers.
    # Used for every download from 20:30 on 14 Nov 2026. If a site refuses a plain client, the page is
    # read in the Browser pane instead and its text saved by hand (logged as content_type "browser-pane text").
    plain = len(sys.argv) > 4 and sys.argv[4] == "plain"
    os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(tempfile.gettempdir(), "rf_fetch_%d.tmp" % os.getpid())
    if plain:
        cmd = [
            "curl",
            "-sS",
            "-L",
            "--compressed",
            "--max-time",
            "120",
            "-o",
            tmp,
            "-H",
            "User-Agent: research-fetch/1.0 (student datathon; public documents only)",
            "-H",
            "Accept-Language: es-ES,es;q=0.9,en;q=0.8",
            "-w",
            "%{http_code}|%{content_type}|%{url_effective}",
            url,
        ]
    else:
        cmd = [
            "curl",
            "-sS",
            "-L",
            "--compressed",
            "--max-time",
            "120",
            "-o",
            tmp,
            "-H",
            "User-Agent: " + UA,
            "-H",
            "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "-H",
            "Accept-Language: es-ES,es;q=0.9,en;q=0.8",
            "-H",
            "Upgrade-Insecure-Requests: 1",
            "-H",
            "Sec-Fetch-Dest: document",
            "-H",
            "Sec-Fetch-Mode: navigate",
            "-H",
            "Sec-Fetch-Site: none",
            "-w",
            "%{http_code}|%{content_type}|%{url_effective}",
            url,
        ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        status, ctype, final = (res.stdout.strip().split("|") + ["", "", ""])[:3]
        body = open(tmp, "rb").read() if os.path.exists(tmp) else b""
    except Exception as exc:
        status, ctype, final, body = "-1", "error: %s" % type(exc).__name__, url, b""
    finally:
        pass
    saved = ""
    if status == "200" and body:
        low = ctype.lower()
        head = body[:5]
        if "pdf" in low or head.startswith(b"%PDF"):
            ext = ".pdf"
        elif "json" in low:
            ext = ".json"
        elif "sheet" in low or "excel" in low or head.startswith(b"PK"):
            ext = ".xlsx"
        elif "csv" in low:
            ext = ".csv"
        else:
            ext = ".html"
        saved = os.path.join(out_dir, name + ext)
        with open(saved, "wb") as fh:
            fh.write(body)
        txt = None
        if ext == ".html":
            enc = "utf-8"
            if "charset=" in low:
                enc = low.split("charset=")[-1].split(";")[0].strip() or "utf-8"
            try:
                html = body.decode(enc, errors="replace")
            except LookupError:
                html = body.decode("utf-8", errors="replace")
            txt = html_to_text(html)
        elif ext == ".pdf":
            try:
                txt = pdf_to_text(saved)
            except Exception as exc:
                txt = "pdf text extraction failed: %s" % exc
        if txt is not None:
            with open(
                os.path.join(out_dir, name + ".txt"), "w", encoding="utf-8"
            ) as fh:
                fh.write(txt)
    if os.path.exists(tmp):
        os.remove(tmp)
    new = not os.path.exists(LOG)
    with open(LOG, "a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(
                [
                    "accessed_utc",
                    "url",
                    "final_url",
                    "http_status",
                    "content_type",
                    "bytes",
                    "saved_as",
                ]
            )
        w.writerow(
            [
                dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                url,
                final,
                status,
                ctype,
                len(body),
                saved.replace("\\", "/"),
            ]
        )
    print(status, ctype, len(body), saved)


if __name__ == "__main__":
    main()
