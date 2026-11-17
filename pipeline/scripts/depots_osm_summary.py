"""Print a compact summary of the saved Overpass answers for the depot sites.

Usage:
    python -I depots_osm_summary.py GEOCODE_DIR

Reads overpass_site_*.json (raw OpenStreetMap answers, data only) and prints one line per
feature: type/id, centre, bounding box, size in metres, and the identifying tags.
"""

import glob
import json
import math
import os
import sys

KEEP = (
    "name",
    "operator",
    "amenity",
    "landuse",
    "industrial",
    "building",
    "addr:street",
    "addr:housenumber",
    "highway",
    "public_transport",
    "disused",
    "construction",
    "power",
    "substation",
    "voltage",
    "description",
    "old_name",
    "note",
)


def main():
    d = sys.argv[1]
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for path in sorted(glob.glob(os.path.join(d, "overpass_site_*.json"))):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        print(
            "==", os.path.basename(path), "| elements:", len(data.get("elements", []))
        )
        for el in data.get("elements", []):
            t = el.get("tags", {})
            c = el.get("center") or {"lat": el.get("lat"), "lon": el.get("lon")}
            b = el.get("bounds") or {}
            size = ""
            if b and not c.get("lat"):
                c = {
                    "lat": (b["minlat"] + b["maxlat"]) / 2,
                    "lon": (b["minlon"] + b["maxlon"]) / 2,
                }
            if b:
                h = (b["maxlat"] - b["minlat"]) * 111320.0
                w = (
                    (b["maxlon"] - b["minlon"])
                    * 111320.0
                    * math.cos(math.radians(b["minlat"]))
                )
                size = "%dx%d m" % (round(w), round(h))
                if w < 60 and h < 60:
                    continue  # skip small features (bus stops, kiosks)
            elif el["type"] == "node":
                if not any(
                    k in t for k in ("amenity", "landuse", "industrial", "power")
                ):
                    continue
            keep = {k: v for k, v in t.items() if k in KEEP}
            print(
                "  %s/%s | %.6f, %.6f | %s | %s"
                % (
                    el["type"],
                    el["id"],
                    c.get("lat") or 0,
                    c.get("lon") or 0,
                    size,
                    keep,
                )
            )


if __name__ == "__main__":
    main()
