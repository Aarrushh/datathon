"""The bus lines of the four peer cities, as shapes to draw on the story page (decision D-056).

Usage (from the project root):
    pipeline/.venv/Scripts/python.exe pipeline/evidence/map/peer_city_lines.py

Reads the timetable feeds already saved under pipeline/evidence/data_raw/peers/ (listed in
SOURCES_peers.csv); nothing is downloaded. For each city: one shape per bus route, kept when it
lies within KEEP_KM of the middle of the network, thinned, with the public line code of the
routes it draws (so the page can colour a line by its modelled conversion year, Q-188).

Writes pipeline/evidence/tables/peer_city_lines.json. The shapes are drawn only; no number of the
plan is read from them, and the page does not say which operator runs a line.
"""

from __future__ import annotations

import csv
import io
import json
import math
import statistics
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PEERS = ROOT / "pipeline" / "evidence" / "data_raw" / "peers"
OUT = ROOT / "pipeline" / "evidence" / "tables" / "peer_city_lines.json"
FEEDS = {
    "Helsinki": PEERS / "helsinki" / "hsl.zip",
    "Berlin": PEERS / "berlin" / "vbb_gtfs.zip",
    "Brussels": PEERS / "brussels" / "stib_gtfs.zip",
    "Paris": PEERS / "paris" / "IDFM-gtfs.zip",
}
KEEP_KM = 13  # shapes whose middle is further than this from the middle of the network are left out
MOST = 260  # shapes kept per city, the ones nearest the middle first
THIN_DEG = 0.0004  # about 40 m


def is_bus(route_type):
    return route_type == "3" or (route_type.isdigit() and 700 <= int(route_type) <= 799)


def rows(feed, name):
    return csv.DictReader(io.TextIOWrapper(feed.open(name), "utf-8-sig"))


def thin(points, tol):
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = points[a]
        bx, by = points[b]
        dx, dy = bx - ax, by - ay
        d2 = dx * dx + dy * dy
        far, dist = -1, 0.0
        for i in range(a + 1, b):
            px, py = points[i]
            t = (
                0.0
                if d2 == 0
                else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / d2))
            )
            d = math.hypot(px - ax - t * dx, py - ay - t * dy)
            if d > dist:
                far, dist = i, d
        if dist > tol and far > 0:
            keep[far] = True
            stack.append((a, far))
            stack.append((far, b))
    return [p for p, k in zip(points, keep) if k]


def city_lines(path):
    with zipfile.ZipFile(path) as feed:
        code = {
            r["route_id"]: (r.get("route_short_name") or "").strip() or r["route_id"]
            for r in rows(feed, "routes.txt")
            if is_bus(r["route_type"].strip())
        }
        buses = set(code)
        shape_of = {}
        for trip in rows(feed, "trips.txt"):
            if (
                trip["route_id"] in buses
                and trip.get("shape_id")
                and trip["route_id"] not in shape_of
            ):
                shape_of[trip["route_id"]] = trip["shape_id"]
        wanted = set(shape_of.values())
        points = {}
        for r in rows(feed, "shapes.txt"):
            if r["shape_id"] in wanted:
                points.setdefault(r["shape_id"], []).append(
                    (
                        int(r["shape_pt_sequence"]),
                        float(r["shape_pt_lon"]),
                        float(r["shape_pt_lat"]),
                    )
                )
    codes_of = {}
    for route, sid in shape_of.items():
        codes_of.setdefault(sid, []).append(code[route])
    shapes = [
        [(lon, lat) for _, lon, lat in sorted(p)] for p in points.values() if len(p) > 1
    ]
    shape_codes = {
        id(s): sorted(set(codes_of[sid]))
        for s, (sid, p) in zip(
            shapes, ((k, v) for k, v in points.items() if len(v) > 1)
        )
    }
    middles = [s[len(s) // 2] for s in shapes]
    centre = (
        statistics.median(m[0] for m in middles),
        statistics.median(m[1] for m in middles),
    )
    kx = math.cos(math.radians(centre[1])) * 111.32

    def km(point):
        return math.hypot((point[0] - centre[0]) * kx, (point[1] - centre[1]) * 110.54)

    near = sorted(
        (s for s in shapes if km(s[len(s) // 2]) <= KEEP_KM),
        key=lambda s: km(s[len(s) // 2]),
    )
    lines = [[round(v, 5) for p in thin(s, THIN_DEG) for v in p] for s in near[:MOST]]
    return {
        "centre": [round(centre[0], 5), round(centre[1], 5)],
        "bus_routes": len(buses),
        "lines": lines,
        # the public line code (route_short_name, else route_id) of the routes each shape draws, in
        # the order of "lines": the code peer_run_lines.csv and peer_line_years.csv use (Q-188)
        "line_codes": [shape_codes[id(s)] for s in near[:MOST]],
    }


def main():
    out = {
        "source": "the peer cities' timetable feeds in pipeline/evidence/data_raw/peers/ (SOURCES_peers.csv)"
    }
    for city, path in FEEDS.items():
        out[city] = city_lines(path)
        print(
            f"{city}: {out[city]['bus_routes']} bus routes in the feed, {len(out[city]['lines'])} shapes kept"
        )
    OUT.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"saved {OUT.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
