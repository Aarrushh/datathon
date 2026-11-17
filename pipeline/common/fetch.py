"""The only way to download: saves a raw copy with its checksum and writes one line to the fetch log.

The one place that talks to public websites and open-data APIs. A download is data; nothing in it is run.
"""

import csv
import datetime as dt
import os
import subprocess
import tempfile
from pathlib import Path

import requests

from pipeline.common.checksum import file_checksum
from pipeline.common.paths import project_root

# The fetch log, as folders and file name below the project folder. Named here and nowhere else.
FETCH_LOG = ("pipeline", "evidence", "data_raw", "fetch_log.csv")
LOG_COLUMNS = [
    "accessed_utc",
    "url",
    "final_url",
    "http_status",
    "content_type",
    "bytes",
    "saved_as",
    "sha256",
]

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


def fetch_log_path():
    """Return the path of the one fetch log."""
    return project_root().joinpath(*FETCH_LOG)


def _shown(path):
    """The path as written in the log: below the project folder where possible, with forward slashes."""
    full = Path(path).resolve()
    try:
        return full.relative_to(project_root().resolve()).as_posix()
    except ValueError:
        return full.as_posix()


def _get_with_requests(url, headers, timeout):
    try:
        response = requests.get(
            url, headers=headers, timeout=timeout, allow_redirects=True
        )
    except Exception as exc:
        return -1, b"", "error: %s" % type(exc).__name__, url
    return (
        response.status_code,
        response.content,
        response.headers.get("Content-Type", ""),
        response.url,
    )


def _get_with_curl(url, headers, timeout):
    """Some public sites refuse the Python client and accept curl with the same headers."""
    handle, scratch = tempfile.mkstemp(prefix="fetch_", suffix=".part")
    os.close(handle)
    command = [
        "curl",
        "-sS",
        "-L",
        "--compressed",
        "--max-time",
        str(int(timeout)),
        "-o",
        scratch,
    ]
    command += ["-w", "%{http_code}|%{content_type}|%{url_effective}"]
    for name, value in headers.items():
        command += ["-H", "%s: %s" % (name, value)]
    command.append(url)
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout + 30
        )
        code, content_type, final_url = (done.stdout.strip().split("|") + ["", ""])[:3]
        if not code.isdigit():
            return -1, b"", "curl error: no status", url
        with open(scratch, "rb") as source:
            return int(code), source.read(), content_type, final_url
    except Exception as exc:
        return -1, b"", "curl error: %s" % type(exc).__name__, url
    finally:
        if os.path.exists(scratch):
            os.remove(scratch)


def _log(row):
    log = fetch_log_path()
    log.parent.mkdir(parents=True, exist_ok=True)
    is_new = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if is_new:
            writer.writerow(LOG_COLUMNS)
        writer.writerow([row[column] for column in LOG_COLUMNS])


def fetch(url, dest, replace=False, headers=None, timeout=60):
    """Download `url` to the file `dest` and write one line to the fetch log.

    A raw copy that already exists is kept, and nothing is downloaded, unless `replace` is true.
    The Python client is tried first, then curl with the same headers.
    Returns the log line as a dictionary, plus "downloaded" (True or False).
    Raises RuntimeError if the download fails; the failure is still written to the fetch log.
    """
    dest = Path(dest)
    if dest.exists() and not replace:
        row = {
            "accessed_utc": "",
            "url": url,
            "final_url": "",
            "http_status": "",
            "content_type": "",
            "bytes": dest.stat().st_size,
            "saved_as": _shown(dest),
            "sha256": file_checksum(dest),
            "downloaded": False,
        }
        print(
            "fetch: kept the existing raw copy %s (%d bytes)"
            % (row["saved_as"], row["bytes"])
        )
        return row

    headers = dict(HEADERS if headers is None else headers)
    status, body, content_type, final_url = _get_with_requests(url, headers, timeout)
    if status != 200:
        first = (status, content_type)
        status, body, content_type, final_url = _get_with_curl(url, headers, timeout)
        if status != 200:
            content_type = "%s (python client: %s %s)" % (
                content_type,
                first[0],
                first[1],
            )

    row = {
        "accessed_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "url": url,
        "final_url": final_url,
        "http_status": status,
        "content_type": content_type,
        "bytes": len(body),
        "saved_as": "",
        "sha256": "",
        "downloaded": False,
    }
    if status == 200:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "wb") as handle:
            handle.write(body)
        row["saved_as"] = _shown(dest)
        row["sha256"] = file_checksum(dest)
        row["downloaded"] = True
    _log(row)
    if status != 200:
        raise RuntimeError(
            "fetch: could not download %s (status %s, %s). Nothing was saved."
            % (url, status, content_type)
        )
    print(
        "fetch: saved %s (%d bytes, sha256 %s) from %s"
        % (row["saved_as"], row["bytes"], row["sha256"], url)
    )
    return row
