"""Facts for pipeline/evidence/tables/peer_feed_notes.md. Label: research-peers.
Prints, per feed: files and sizes, agencies, route_type counts, feed_info, calendar span,
shape_dist_traveled presence and sample values in shapes.txt and stop_times.txt header.
Usage: pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_feed_notes_facts.py
"""

import csv, io, zipfile, os
from collections import Counter

csv.field_size_limit(10**9)
B = "pipeline/evidence/data_raw/peers/"
F = {
    "helsinki": B + "helsinki/hsl.zip",
    "berlin": B + "berlin/vbb_gtfs.zip",
    "brussels": B + "brussels/stib_gtfs.zip",
    "paris": B + "paris/IDFM-gtfs.zip",
}


def rd(zf, n):
    return csv.DictReader(
        io.TextIOWrapper(zf.open(n), encoding="utf-8-sig", newline="")
    )


for city, p in F.items():
    zf = zipfile.ZipFile(p)
    names = zf.namelist()
    print("=====", city, os.path.getsize(p), "bytes")
    print("files:", [(i.filename, i.file_size) for i in zf.infolist()])
    ag = list(rd(zf, "agency.txt"))
    print(
        "agencies:",
        len(ag),
        [(a.get("agency_id"), a.get("agency_name")) for a in ag][:12],
    )
    rt = Counter()
    for r in rd(zf, "routes.txt"):
        rt[(r.get("agency_id"), r.get("route_type"))] += 1
    if city in ("berlin", "paris"):
        print(
            "routes by (agency,type) for bus types, top:",
            [(k, v) for k, v in rt.most_common() if k[1] in ("3", "700", "702", "704")][
                :8
            ],
        )
        print(
            "bvg-like agency:",
            [
                a
                for a in ag
                if "BVG" in a.get("agency_name", "")
                or "RATP" in a.get("agency_name", "")
            ][:5],
        )
    else:
        print("routes by (agency,type):", rt.most_common(12))
    if "feed_info.txt" in names:
        print("feed_info:", list(rd(zf, "feed_info.txt")))
    if "shapes.txt" in names:
        r = rd(zf, "shapes.txt")
        print("shapes header:", r.fieldnames)
        vals = []
        for i, row in enumerate(r):
            if i > 400:
                break
            vals.append(row.get("shape_dist_traveled"))
        print("shape_dist sample:", vals[:3], vals[-3:])
    else:
        print("no shapes.txt")
    st = rd(zf, "stop_times.txt")
    print("stop_times header:", st.fieldnames)
    print("trips header:", rd(zf, "trips.txt").fieldnames)
