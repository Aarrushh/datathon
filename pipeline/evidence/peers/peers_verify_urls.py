"""Check public URLs without downloading the body. Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_verify_urls.py head URL [URL ...]
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_verify_urls.py hrefs PAGE_URL REGEX

head  : opens each URL with a streamed GET, prints status, final URL, content-type,
        content-length and last-modified, then closes the connection.
hrefs : downloads one HTML page and prints every href / src / quoted URL that matches REGEX.
No login, no key. Nothing downloaded is executed.
"""

import datetime as dt
import json
import re
import sys

import requests

UA = "Mozilla/5.0 (research-client)"


def head(urls):
    for u in urls:
        try:
            with requests.get(
                u, headers={"User-Agent": UA}, stream=True, timeout=60
            ) as r:
                print(
                    json.dumps(
                        {
                            "url": u,
                            "status": r.status_code,
                            "final_url": r.url,
                            "content_type": r.headers.get("content-type"),
                            "content_length": r.headers.get("content-length"),
                            "last_modified": r.headers.get("last-modified"),
                            "checked_utc": dt.datetime.now(dt.timezone.utc).strftime(
                                "%Y-%m-%dT%H:%M:%SZ"
                            ),
                        }
                    )
                )
        except Exception as e:  # report and continue
            print(json.dumps({"url": u, "error": repr(e)[:300]}))


def hrefs(page, pat):
    r = requests.get(page, headers={"User-Agent": UA}, timeout=60)
    print("status", r.status_code, "final_url", r.url, "bytes", len(r.content))
    found = set(re.findall(r"""(?:href|src)=["']([^"']+)["']""", r.text))
    found |= set(re.findall(r"""["'](https?://[^"'\s<>]+)["']""", r.text))
    for u in sorted(found):
        if re.search(pat, u, flags=re.I):
            print(u)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    mode = sys.argv[1]
    if mode == "head":
        head(sys.argv[2:])
    elif mode == "hrefs":
        hrefs(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit("mode must be head or hrefs")


if __name__ == "__main__":
    main()
