"""Trips and active lines per service date INSIDE the mandated perimeter of each peer feed.
Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_refday_candidates.py OUT_CSV

Perimeter filters (documented in pipeline/evidence/tables/peer_feed_notes.md):
    helsinki : every route with route_type 700-799 (HSL uses 701, 702, 704)
    berlin   : agency_id 796 (Berliner Verkehrsbetriebe) and route_type 700 or 3
    brussels : route_type 3 (single agency STIB/MIVB)
    paris    : route_id listed in pipeline/evidence/tables/peer_paris_ratp_lines_20251231.csv
               paris_A = rows with perimeter_variant A_epic_ratp (RATP itself on 31 Dec 2025)
               paris_B = A plus the two RATP Cap lots that started on 1 Nov 2025
Zips are read as data only. stop_times is not read: km is M17 in NB3.
"""

import csv
import datetime as dt
import io
import sys
import zipfile
from collections import defaultdict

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


def rows(zf, name):
    with io.TextIOWrapper(zf.open(name), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            yield r


def d(s):
    return dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))


def in_perimeter(city, r, paris_ids):
    t = r.get("route_type", "")
    if city == "helsinki":
        return t.isdigit() and 700 <= int(t) <= 799
    if city == "berlin":
        return r.get("agency_id") == "796" and t in ("700", "3")
    if city == "brussels":
        return t == "3"
    if city.startswith("paris"):
        return r["route_id"] in paris_ids[city]
    return False


def main():
    out_csv = sys.argv[1]
    with open(PARIS_LIST, encoding="utf-8") as f:
        plist = list(csv.DictReader(f))
    paris_ids = {
        "paris_A": {
            r["route_id"] for r in plist if r["perimeter_variant"] == "A_epic_ratp"
        },
        "paris_B": {r["route_id"] for r in plist},
    }
    out = []
    for city, path in FEEDS.items():
        zf = zipfile.ZipFile(path)
        names = set(zf.namelist())
        keep = {
            r["route_id"]
            for r in rows(zf, "routes.txt")
            if in_perimeter(city, r, paris_ids)
        }
        svc = defaultdict(lambda: defaultdict(int))
        for r in rows(zf, "trips.txt"):
            if r["route_id"] in keep:
                svc[r["service_id"]][r["route_id"]] += 1
        cal, add, rem = {}, defaultdict(set), defaultdict(set)
        lo = hi = None
        if "calendar.txt" in names:
            for r in rows(zf, "calendar.txt"):
                s, e = d(r["start_date"]), d(r["end_date"])
                cal[r["service_id"]] = (s, e, [r[k] == "1" for k in DOW])
                lo = s if lo is None or s < lo else lo
                hi = e if hi is None or e > hi else hi
        if "calendar_dates.txt" in names:
            for r in rows(zf, "calendar_dates.txt"):
                day = d(r["date"])
                (add if r["exception_type"] == "1" else rem)[day].add(r["service_id"])
                lo = day if lo is None or day < lo else lo
                hi = day if hi is None or day > hi else hi
        end = min(hi, dt.date(2026, 12, 20))
        day = lo
        while day <= end:
            active = set(add.get(day, ()))
            for sid, (s, e, mask) in cal.items():
                if s <= day <= e and mask[day.weekday()]:
                    active.add(sid)
            active -= rem.get(day, set())
            n_trips, lines = 0, set()
            for sid in active:
                for rid, n in svc.get(sid, {}).items():
                    n_trips += n
                    lines.add(rid)
            out.append(
                [
                    city,
                    day.isoformat(),
                    DOW[day.weekday()],
                    len(keep),
                    len(lines),
                    n_trips,
                    path + ("; " + PARIS_LIST if city.startswith("paris") else ""),
                    "D: counted from the city's GTFS feed inside the perimeter",
                ]
            )
            day += dt.timedelta(days=1)
        print(
            city,
            "routes in perimeter (all dates):",
            len(keep),
            "| feed dates",
            lo,
            "to",
            hi,
        )
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "city",
                "date",
                "weekday",
                "perimeter_routes_in_feed",
                "n_lines_active",
                "n_trips",
                "raw_file",
                "class",
            ]
        )
        w.writerows(out)
    for r in out:
        if r[2] in ("tuesday", "wednesday", "thursday") and r[1] <= "2026-12-10":
            print(*r)


if __name__ == "__main__":
    main()
