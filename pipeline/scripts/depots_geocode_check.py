"""Sanity-check depot coordinates with Nominatim (OpenStreetMap), no key.

Usage:
    python -I depots_geocode_check.py OUT_DIR [lat,lon,label ...]

1. Reverse-geocodes each candidate point (built-in list plus any given on the command line)
   and prints road, quarter, district, municipality and postcode.
2. Runs a few free-text searches to locate the planned Las Tablas site and the Sanchinarro site.
Raw answers are saved in OUT_DIR. One request per 1.2 s. Nothing downloaded is executed.
"""
import json
import os
import sys
import time

import requests

UA = {"User-Agent": "depot-geocode-research/1.0 (academic use)", "Accept-Language": "es"}

POINTS = [
    (40.371920, -3.724516, "Carabanchel_osm_polygon"),
    (40.479401, -3.682288, "Fuencarral_osm_polygon"),
    (40.420265, -3.649686, "La_Elipa_osm_polygon"),
    (40.374508, -3.676009, "Entrevias_osm_polygon"),
    (40.483769, -3.646270, "Sanchinarro_osm_building"),
]

SEARCHES = [
    "Cocheras EMT Sanchinarro, Madrid",
    "EMT Sanchinarro, Madrid",
    "Escuela de Aplicación y Tiro de Artillería, Madrid",
    "Academia de Artillería, Fuencarral, Madrid",
    "Acuartelamiento Fuencarral, Madrid",
    "Carretera de Fuencarral a Alcobendas, Madrid",
    "M-603, Fuencarral-El Pardo, Madrid",
    "Centro de Operaciones EMT Las Tablas",
]


def main():
    out_dir = sys.argv[1]
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    os.makedirs(out_dir, exist_ok=True)
    points = list(POINTS)
    for arg in sys.argv[2:]:
        la, lo, label = arg.split(",", 2)
        points.append((float(la), float(lo), label))
    for lat, lon, label in points:
        try:
            r = requests.get("https://nominatim.openstreetmap.org/reverse",
                             params={"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 17, "addressdetails": 1},
                             headers=UA, timeout=60)
            d = r.json() if r.status_code == 200 else {}
        except Exception as e:
            print(label, "failed", type(e).__name__)
            d = {}
        with open(os.path.join(out_dir, "nominatim_reverse_%s.json" % label), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        a = d.get("address", {})
        print("%s | %.6f, %.6f | road=%s | quarter=%s | district=%s | city=%s | cp=%s | name=%s" % (
            label, lat, lon, a.get("road"), a.get("quarter") or a.get("neighbourhood"),
            a.get("suburb") or a.get("city_district"), a.get("city") or a.get("town"), a.get("postcode"),
            d.get("name")))
        time.sleep(1.2)
    for k, q in enumerate(SEARCHES):
        try:
            r = requests.get("https://nominatim.openstreetmap.org/search",
                             params={"q": q, "format": "jsonv2", "addressdetails": 1, "limit": 5, "countrycodes": "es"},
                             headers=UA, timeout=60)
            data = r.json() if r.status_code == 200 else []
        except Exception as e:
            print(q, "failed", type(e).__name__)
            data = []
        with open(os.path.join(out_dir, "nominatim_search2_%d.json" % k), "w", encoding="utf-8") as f:
            json.dump({"query": q, "results": data}, f, ensure_ascii=False, indent=1)
        print("==", q)
        for d in data:
            a = d.get("address", {})
            bb = d.get("boundingbox", [])
            print("   %.6f, %.6f | %s/%s | %s | bbox %s | %s" % (
                float(d["lat"]), float(d["lon"]), d.get("category"), d.get("type"),
                d.get("display_name", "")[:120], ",".join(bb), a.get("suburb") or a.get("city_district")))
        time.sleep(1.2)


if __name__ == "__main__":
    main()
