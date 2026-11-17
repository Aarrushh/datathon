"""Download one public file and print its size, sha256 and UTC time. Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_download.py URL OUT_PATH

No login, no key. The download is saved as data and never executed.
Prints one JSON line so the caller can copy the values into SOURCES_peers.csv.
"""

import datetime as dt
import hashlib
import json
import os
import sys

import requests

UA = "Mozilla/5.0 (research-client)"


def main():
    url, out = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    h = hashlib.sha256()
    n = 0
    with requests.get(url, headers={"User-Agent": UA}, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(out, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
                h.update(chunk)
                n += len(chunk)
        info = {
            "url": url,
            "final_url": r.url,
            "status": r.status_code,
            "content_type": r.headers.get("content-type"),
            "last_modified": r.headers.get("last-modified"),
            "local_path": out.replace("\\", "/"),
            "bytes": n,
            "sha256": h.hexdigest(),
            "downloaded_utc": dt.datetime.now(dt.timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
        }
    print(json.dumps(info))


if __name__ == "__main__":
    main()
