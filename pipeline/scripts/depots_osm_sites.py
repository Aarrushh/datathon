"""Find the mapped footprint of each EMT depot in OpenStreetMap (Overpass API).

Usage:
    python -I depots_osm_sites.py OUT_DIR

For each depot it searches 700 m around a seed point (the map link on EMT's own facilities page)
for features that look like a bus depot, and saves the raw answer. Prints centre and bounding box.
"""

import json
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

# Seed points: map-view centres in the "Ver en Google" links of EMT's Principales cifras page.
SEEDS = {
    "Carabanchel": (40.3714373, -3.7284428),
    "Fuencarral": (40.4778503, -3.6844606),
    "La Elipa": (40.4206425, -3.6508343),
    "Entrevias": (40.3737054, -3.6793263),
    "Sanchinarro": (40.4834317, -3.6505758),
}

TEMPLATE = """
[out:json][timeout:40];
(
  nwr(around:700,{lat},{lon})["amenity"="bus_depot"];
  nwr(around:700,{lat},{lon})["landuse"="depot"];
  nwr(around:700,{lat},{lon})["industrial"~"depot"];
  nwr(around:700,{lat},{lon})["name"~"EMT|Cochera|Centro de Operaciones",i];
  nwr(around:700,{lat},{lon})["operator"~"EMT|Empresa Municipal de Transportes",i];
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


def main():
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    for depot, (lat, lon) in SEEDS.items():
        data, url = ask(TEMPLATE.format(lat=lat, lon=lon))
        print("==", depot, "| endpoint:", url)
        if data is None:
            continue
        with open(
            os.path.join(out_dir, "overpass_site_%s.json" % depot.replace(" ", "_")),
            "w",
            encoding="utf-8",
        ) as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        for el in data.get("elements", []):
            t = el.get("tags", {})
            c = el.get("center") or {"lat": el.get("lat"), "lon": el.get("lon")}
            b = el.get("bounds", {})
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
                    "addr:street",
                    "addr:housenumber",
                    "highway",
                    "public_transport",
                    "disused",
                    "construction",
                )
            }
            print(
                "   %s/%s | centre %.6f, %.6f | bbox %s | %s"
                % (
                    el["type"],
                    el["id"],
                    c.get("lat") or 0,
                    c.get("lon") or 0,
                    (
                        "%.5f,%.5f..%.5f,%.5f"
                        % (b["minlat"], b["minlon"], b["maxlat"], b["maxlon"])
                    )
                    if b
                    else "-",
                    keep,
                )
            )
        time.sleep(3)


if __name__ == "__main__":
    main()
