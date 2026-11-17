"""Download one public URL for the depot research and keep it untouched.

Usage:
    python -I depots_fetch.py URL OUT_DIR NAME

Writes OUT_DIR/NAME.<ext> (raw bytes) and, for HTML, OUT_DIR/NAME.txt (visible text only).
Appends one row to pipeline/evidence/data_raw/depots_fetch_log.csv.
Nothing downloaded is ever executed.
"""

import csv
import datetime as dt
import os
import sys
from html.parser import HTMLParser

import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
}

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


def main():
    url, out_dir, name = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out_dir, exist_ok=True)
    try:
        r = requests.get(url, headers=HEADERS, timeout=60, allow_redirects=True)
        status, body, ctype, final = (
            r.status_code,
            r.content,
            r.headers.get("Content-Type", ""),
            r.url,
        )
    except Exception as e:  # network failure is recorded, not hidden
        status, body, ctype, final = -1, b"", "error: %s" % type(e).__name__, url
    if status != 200:
        # Some municipal sites refuse the Python TLS client. curl with the same headers is accepted.
        import subprocess
        import tempfile

        tmp = os.path.join(tempfile.gettempdir(), "depots_fetch_%d.tmp" % os.getpid())
        cmd = [
            "curl",
            "-sS",
            "-L",
            "--compressed",
            "--max-time",
            "90",
            "-o",
            tmp,
            "-w",
            "%{http_code}|%{content_type}|%{url_effective}",
        ]
        for k, v in HEADERS.items():
            cmd += ["-H", "%s: %s" % (k, v)]
        cmd.append(url)
        try:
            out = subprocess.run(
                cmd, capture_output=True, text=True, timeout=120
            ).stdout.strip()
            code, ctype2, final2 = (out.split("|") + ["", ""])[:3]
            if code.isdigit():
                status, ctype, final = int(code), ctype2, final2
                with open(tmp, "rb") as f:
                    body = f.read()
        except Exception as e:
            ctype = "curl error: %s" % type(e).__name__
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    low = ctype.lower()
    if "pdf" in low or body[:4] == b"%PDF":
        ext = "pdf"
    elif "json" in low:
        ext = "json"
    elif "csv" in low:
        ext = "csv"
    elif "spreadsheet" in low or "excel" in low:
        ext = "xlsx"
    elif "html" in low or "xml" in low:
        ext = "html"
    else:
        ext = "bin"
    raw_path = os.path.join(out_dir, name + "." + ext)
    if status == 200:
        with open(raw_path, "wb") as f:
            f.write(body)
        if ext == "html":
            enc = "utf-8"
            try:
                text = html_to_text(body.decode(enc, errors="replace"))
            except Exception:
                text = ""
            with open(os.path.join(out_dir, name + ".txt"), "w", encoding="utf-8") as f:
                f.write(text)
    log = os.path.join(
        os.path.dirname(os.path.abspath(out_dir.rstrip("/\\"))), "depots_fetch_log.csv"
    )
    new = not os.path.exists(log)
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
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
                raw_path if status == 200 else "",
            ]
        )
    print(status, len(body), ctype, raw_path if status == 200 else "NOT SAVED")


if __name__ == "__main__":
    main()
