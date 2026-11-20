"""Gate A check: re-open cited URLs live and test that the value/quote appears.
Pages are read into memory only (nothing saved). Output: printed results as CSV-ish lines,
plus pipeline/checks/verdicts/reports/_citation_live_A.json for the auditor to merge."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import html, io, json, os, re, sys, unicodedata
import pandas as pd
import requests

P = str(Path(__file__).resolve().parents[2])
R = str(need(os.path.join(P, "evidence", "tables")))
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}


def cell(f, row, col):
    d = pd.read_csv(os.path.join(R, f), dtype=str)
    return d.iloc[row - 2][col]


def norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace(" ", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", s).lower()


def text_of(url):
    r = requests.get(url, headers=UA, timeout=60)
    ct = r.headers.get("content-type", "")
    if r.status_code != 200:
        return r.status_code, ""
    if (
        "pdf" in ct
        or url.lower().split("?")[0].endswith(".pdf")
        or r.content[:4] == b"%PDF"
    ):
        try:
            from pypdf import PdfReader
        except ImportError:
            return r.status_code, "__PDF_NO_READER__"
        rd = PdfReader(io.BytesIO(r.content))
        return r.status_code, norm(" ".join((p.extract_text() or "") for p in rd.pages))
    t = r.content.decode(r.encoding or "utf-8", errors="replace")
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return r.status_code, norm(t)


# (file, row, column with value, url column, needles that must all appear)
CHECKS = [
    (
        "depots.csv",
        2,
        "chargers_reported",
        "chargers_url",
        ["320 puntos de recarga", "230", "90 por enchufe"],
    ),
    (
        "depots.csv",
        3,
        "chargers_reported",
        "chargers_url",
        ["20 autobuses electricos conectados"],
    ),
    (
        "depots.csv",
        4,
        "connection_mw_direct",
        "connection_url",
        ["318 pantografos", "hasta 20 mw", "32 meses"],
    ),
    (
        "depots.csv",
        5,
        "chargers_reported",
        "chargers_url",
        ["diez cargadores", "263.333"],
    ),
    (
        "depots.csv",
        6,
        "chargers_reported",
        "chargers_url",
        ["20 puntos de recarga", "114", "8 megavatios", "5 mw"],
    ),
    (
        "depots.csv",
        7,
        "capacity_buses_if_published",
        "chargers_url",
        ["620 autobuses", "subestacion"],
    ),
    ("fleet_published_totals.csv", 2, "total_buses", "source_url", ["2.150 autobuses"]),
    (
        "fleet_published_totals.csv",
        3,
        "total_buses",
        "source_url",
        ["456 autobuses electricos", "1.773"],
    ),
    ("fleet_published_totals.csv", 4, "total_buses", "source_url", ["2210"]),
    (
        "fleet_published_totals.csv",
        6,
        "total_buses",
        "source_url",
        ["2.215", "615.000", "800.000", "linea 34"],
    ),
    ("announced_plans.csv", 2, "n_buses", "source_url", ["65 autobuses electricos"]),
    ("announced_plans.csv", 4, "n_buses", "source_url", ["50", "40", "30", "linea 34"]),
    (
        "announced_plans.csv",
        17,
        "n_buses",
        "source_url",
        ["70 nuevos autobuses electricos"],
    ),
    (
        "announced_plans.csv",
        21,
        "expected_delivery_year",
        "source_url",
        ["en 2030", "cero emisiones"],
    ),
    (
        "announced_plans.csv",
        28,
        "expected_delivery_year",
        "source_url",
        ["en 2033", "cero emisiones"],
    ),
    ("articulated_lines.csv", 5, "line_id", "source_url", ["articulados"]),
    ("articulated_lines.csv", 7, "line_id", "source_url", ["citaro c2g"]),
    ("peers.csv", 4, "value", "source_url", ["600"]),
    ("peers.csv", 6, "value", "source_url", ["2035"]),
    ("peers.csv", 10, "value", "source_url", ["1.532", "277"]),
    ("peers.csv", 17, "value", "source_url", ["862"]),
    ("peers.csv", 18, "value", "source_url", ["93 electric buses", "2035"]),
    ("peers.csv", 24, "value", "source_url", ["4 700", "1 100"]),
    ("ze_lines_2025.csv", 2, "line_id", "source_url", ["40 lineas", "m1"]),
    ("ze_lines_2025.csv", 3, "line_id", "source_url", ["la 76"]),
]

out = []
cache = {}
for f, row, vcol, ucol, needles in CHECKS:
    val = cell(f, row, vcol)
    url = cell(f, row, ucol).split(";")[0].strip()
    try:
        if url not in cache:
            cache[url] = text_of(url)
        code, txt = cache[url]
    except Exception as e:
        code, txt = f"ERR {type(e).__name__}", ""
    if not txt:
        res, note = "unreachable", f"HTTP {code}"
    else:
        found = {n: norm(n) in txt for n in needles}
        res = "confirmed" if all(found.values()) else "not_supported"
        note = "; ".join(
            f"'{k}' {'found' if v else 'NOT found'}" for k, v in found.items()
        )
    out.append(
        dict(
            file=f"research/{f}",
            row=row,
            value=str(val)[:80],
            url=url,
            result=res,
            note=f"live {code}: {note}",
        )
    )
    print(f, row, res, note, flush=True)

report_path = os.path.join(P, "checks", "verdicts", "reports", "_citation_live_A.json")
with open(report_path, "w", encoding="utf-8") as report:
    json.dump(out, report, ensure_ascii=False, indent=1)
by_result = {}
for item in out:
    by_result[item["result"]] = by_result.get(item["result"], 0) + 1
check(
    "no cited page contradicts the value quoted from it",
    by_result.get("not_supported", 0) == 0,
    str(by_result),
)
check(
    "every cited page could be opened and read by this script",
    len(out) > 0 and by_result.get("unreachable", 0) == 0,
    str(by_result),
)
finish()
