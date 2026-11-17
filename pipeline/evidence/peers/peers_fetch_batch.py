"""Open a list of public sources, save them, log them and print quote checks.
Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_fetch_batch.py LIST_TSV LOG_CSV [CONTEXT]

LIST_TSV: tab-separated, no header: out_path <TAB> url <TAB> regex (regex may be empty).
          out_path ending in .pdf is saved as binary and its text is written next to it
          as out_path + ".txt". Anything else is saved as visible page text.
LOG_CSV : appended. Columns: fetched_utc, url, final_url, status, content_type, bytes,
          sha256_raw, local_path, n_pattern_hits.
No login, no key. Everything fetched is treated as data and never executed.
"""

import csv
import datetime as dt
import hashlib
import html
import io
import os
import re
import sys

import requests

UA = "Mozilla/5.0 (research-client)"
LOG_COLS = [
    "fetched_utc",
    "url",
    "final_url",
    "status",
    "content_type",
    "bytes",
    "sha256_raw",
    "local_path",
    "n_pattern_hits",
]


def to_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = html.unescape(raw)
    return re.sub(r"\s+", " ", raw).strip()


def pdf_text(content):
    from pypdf import PdfReader

    rd = PdfReader(io.BytesIO(content))
    parts = []
    for i, page in enumerate(rd.pages):
        try:
            t = page.extract_text() or ""
        except Exception as e:
            t = "[page %d unreadable: %s]" % (i + 1, e)
        parts.append("\n[[page %d]]\n%s" % (i + 1, t))
    return "".join(parts)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    lst, log = sys.argv[1], sys.argv[2]
    ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 160
    new_log = not os.path.exists(log)
    with open(lst, encoding="utf-8") as f:
        items = [
            ln.rstrip("\n").split("\t")
            for ln in f
            if ln.strip() and not ln.startswith("#")
        ]
    with open(log, "a", newline="", encoding="utf-8") as lf:
        w = csv.writer(lf)
        if new_log:
            w.writerow(LOG_COLS)
        for it in items:
            out, url = it[0], it[1]
            pat = it[2] if len(it) > 2 else ""
            print("=" * 100)
            print(out, "<-", url)
            try:
                r = requests.get(
                    url,
                    headers={"User-Agent": UA, "Accept-Language": "en,fi,de,fr,nl"},
                    timeout=90,
                )
            except Exception as e:
                print("ERROR", repr(e)[:300])
                w.writerow(
                    [
                        dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        url,
                        "",
                        "error",
                        "",
                        0,
                        "",
                        "",
                        0,
                    ]
                )
                continue
            now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            ctype = r.headers.get("content-type", "")
            sha = hashlib.sha256(r.content).hexdigest()
            print(
                "status",
                r.status_code,
                "final",
                r.url,
                "bytes",
                len(r.content),
                "type",
                ctype,
            )
            hits = 0
            if r.status_code == 200:
                os.makedirs(os.path.dirname(out), exist_ok=True)
                if out.lower().endswith(".pdf"):
                    with open(out, "wb") as f:
                        f.write(r.content)
                    try:
                        text = pdf_text(r.content)
                    except Exception as e:
                        text = "[pdf text extraction failed: %s]" % e
                    with open(out + ".txt", "w", encoding="utf-8") as f:
                        f.write(text)
                else:
                    r.encoding = r.apparent_encoding or "utf-8"
                    text = to_text(r.text)
                    with open(out, "w", encoding="utf-8") as f:
                        f.write(text)
                flat = re.sub(r"\s+", " ", text)
                if pat:
                    last = -(10**9)
                    for m in re.finditer(pat, flat, flags=re.I):
                        if m.start() - last < ctx:
                            continue
                        last = m.start()
                        a, b = max(0, m.start() - ctx), min(len(flat), m.end() + ctx)
                        print("   >>", flat[a:b])
                        hits += 1
                        if hits >= 12:
                            break
                print("chars", len(flat), "pattern hits", hits)
            w.writerow(
                [
                    now,
                    url,
                    r.url,
                    r.status_code,
                    ctype,
                    len(r.content),
                    sha,
                    out.replace("\\", "/") if r.status_code == 200 else "",
                    hits,
                ]
            )
            lf.flush()


if __name__ == "__main__":
    main()
