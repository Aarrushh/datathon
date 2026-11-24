"""The map under the story page: streets, water, parks and buildings of Madrid from OpenStreetMap.

Usage (from the project root):
    pipeline/.venv/Scripts/python.exe pipeline/evidence/map/osm_basemap.py

Downloads, once, through `fetch` (decision D-052), into pipeline/evidence/data_raw/osm/ :
    osm_streets_1..4.json      the main streets inside the box of EMT's network, in four quarters
    osm_green_water_1..4.json  parks, woods, the river and other water, in the same quarters
    osm_buildings.json         building outlines along one line and around the depots
and writes one row per file in pipeline/evidence/data_raw/SOURCES.csv.

Then writes pipeline/evidence/tables/madrid_basemap.json: the same shapes, thinned, as lists of
longitude and latitude. The story page builds this file in, so it opens offline.

The map carries no number of the plan. Data (c) OpenStreetMap contributors, Open Database Licence.
"""

from __future__ import annotations

import csv
import io
import json
import sys
import urllib.parse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from pipeline.common.fetch import fetch  # noqa: E402

RAW = ROOT / "pipeline" / "evidence" / "data_raw"
OSM = RAW / "osm"
TABLES = ROOT / "pipeline" / "evidence" / "tables"
SOURCES = RAW / "SOURCES.csv"
APIS = [
    "https://overpass-api.de/api/interpreter?data=",
    "https://overpass.kumi.systems/api/interpreter?data=",
    "https://overpass.private.coffee/api/interpreter?data=",
]
# the Overpass API refuses a browser's page request; it is asked as a plain data client
ASK_AS = {"User-Agent": "transit-basemap-script/1.0", "Accept": "application/json"}
LANDING = "https://www.openstreetmap.org/copyright"
LICENCE = (
    "(c) OpenStreetMap contributors, Open Database Licence (ODbL) 1.0; credit required"
)

# what is asked for: the box of EMT's network, the line the page opens on, the band around it
BOX = (40.32, -3.86, 40.55, -3.53)  # south, west, north, east
LINE_ROUTE_ID = "130"
BAND_M = 260
DEPOT_M = 500
STREETS = ["motorway", "trunk", "primary", "secondary", "tertiary"]
THIN_DEG = 0.00004  # about 4 m: points closer to the line than this are dropped


def thin(points, tol):
    """Douglas-Peucker on longitude and latitude."""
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
            if d2 == 0:
                d = ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / d2))
                d = ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** 0.5
            if d > dist:
                far, dist = i, d
        if dist > tol and far > 0:
            keep[far] = True
            stack.append((a, far))
            stack.append((far, b))
    return [p for p, k in zip(points, keep) if k]


def line_points():
    """The path of one direction of the line, from EMT's timetable feed."""
    with zipfile.ZipFile(RAW / "emt_gtfs" / "gtfs_emt.zip") as feed:
        trips = csv.DictReader(io.TextIOWrapper(feed.open("trips.txt"), "utf-8-sig"))
        shape_ids = sorted(
            {t["shape_id"] for t in trips if t["route_id"].strip() == LINE_ROUTE_ID}
        )
        if not shape_ids:
            sys.exit(f"no shape for route {LINE_ROUTE_ID} in the timetable feed")
        rows = csv.DictReader(io.TextIOWrapper(feed.open("shapes.txt"), "utf-8-sig"))
        points = [
            (
                int(r["shape_pt_sequence"]),
                float(r["shape_pt_lon"]),
                float(r["shape_pt_lat"]),
            )
            for r in rows
            if r["shape_id"] == shape_ids[0]
        ]
    return [(lon, lat) for _, lon, lat in sorted(points)]


def depot_points():
    with open(TABLES / "depots.csv", encoding="utf-8", newline="") as handle:
        return [
            (float(r["longitude"]), float(r["latitude"]))
            for r in csv.DictReader(handle)
            if r["latitude"] and r["longitude"]
        ]


def tiles():
    """The box in four quarters: the public servers time out on the whole city at once."""
    south, west, north, east = BOX
    mid_lat, mid_lon = (south + north) / 2, (west + east) / 2
    return [
        (south, west, mid_lat, mid_lon),
        (south, mid_lon, mid_lat, east),
        (mid_lat, west, north, mid_lon),
        (mid_lat, mid_lon, north, east),
    ]


def queries():
    path = thin(line_points(), 0.0004)
    along = ",".join(f"{lat:.5f},{lon:.5f}" for lon, lat in path)
    depots = "".join(
        f'way["building"](around:{DEPOT_M},{lat:.5f},{lon:.5f});'
        for lon, lat in depot_points()
    )
    asked = {}
    for n, tile in enumerate(tiles(), start=1):
        box = ",".join(str(v) for v in tile)
        asked[f"osm_streets_{n}.json"] = (
            f"main streets, quarter {n} of 4",
            f'[out:json][timeout:120];way["highway"~"^({"|".join(STREETS)})$"]({box});out geom;',
        )
        asked[f"osm_green_water_{n}.json"] = (
            f"parks, woods and water, quarter {n} of 4",
            "[out:json][timeout:120];("
            f'way["leisure"="park"]({box});relation["leisure"="park"]({box});'
            f'way["landuse"="forest"]({box});way["natural"="wood"]({box});'
            f'way["natural"="water"]({box});way["waterway"="river"]({box});'
            ");out geom;",
        )
    asked["osm_buildings.json"] = (
        f"building outlines within {BAND_M} m of line {LINE_ROUTE_ID} and {DEPOT_M} m of the depots",
        f'[out:json][timeout:120];(way["building"](around:{BAND_M},{along});{depots});out geom;',
    )
    return asked


def elements(raw, prefix):
    """The elements of every raw file of one layer, each once (a street can cross two quarters)."""
    seen, out = set(), []
    for name, data in raw.items():
        if not name.startswith(prefix):
            continue
        for e in data["elements"]:
            if (e["type"], e["id"]) not in seen:
                seen.add((e["type"], e["id"]))
                out.append(e)
    return out


def record(rows):
    """One row per raw file in SOURCES.csv, replacing an older row of the same id."""
    with open(SOURCES, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames
        kept = [
            r for r in reader if r["source_id"] not in {x["source_id"] for x in rows}
        ]
    with open(SOURCES, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(kept + rows)


def ring(element):
    return [
        (round(p["lon"], 5), round(p["lat"], 5)) for p in element.get("geometry", [])
    ]


def flat(points):
    return [v for p in points for v in p]


def main():
    source_rows, raw = [], {}
    for i, (name, (what, query)) in enumerate(queries().items()):
        got = None
        for api in APIS:  # the public servers are often busy: the next one is asked
            url = api + urllib.parse.quote(query)
            try:
                got = fetch(url, OSM / name, headers=ASK_AS, timeout=150)
                break
            except RuntimeError as busy:
                print(f"not from {api}: {str(busy)[-80:]}")
        if got is None:
            sys.exit(f"no Overpass server answered for {name}; run again later")
        raw[name] = json.loads((OSM / name).read_text(encoding="utf-8"))
        stamp = raw[name].get("osm3s", {}).get("timestamp_osm_base", "")
        source_rows.append(
            {
                "source_id": f"OSM{i + 1:02d}",
                "name": f"OpenStreetMap, Madrid: {what}",
                "landing_url": LANDING,
                "file_url": url,
                "local_path": f"pipeline/evidence/data_raw/osm/{name}",
                "bytes": got["bytes"],
                "sha256": got["sha256"],
                "downloaded_utc": got["accessed_utc"] or stamp,
                "period_covered": f"OpenStreetMap as of {stamp}",
                "licence_note": LICENCE,
                "notes": "Overpass API query in file_url; drawn under the story page only, no value of the plan read from it (D-052)",
            }
        )
    record(source_rows)

    streets = [
        {"k": STREETS.index(e["tags"]["highway"]), "p": flat(thin(ring(e), THIN_DEG))}
        for e in elements(raw, "osm_streets")
        if e["type"] == "way" and len(e.get("geometry", [])) > 1
    ]
    green, water, rivers = [], [], []
    for e in elements(raw, "osm_green_water"):
        tags = e.get("tags", {})
        if e["type"] == "relation":
            for member in e.get("members", []):
                if (
                    member.get("role") == "outer"
                    and len(member.get("geometry", [])) > 3
                ):
                    green.append(flat(thin(ring(member), THIN_DEG * 2)))
            continue
        points = thin(ring(e), THIN_DEG * 2)
        if len(points) < 2:
            continue
        if tags.get("waterway") == "river":
            rivers.append(flat(points))
        elif tags.get("natural") == "water":
            water.append(flat(points))
        elif len(points) > 3:
            green.append(flat(points))
    buildings = []
    for e in raw["osm_buildings.json"]["elements"]:
        points = thin(ring(e), THIN_DEG / 2)
        if len(points) < 4:
            continue
        levels = e.get("tags", {}).get("building:levels", "")
        buildings.append(
            {
                "l": int(float(levels)) if levels.replace(".", "", 1).isdigit() else 0,
                "p": flat(points),
            }
        )
    basemap = {
        "source": "OpenStreetMap, through the Overpass API",
        "credit": "(c) OpenStreetMap contributors",
        "licence": LICENCE,
        "raw_copies": [r["local_path"] for r in source_rows],
        "street_classes": STREETS,
        "streets": streets,
        "green": green,
        "water": water,
        "rivers": rivers,
        "buildings": buildings,
    }
    out = TABLES / "madrid_basemap.json"
    out.write_text(json.dumps(basemap, separators=(",", ":")), encoding="utf-8")
    print(
        f"saved {out.relative_to(ROOT).as_posix()}: {len(streets)} streets, {len(green)} green areas, "
        f"{len(water)} waters, {len(rivers)} river lines, {len(buildings)} buildings"
    )


if __name__ == "__main__":
    main()
