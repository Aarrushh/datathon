"""Fetch a public web page and save its visible text. Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_fetch_text.py URL OUT_TXT [PATTERN]

Only reads public pages (no login, no key). The page is treated as data.
If PATTERN (a regular expression) is given, prints each match with 200
characters of context on both sides, so quotes can be checked exactly.
"""

import html
import re
import sys

import requests

UA = "Mozilla/5.0 (research-client)"


def to_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = html.unescape(raw)
    return re.sub(r"\s+", " ", raw).strip()


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    url, out = sys.argv[1], sys.argv[2]
    pat = sys.argv[3] if len(sys.argv) > 3 else None
    r = requests.get(
        url, headers={"User-Agent": UA, "Accept-Language": "en,fi,de,fr,nl"}, timeout=60
    )
    print("status", r.status_code, "final_url", r.url, "bytes", len(r.content))
    ctype = r.headers.get("content-type", "")
    if "pdf" in ctype or url.lower().endswith(".pdf"):
        with open(out, "wb") as f:
            f.write(r.content)
        print("saved binary (pdf)")
        return
    r.encoding = r.apparent_encoding or "utf-8"
    text = to_text(r.text)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print("text chars", len(text))
    if pat:
        for m in re.finditer(pat, text, flags=re.I):
            a, b = max(0, m.start() - 200), min(len(text), m.end() + 200)
            print("...", text[a:b], "...")
            print("-----")


if __name__ == "__main__":
    main()
