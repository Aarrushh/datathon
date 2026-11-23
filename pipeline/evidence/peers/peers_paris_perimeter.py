"""Build the Paris perimeter list: bus lines operated by RATP on 31 Dec 2025. Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_paris_perimeter.py SNAPSHOT_ZIP CURRENT_ZIP OUT_CSV

SNAPSHOT_ZIP: the IDFM GTFS as archived by transport.data.gouv.fr on 2025-12-31.
CURRENT_ZIP : the IDFM GTFS downloaded for the benchmark.
Both zips are read as data only. Output: one row per bus route (route_type 3) whose
agency in the snapshot was RATP (variant A, the public operator itself) or one of
the two lots that RATP Cap Ile-de-France, a RATP Group subsidiary, took over on
1 Nov 2025: Bord de Marne and Boucles Nord de Seine (variant B adds these to A).
The column perimeter_variant holds A_epic_ratp or B_ratp_cap_lot.
"""

import csv
import io
import os
import sys
import zipfile
from collections import Counter

csv.field_size_limit(10**9)
ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)


def project_path(path):
    """The path of a saved raw copy as written in the table: from the project root, with /."""
    return os.path.relpath(os.path.abspath(path), ROOT).replace("\\", "/")


def table(zf, name):
    with io.TextIOWrapper(zf.open(name), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    snap, cur, out = sys.argv[1], sys.argv[2], sys.argv[3]
    zs, zc = zipfile.ZipFile(snap), zipfile.ZipFile(cur)
    ag_s = {a["agency_id"]: a["agency_name"] for a in table(zs, "agency.txt")}
    ag_c = {a["agency_id"]: a["agency_name"] for a in table(zc, "agency.txt")}
    rs = table(zs, "routes.txt")
    rc = {r["route_id"]: r for r in table(zc, "routes.txt")}

    print(
        "snapshot agencies with 'RATP' in name:",
        {k: v for k, v in ag_s.items() if "RATP" in v.upper()},
    )
    print("snapshot bus routes by agency (top 25):")
    for a, n in Counter(
        ag_s.get(r["agency_id"], "?") for r in rs if r["route_type"] == "3"
    ).most_common(25):
        print("   ", a, n)

    ratp_ids = [k for k, v in ag_s.items() if v.strip().upper() == "RATP"]
    cap_ids = [
        k
        for k, v in ag_s.items()
        if v.strip() in ("Bord de Marne", "Boucles Nord de Seine")
    ]
    print("variant A agency ids:", ratp_ids, "| variant B extra agency ids:", cap_ids)
    rows = []
    for r in rs:
        if r["agency_id"] in ratp_ids + cap_ids and r["route_type"] == "3":
            c = rc.get(r["route_id"])
            rows.append(
                {
                    "route_id": r["route_id"],
                    "route_short_name": r.get("route_short_name", ""),
                    "route_long_name": r.get("route_long_name", ""),
                    "agency_20251231": ag_s[r["agency_id"]],
                    "perimeter_variant": "A_epic_ratp"
                    if r["agency_id"] in ratp_ids
                    else "B_ratp_cap_lot",
                    "in_current_feed": "yes" if c else "no",
                    "current_agency_id": c["agency_id"] if c else "",
                    "current_agency_name": ag_c.get(c["agency_id"], "") if c else "",
                    "current_route_short_name": c.get("route_short_name", "")
                    if c
                    else "",
                    "current_route_type": c.get("route_type", "") if c else "",
                    "raw_file": project_path(snap) + "; " + project_path(cur),
                    "class": "D: RATP and RATP Cap lot bus routes selected from the IDFM GTFS snapshot of 31 Dec 2025, matched with the current feed",
                }
            )
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("rows by variant:", Counter(x["perimeter_variant"] for x in rows))
    print(
        "present in current feed by variant:",
        Counter(x["perimeter_variant"] for x in rows if x["in_current_feed"] == "yes"),
    )
    print("RATP + RATP Cap bus routes in snapshot:", len(rows))
    print(
        "still present in current feed:",
        sum(1 for x in rows if x["in_current_feed"] == "yes"),
    )
    print("current agency of those routes:")
    for a, n in Counter(
        (x["current_agency_id"], x["current_agency_name"]) for x in rows
    ).most_common():
        print("   ", a, n)
    # reverse check: current routes in the ex-RATP lots that were NOT RATP in the snapshot
    snap_ratp = {x["route_id"] for x in rows}
    lots = {x["current_agency_id"] for x in rows if x["current_agency_id"]}
    extra = Counter()
    for rid, r in rc.items():
        if r["agency_id"] in lots and r["route_type"] == "3" and rid not in snap_ratp:
            extra[(r["agency_id"], ag_c.get(r["agency_id"], ""))] += 1
    print(
        "current bus routes in those agencies that were not RATP bus routes on 2025-12-31:"
    )
    for a, n in extra.most_common():
        print("   ", a, n)


if __name__ == "__main__":
    main()
