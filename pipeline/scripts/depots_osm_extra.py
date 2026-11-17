"""Extra OpenStreetMap look-ups for the depot register (Overpass API, no key).

Usage:
    python -I depots_osm_extra.py OUT_DIR

1. Site footprint of the Sanchinarro depot (missing from the first run) and candidate land
   for the planned Las Tablas depot.
2. Power substations mapped within 4 km of each depot (name, operator, voltage).
   OSM substation tags are volunteer data: used only to cross-check which distributor
   is present near each depot, never as capacity evidence.
Raw answers are saved in OUT_DIR. Nothing downloaded is executed.
"""

import json
import math
import os
import sys
import time

import requests

UA = {"User-Agent": "depot-geocode-research/1.0 (academic use)"}
ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

# Seeds: OSM depot polygon centres found in the first run; Sanchinarro = OSM building
# "EMT - Cocheras de Sanchinarro"; Las Tablas = rough point on the M-603 north of Las Tablas.
DEPOTS = {
    "Carabanchel": (40.371920, -3.724516),
    "Fuencarral": (40.479401, -3.682288),
    "La_Elipa": (40.420265, -3.649686),
    "Entrevias": (40.374508, -3.676009),
    "Sanchinarro": (40.483769, -3.646270),
    "Las_Tablas": (40.5150, -3.6700),
}

SITE = """
[out:json][timeout:40];
(
  nwr(around:{r},{lat},{lon})["amenity"="bus_depot"];
  nwr(around:{r},{lat},{lon})["landuse"="depot"];
  nwr(around:{r},{lat},{lon})["industrial"~"depot"];
  nwr(around:{r},{lat},{lon})["name"~"EMT|Cochera|Centro de Operaciones|Artiller",i];
  way(around:{r},{lat},{lon})["ref"="M-603"];
  nwr(around:{r},{lat},{lon})["landuse"~"construction|military|brownfield"];
);
out center bb tags;
"""

POWER = """
[out:json][timeout:40];
(
  nwr(around:4000,{lat},{lon})["power"="substation"];
);
out center bb tags;
"""


def ask(query):
    for url in ENDPOINTS:
        try:
            r = requests.post(url, data={"data": query}, headers=UA, timeout=90)
            if r.status_code == 200:
                return r.json(), url
            print("   ", url, "->", r.status_code)
        except Exception as e:
            print("   ", url, "->", type(e).__name__)
        time.sleep(2)
    return None, None


def km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 2 * 6371.0088 * math.asin(math.sqrt(a))


def centre(el):
    c = el.get("center") or {"lat": el.get("lat"), "lon": el.get("lon")}
    b = el.get("bounds") or {}
    if b and not c.get("lat"):
        c = {
            "lat": (b["minlat"] + b["maxlat"]) / 2,
            "lon": (b["minlon"] + b["maxlon"]) / 2,
        }
    return c, b


def main():
    out_dir = sys.argv[1]
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    os.makedirs(out_dir, exist_ok=True)
    for depot, r in (("Sanchinarro", 600), ("Las_Tablas", 1500)):
        lat, lon = DEPOTS[depot]
        data, url = ask(SITE.format(lat=lat, lon=lon, r=r))
        print("== site", depot, "| endpoint:", url)
        if data is None:
            continue
        with open(
            os.path.join(out_dir, "overpass_site2_%s.json" % depot),
            "w",
            encoding="utf-8",
        ) as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        for el in data.get("elements", []):
            t = el.get("tags", {})
            c, b = centre(el)
            if t.get("type") == "route" or "route" in t:
                continue
            size = ""
            if b:
                h = (b["maxlat"] - b["minlat"]) * 111320.0
                w = (
                    (b["maxlon"] - b["minlon"])
                    * 111320.0
                    * math.cos(math.radians(b["minlat"]))
                )
                size = "%dx%d m" % (round(w), round(h))
            keep = {
                k: v
                for k, v in t.items()
                if k
                in (
                    "name",
                    "operator",
                    "amenity",
                    "landuse",
                    "industrial",
                    "building",
                    "ref",
                    "highway",
                    "military",
                    "construction",
                    "description",
                )
            }
            print(
                "   %s/%s | %.6f, %.6f | %s | %s"
                % (
                    el["type"],
                    el["id"],
                    c.get("lat") or 0,
                    c.get("lon") or 0,
                    size,
                    keep,
                )
            )
        time.sleep(3)
    for depot, (lat, lon) in DEPOTS.items():
        data, url = ask(POWER.format(lat=lat, lon=lon))
        print("== substations within 4 km of", depot, "| endpoint:", url)
        if data is None:
            continue
        with open(
            os.path.join(out_dir, "overpass_power_%s.json" % depot),
            "w",
            encoding="utf-8",
        ) as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        rows = []
        for el in data.get("elements", []):
            t = el.get("tags", {})
            c, _ = centre(el)
            if not c.get("lat"):
                continue
            if t.get("substation") in ("minor_distribution",) and not t.get("name"):
                continue
            rows.append((km(lat, lon, c["lat"], c["lon"]), el, t, c))
        rows.sort(key=lambda x: x[0])
        for d, el, t, c in rows[:25]:
            print(
                "   %.2f km | %s/%s | %.6f, %.6f | name=%s | operator=%s | voltage=%s | substation=%s"
                % (
                    d,
                    el["type"],
                    el["id"],
                    c["lat"],
                    c["lon"],
                    t.get("name"),
                    t.get("operator"),
                    t.get("voltage"),
                    t.get("substation"),
                )
            )
        time.sleep(3)


if __name__ == "__main__":
    main()
