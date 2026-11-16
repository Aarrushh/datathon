"""Inspect the peer-city GTFS zips (read only). Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/scripts/peers_feed_inspect.py CITY ZIP_PATH OUT_JSON

Reads the zip as data. Nothing in the zip is executed. Writes one JSON summary:
size, sha256, member list, feed_info, calendar range, agencies, route types,
shape and distance fields. Large tables (stop_times, shapes) are only sampled.
"""
import csv
import hashlib
import io
import json
import sys
import zipfile
from collections import Counter

csv.field_size_limit(10**9)


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def open_text(zf, name):
    return io.TextIOWrapper(zf.open(name), encoding="utf-8-sig", newline="")


def read_all(zf, name):
    with open_text(zf, name) as f:
        return list(csv.DictReader(f))


def head(zf, name, n):
    out = []
    with open_text(zf, name) as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames
        for i, row in enumerate(rd):
            if i >= n:
                break
            out.append(row)
    return cols, out


def main():
    city, path, out_json = sys.argv[1], sys.argv[2], sys.argv[3]
    res = {"city": city, "path": path}
    import os
    res["bytes"] = os.path.getsize(path)
    res["sha256"] = sha256_of(path)
    zf = zipfile.ZipFile(path)
    members = {i.filename: i.file_size for i in zf.infolist()}
    res["members_uncompressed_bytes"] = members
    names = set(members)

    if "feed_info.txt" in names:
        res["feed_info"] = read_all(zf, "feed_info.txt")
    else:
        res["feed_info"] = None

    # calendar range
    cal = {"calendar_rows": 0, "calendar_min_start": None, "calendar_max_end": None,
           "calendar_dates_rows": 0, "calendar_dates_min": None, "calendar_dates_max": None}
    if "calendar.txt" in names:
        with open_text(zf, "calendar.txt") as f:
            for r in csv.DictReader(f):
                cal["calendar_rows"] += 1
                s, e = r["start_date"], r["end_date"]
                if cal["calendar_min_start"] is None or s < cal["calendar_min_start"]:
                    cal["calendar_min_start"] = s
                if cal["calendar_max_end"] is None or e > cal["calendar_max_end"]:
                    cal["calendar_max_end"] = e
    if "calendar_dates.txt" in names:
        with open_text(zf, "calendar_dates.txt") as f:
            for r in csv.DictReader(f):
                cal["calendar_dates_rows"] += 1
                d = r["date"]
                if cal["calendar_dates_min"] is None or d < cal["calendar_dates_min"]:
                    cal["calendar_dates_min"] = d
                if cal["calendar_dates_max"] is None or d > cal["calendar_dates_max"]:
                    cal["calendar_dates_max"] = d
    res["calendar"] = cal

    # agencies
    agencies = read_all(zf, "agency.txt")
    res["agency_count"] = len(agencies)
    res["agency_columns"] = list(agencies[0].keys()) if agencies else []
    ag_name = {a.get("agency_id", ""): a.get("agency_name", "") for a in agencies}

    # routes
    routes = read_all(zf, "routes.txt")
    res["routes_columns"] = list(routes[0].keys()) if routes else []
    res["routes_rows"] = len(routes)
    res["route_type_counts"] = dict(Counter(r.get("route_type", "") for r in routes))
    by_ag = Counter((r.get("agency_id", ""), r.get("route_type", "")) for r in routes)
    res["routes_by_agency_and_type"] = [
        {"agency_id": a, "agency_name": ag_name.get(a, ""), "route_type": t, "routes": n}
        for (a, t), n in sorted(by_ag.items(), key=lambda kv: -kv[1])
    ]

    # trips
    trips_cols, _ = head(zf, "trips.txt", 1)
    res["trips_columns"] = trips_cols
    n_trips = 0
    n_shape = 0
    with open_text(zf, "trips.txt") as f:
        for r in csv.DictReader(f):
            n_trips += 1
            if r.get("shape_id"):
                n_shape += 1
    res["trips_rows"] = n_trips
    res["trips_with_shape_id"] = n_shape

    # shapes
    if "shapes.txt" in names:
        cols, rows = head(zf, "shapes.txt", 200000)
        res["shapes_columns"] = cols
        res["shapes_sample_rows"] = len(rows)
        if "shape_dist_traveled" in (cols or []):
            filled = [r["shape_dist_traveled"] for r in rows if r["shape_dist_traveled"] not in ("", None)]
            res["shapes_dist_filled_in_sample"] = len(filled)
            vals = [float(v) for v in filled]
            res["shapes_dist_sample_max"] = max(vals) if vals else None
        else:
            res["shapes_dist_filled_in_sample"] = 0
    else:
        res["shapes_columns"] = None

    # stop_times (sample only)
    cols, rows = head(zf, "stop_times.txt", 200000)
    res["stop_times_columns"] = cols
    if "shape_dist_traveled" in (cols or []):
        filled = [r["shape_dist_traveled"] for r in rows if r["shape_dist_traveled"] not in ("", None)]
        res["stop_times_dist_filled_in_sample"] = len(filled)
        vals = [float(v) for v in filled]
        res["stop_times_dist_sample_max"] = max(vals) if vals else None
    else:
        res["stop_times_dist_filled_in_sample"] = 0
    res["stop_times_sample_rows"] = len(rows)

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    # short console summary
    print(city, res["bytes"], res["sha256"])
    print("feed_info", res["feed_info"])
    print("calendar", cal)
    print("agencies", res["agency_count"], "routes", res["routes_rows"], "trips", n_trips, "with shape", n_shape)
    print("route_type_counts", res["route_type_counts"])
    print("shapes cols", res.get("shapes_columns"), "dist filled", res.get("shapes_dist_filled_in_sample"),
          "max", res.get("shapes_dist_sample_max"))
    print("stop_times cols", cols, "dist filled", res.get("stop_times_dist_filled_in_sample"),
          "max", res.get("stop_times_dist_sample_max"))
    print("routes cols", res["routes_columns"])
    print("trips cols", res["trips_columns"])
    print("members", members)


if __name__ == "__main__":
    main()
