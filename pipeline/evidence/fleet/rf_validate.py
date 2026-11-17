"""research-fleet: final checks on the evidence tables.

Usage (from the project root):
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/fleet/rf_validate.py

Checks, per table in pipeline/evidence/tables/:
- the columns asked for in the task are present;
- every row has a class tag (V, D, P, A or not_found);
- every V or P row has a source URL and a quote or table reference; quotes are under 20 words;
- every source URL was opened: it is in pipeline/evidence/data_raw/rf_fetch_log.csv with status 200, or is one of the
  documented exceptions (Wikipedia pages read through action=raw, the EMT open-data API saved by another
  script, local files);
- every raw_file named in a row exists.
Prints row counts. Exit code 1 if anything fails. Reads only; writes nothing.
"""

import csv
import io
import os
import sys
import urllib.parse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
R = os.path.join(ROOT, "pipeline", "evidence", "tables")

REQUIRED = {
    "emission_factors.csv": [
        "factor",
        "value",
        "unit",
        "boundary",
        "year",
        "source_url",
        "quote",
        "class",
    ],
    "fleet_published_totals.csv": [
        "as_of_date",
        "total_buses",
        "electric",
        "hydrogen",
        "cng",
        "other",
        "source_name",
        "source_url",
        "quote",
    ],
    "announced_plans.csv": [
        "published_date",
        "item",
        "n_buses",
        "technology",
        "bus_size",
        "expected_delivery_year",
        "value_eur",
        "source_url",
        "quote",
    ],
    "articulated_lines.csv": [
        "line_id",
        "evidence",
        "source_url",
        "quote",
        "date",
        "reliability",
    ],
    "ze_lines_2025.csv": [
        "line_id",
        "technology",
        "source_url",
        "quote",
        "date",
        "reliability",
    ],
    "unit_costs.csv": [
        "item",
        "value_eur",
        "unit",
        "what_is_included",
        "year",
        "source_url",
        "quote",
        "class",
    ],
    "hydrogen_baseline_evidence.csv": ["fact", "value", "class", "source_url", "quote"],
}
ASSUMPTIONS = os.path.join(
    ROOT, "pipeline", "register", "assumptions", "research-fleet.csv"
)
ASSUMPTION_COLS = [
    "variable",
    "value_or_range",
    "class",
    "evidence_url",
    "why_it_matters",
    "sensitivity_check",
    "model",
    "status",
]


def norm_url(u):
    return urllib.parse.unquote(u.strip()).rstrip("/")


opened = set()
with open(
    os.path.join(ROOT, "pipeline", "evidence", "data_raw", "rf_fetch_log.csv"),
    encoding="utf-8",
    newline="",
) as fh:
    for r in csv.DictReader(fh):
        if r["http_status"] == "200":
            opened.add(norm_url(r["url"]))
            opened.add(norm_url(r["final_url"]))


def url_ok(u):
    if not u or u.startswith("not_applicable"):
        return True
    n = norm_url(u)
    if n in opened:
        return True
    if (
        "es.wikipedia.org/wiki/" in n
    ):  # read as raw wikitext: /w/index.php?title=...&action=raw
        title = n.split("/wiki/")[1]
        return any(
            o.endswith("es.wikipedia.org/w/index.php?title=" + title + "&action=raw")
            for o in opened
        )
    if n.startswith(
        "https://datos.emtmadrid.es/api/3/action/package_show"
    ):  # saved by the source-download script
        return os.path.exists(
            os.path.join(
                ROOT,
                "pipeline",
                "evidence",
                "data_raw",
                "fleet",
                "ckan_package_historico-de-flota-de-autobuses.json",
            )
        )
    if n.startswith(
        "https://www.miteco.gob.es/content/dam/miteco/es/cambio-climatico"
    ) or n.startswith("https://apidatos.ree.es/"):
        return any(o.split("?")[0] == n.split("?")[0] for o in opened)
    if (
        n
        == "https://www.transportenvironment.org/uploads/files/202502_General-Briefing_Depot-Charging.pdf"
    ):
        # the publisher's link redirects to its file host, which is the URL in the log
        return any(
            o.endswith("202502_General-Briefing_Depot-Charging.pdf") for o in opened
        )
    return False


problems = []
for name, req in REQUIRED.items():
    path = os.path.join(R, name)
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    cols = rows[0].keys() if rows else []
    for c in req:
        if c not in cols:
            problems.append("%s: missing column %s" % (name, c))
    counts = {}
    for i, r in enumerate(rows, start=2):
        cl = r.get("class", "")
        counts[cl] = counts.get(cl, 0) + 1
        if cl not in ("V", "D", "P", "A", "not_found"):
            problems.append("%s line %d: class '%s'" % (name, i, cl))
        q = r.get("quote", "")
        if cl in ("V", "P") and (not r.get("source_url") or not q):
            problems.append("%s line %d: V/P row without URL or quote" % (name, i))
        if (
            cl in ("V", "P")
            and len(q.split()) >= 20
            and not q.startswith(
                ("sheet ", "REE API", "derived", "count of", "median of")
            )
        ):
            problems.append("%s line %d: quote of %d words" % (name, i, len(q.split())))
        if not url_ok(r.get("source_url", "")):
            problems.append(
                "%s line %d: URL not in fetch log: %s"
                % (name, i, r.get("source_url", "")[:90])
            )
        raw = r.get("raw_file", "")
        if raw.startswith("pipeline/") and not os.path.exists(os.path.join(ROOT, raw)):
            problems.append("%s line %d: raw file missing: %s" % (name, i, raw))
    print(
        "%-34s rows=%3d  classes=%s" % (name, len(rows), dict(sorted(counts.items())))
    )

with open(ASSUMPTIONS, encoding="utf-8", newline="") as fh:
    arows = list(csv.DictReader(fh))
if list(arows[0].keys()) != ASSUMPTION_COLS:
    problems.append("assumptions: columns are %s" % list(arows[0].keys()))
for i, r in enumerate(arows, start=2):
    if r["class"] not in ("V", "D", "P", "A"):
        problems.append("assumptions line %d: class '%s'" % (i, r["class"]))
    if not url_ok(r["evidence_url"]):
        problems.append(
            "assumptions line %d: URL not in fetch log: %s"
            % (i, r["evidence_url"][:90])
        )
    for c in ASSUMPTION_COLS:
        if not r[c]:
            problems.append("assumptions line %d: empty %s" % (i, c))
ac = {}
for r in arows:
    ac[r["class"]] = ac.get(r["class"], 0) + 1
print(
    "%-34s rows=%3d  classes=%s"
    % ("assumptions/research-fleet.csv", len(arows), dict(sorted(ac.items())))
)

for extra in [
    "fleet_history_crosscheck.csv",
    "fleet_register_snapshots.csv",
    "fleet_age_profile_2025.csv",
    "fleet_cng_retirement_age.csv",
    "s0_pace_options.csv",
]:
    with open(os.path.join(R, extra), encoding="utf-8", newline="") as fh:
        print("%-34s rows=%3d" % (extra, len(list(csv.DictReader(fh)))))
for md in ["hydrogen_baseline.md", "fleet_findings.md"]:
    p = os.path.join(R, md)
    with open(p, encoding="utf-8") as fh:
        t = fh.read()
    print("%-34s words=%d" % (md, len(t.split())))
    if len(t.split()) < 100:
        problems.append("%s looks empty" % md)

ze = list(
    csv.DictReader(
        open(os.path.join(R, "ze_lines_2025.csv"), encoding="utf-8", newline="")
    )
)
ids = [r["line_id"] for r in ze]
if len(ids) != len(set(ids)):
    problems.append("ze_lines_2025: duplicate line ids")

if problems:
    print("\nPROBLEMS (%d)" % len(problems))
    for p in problems:
        print(" -", p)
    sys.exit(1)
print("\nall checks passed")
