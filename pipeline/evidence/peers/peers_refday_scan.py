"""Count scheduled trips and active routes per service date in a peer GTFS feed.
Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_refday_scan.py CITY ZIP_PATH OUT_CSV [MAX_DAYS]

Output grain: city, date, weekday, agency_id, agency_name, route_type -> n_trips, n_routes.
Used to pick a reference Tuesday/Wednesday and to document the perimeter filter.
The zip is read as data only. stop_times is not read (no km here: that is M17 in NB3).
"""

import csv
import datetime as dt
import io
import os
import sys
import zipfile
from collections import defaultdict

csv.field_size_limit(10**9)
DOW = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
TAG = "D: counted from the city's GTFS feed"


def open_text(zf, name):
    return io.TextIOWrapper(zf.open(name), encoding="utf-8-sig", newline="")


def d(s):
    return dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))


def main():
    city, path, out_csv = sys.argv[1], sys.argv[2], sys.argv[3]
    max_days = int(sys.argv[4]) if len(sys.argv) > 4 else 75
    raw_file = os.path.relpath(os.path.abspath(path), ROOT).replace("\\", "/")
    zf = zipfile.ZipFile(path)
    names = set(zf.namelist())

    agency = {}
    with open_text(zf, "agency.txt") as f:
        for r in csv.DictReader(f):
            agency[r.get("agency_id", "")] = r.get("agency_name", "")
    route = {}
    with open_text(zf, "routes.txt") as f:
        for r in csv.DictReader(f):
            route[r["route_id"]] = (r.get("agency_id", ""), r.get("route_type", ""))

    # service -> list of (route_id) trip counts
    svc_route_trips = defaultdict(lambda: defaultdict(int))
    with open_text(zf, "trips.txt") as f:
        for r in csv.DictReader(f):
            svc_route_trips[r["service_id"]][r["route_id"]] += 1

    cal = {}
    lo, hi = None, None
    if "calendar.txt" in names:
        with open_text(zf, "calendar.txt") as f:
            for r in csv.DictReader(f):
                s, e = d(r["start_date"]), d(r["end_date"])
                cal[r["service_id"]] = (s, e, [r[k] == "1" for k in DOW])
                lo = s if lo is None or s < lo else lo
                hi = e if hi is None or e > hi else hi
    add = defaultdict(set)
    rem = defaultdict(set)
    if "calendar_dates.txt" in names:
        with open_text(zf, "calendar_dates.txt") as f:
            for r in csv.DictReader(f):
                day = d(r["date"])
                if r["exception_type"] == "1":
                    add[day].add(r["service_id"])
                else:
                    rem[day].add(r["service_id"])
                lo = day if lo is None or day < lo else lo
                hi = day if hi is None or day > hi else hi

    end = min(hi, lo + dt.timedelta(days=max_days))
    rows = []
    day = lo
    while day <= end:
        active = set(add.get(day, ()))
        for sid, (s, e, mask) in cal.items():
            if s <= day <= e and mask[day.weekday()]:
                active.add(sid)
        active -= rem.get(day, set())
        trips = defaultdict(int)
        routes = defaultdict(set)
        for sid in active:
            for rid, n in svc_route_trips.get(sid, {}).items():
                key = route.get(rid, ("?", "?"))
                trips[key] += n
                routes[key].add(rid)
        for key in sorted(trips):
            rows.append(
                [
                    city,
                    day.isoformat(),
                    DOW[day.weekday()],
                    key[0],
                    agency.get(key[0], ""),
                    key[1],
                    trips[key],
                    len(routes[key]),
                    raw_file,
                    TAG,
                ]
            )
        day += dt.timedelta(days=1)

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "city",
                "date",
                "weekday",
                "agency_id",
                "agency_name",
                "route_type",
                "n_trips",
                "n_routes",
                "raw_file",
                "class",
            ]
        )
        w.writerows(rows)
    print(city, "dates", lo, "to", end, "(feed end", hi, ") rows", len(rows))


if __name__ == "__main__":
    main()
