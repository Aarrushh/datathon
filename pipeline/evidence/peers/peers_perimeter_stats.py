"""Feed usability check inside the mandated perimeter of each peer feed. Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_perimeter_stats.py CITY DATE[,DATE...] OUT_CSV

CITY: helsinki | berlin | brussels | paris_A | paris_B
For each date it appends one row to OUT_CSV with: active routes, distinct route_short_name,
trips, share of trips with a shape, share with block_id, and a PRELIMINARY daily km obtained as
(trips on the day) x (length of the trip's shape). Shape length is the haversine sum of the shape
points; where the feed has shapes.shape_dist_traveled the feed's own length is reported too.
This is a feasibility check for the benchmark engine (M17 in NB3), not the File 1 value:
it assumes every trip runs its whole shape. The zips are read as data only.
"""

import csv
import datetime as dt
import io
import math
import os
import sys
import zipfile
from collections import Counter, defaultdict

csv.field_size_limit(10**9)
DOW = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
BASE = "pipeline/evidence/data_raw/peers/"
FEEDS = {
    "helsinki": BASE + "helsinki/hsl.zip",
    "berlin": BASE + "berlin/vbb_gtfs.zip",
    "brussels": BASE + "brussels/stib_gtfs.zip",
    "paris_A": BASE + "paris/IDFM-gtfs.zip",
    "paris_B": BASE + "paris/IDFM-gtfs.zip",
}
PARIS_LIST = "pipeline/evidence/tables/peer_paris_ratp_lines_20251231.csv"
COLS = [
    "city",
    "date",
    "weekday",
    "perimeter_routes_in_feed",
    "routes_active",
    "short_names_active",
    "trips",
    "trips_with_shape_pct",
    "trips_with_block_id_pct",
    "shapes_used",
    "km_prelim_haversine",
    "km_prelim_feed_shape_dist",
    "route_type_counts_active",
    "note",
    "raw_file",
    "class",
]


def rows(zf, name):
    with io.TextIOWrapper(zf.open(name), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            yield r


def d(s):
    return dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))


def hav(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 2 * 6371.0088 * math.asin(math.sqrt(a))


def in_perimeter(city, r, paris_ids):
    t = r.get("route_type", "")
    if city == "helsinki":
        return t.isdigit() and 700 <= int(t) <= 799
    if city == "berlin":
        return r.get("agency_id") == "796" and t in ("700", "3")
    if city == "brussels":
        return t == "3"
    return r["route_id"] in paris_ids[city]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    city, dates, out_csv = (
        sys.argv[1],
        [dt.date.fromisoformat(x) for x in sys.argv[2].split(",")],
        sys.argv[3],
    )
    paris_ids = {}
    if city.startswith("paris"):
        with open(PARIS_LIST, encoding="utf-8") as f:
            pl = list(csv.DictReader(f))
        paris_ids = {
            "paris_A": {
                r["route_id"] for r in pl if r["perimeter_variant"] == "A_epic_ratp"
            },
            "paris_B": {r["route_id"] for r in pl},
        }
    zf = zipfile.ZipFile(FEEDS[city])
    names = set(zf.namelist())
    route = {}
    for r in rows(zf, "routes.txt"):
        if in_perimeter(city, r, paris_ids):
            route[r["route_id"]] = (
                r.get("route_short_name", ""),
                r.get("route_type", ""),
            )
    print(
        city,
        "perimeter routes in feed:",
        len(route),
        "| distinct short names:",
        len({v[0] for v in route.values()}),
    )
    trips = []  # (service_id, route_id, shape_id, has_block)
    for r in rows(zf, "trips.txt"):
        if r["route_id"] in route:
            trips.append(
                (
                    r["service_id"],
                    r["route_id"],
                    r.get("shape_id", ""),
                    bool(r.get("block_id", "")),
                )
            )
    cal, add, rem = {}, defaultdict(set), defaultdict(set)
    if "calendar.txt" in names:
        for r in rows(zf, "calendar.txt"):
            cal[r["service_id"]] = (
                d(r["start_date"]),
                d(r["end_date"]),
                [r[k] == "1" for k in DOW],
            )
    if "calendar_dates.txt" in names:
        for r in rows(zf, "calendar_dates.txt"):
            (add if r["exception_type"] == "1" else rem)[d(r["date"])].add(
                r["service_id"]
            )
    per_date = {}
    need = set()
    for day in dates:
        active = set(add.get(day, ()))
        for sid, (s, e, mask) in cal.items():
            if s <= day <= e and mask[day.weekday()]:
                active.add(sid)
        active -= rem.get(day, set())
        tt = [t for t in trips if t[0] in active]
        per_date[day] = tt
        need |= {t[2] for t in tt if t[2]}
    # shape lengths for the shapes actually used
    pts = defaultdict(list)
    feed_dist = {}
    has_dist = False
    if "shapes.txt" in names and need:
        for r in rows(zf, "shapes.txt"):
            sid = r["shape_id"]
            if sid in need:
                pts[sid].append(
                    (
                        int(r["shape_pt_sequence"]),
                        float(r["shape_pt_lat"]),
                        float(r["shape_pt_lon"]),
                    )
                )
                v = r.get("shape_dist_traveled")
                if v not in (None, ""):
                    has_dist = True
                    fv = float(v)
                    if fv > feed_dist.get(sid, 0.0):
                        feed_dist[sid] = fv
    length = {}
    for sid, p in pts.items():
        p.sort()
        length[sid] = sum(
            hav(p[i][1], p[i][2], p[i + 1][1], p[i + 1][2]) for i in range(len(p) - 1)
        )
    new = not os.path.exists(out_csv)
    with open(out_csv, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(COLS)
        for day in dates:
            tt = per_date[day]
            n = len(tt)
            r_act = {t[1] for t in tt}
            sn = {route[x][0] for x in r_act}
            with_shape = sum(1 for t in tt if t[2] in length)
            km_h = sum(length.get(t[2], 0.0) for t in tt)
            km_f = sum(feed_dist.get(t[2], 0.0) for t in tt) if has_dist else ""
            types = Counter(route[x][1] for x in r_act)
            row = [
                city,
                day.isoformat(),
                DOW[day.weekday()],
                len(route),
                len(r_act),
                len(sn),
                n,
                round(100.0 * with_shape / n, 2) if n else "",
                round(100.0 * sum(1 for t in tt if t[3]) / n, 2) if n else "",
                len({t[2] for t in tt if t[2]}),
                round(km_h, 1),
                round(km_f, 1) if km_f != "" else "",
                ";".join("%s:%d" % kv for kv in sorted(types.items())),
                "preliminary: trips x full shape length; not the File 1 value",
                FEEDS[city] + ("; " + PARIS_LIST if city.startswith("paris") else ""),
                "D: counted from the city's GTFS feed inside the perimeter; km is preliminary (every trip runs its whole shape)",
            ]
            w.writerow(row)
            print(row)
    if city == "helsinki":
        u = sorted({v[0] for v in route.values() if v[0].upper().endswith("U")})
        print("helsinki short names ending in U:", len(u), u[:20])
        ids = sorted(route)[:15]
        print("sample route_id -> short name:", [(i, route[i][0]) for i in ids])
        dup = Counter(v[0] for v in route.values())
        print(
            "short names used by more than one route_id:",
            sum(1 for k, c in dup.items() if c > 1),
        )
    if city == "berlin":
        print(
            "berlin BVG perimeter by route_type:", Counter(v[1] for v in route.values())
        )
        print(
            "route_type 3 short names:",
            sorted(v[0] for v in route.values() if v[1] == "3")[:40],
        )
    if has_dist and feed_dist:
        mx = max(feed_dist.values())
        print(
            "feed shape_dist_traveled max in used shapes:",
            mx,
            "(km if this is tens, m if thousands)",
        )


if __name__ == "__main__":
    main()
