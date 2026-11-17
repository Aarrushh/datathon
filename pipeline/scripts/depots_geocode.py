"""Geocode the EMT depot addresses against OpenStreetMap (Nominatim + Overpass).

Usage:
    python -I depots_geocode.py OUT_DIR

Saves every raw response in OUT_DIR. Prints candidates so a person can pick the right one.
No account or key is used. One request per second, generic User-Agent.
"""

import json
import os
import sys
import time

import requests

UA = {
    "User-Agent": "depot-geocode-research/1.0 (academic use)",
    "Accept-Language": "es",
}

QUERIES = {
    "Carabanchel": [
        "Calle Ventura Díaz Bernardo, 28054 Madrid, España",
        "Centro de Operaciones EMT Carabanchel, Madrid",
        "Avenida de los Poblados con Calle Ventura Díaz Bernardo, Madrid",
    ],
    "Fuencarral": [
        "Calle de Mauricio Legendre 42, 28046 Madrid, España",
        "Calle de Mauricio Legendre 38, 28046 Madrid, España",
        "Centro de Operaciones EMT Fuencarral, Madrid",
    ],
    "La Elipa": [
        "Avenida de las Trece Rosas 3, 28017 Madrid, España",
        "Avenida de las Trece Rosas, 28017 Madrid, España",
        "Centro de Operaciones EMT La Elipa, Madrid",
    ],
    "Entrevías": [
        "Avenida de Santa Catalina 11, 28053 Madrid, España",
        "Centro de Operaciones EMT Entrevías, Madrid",
    ],
    "Sanchinarro": [
        "Avenida de Niceto Alcalá Zamora 4, 28050 Madrid, España",
        "Centro de Operaciones EMT Sanchinarro, Madrid",
    ],
    "Las Tablas": [
        "Carretera de Fuencarral a Alcobendas M-603, Las Tablas, Madrid",
        "Escuela de Aplicación y Tiro de Artillería, Fuencarral, Madrid",
    ],
}

OVERPASS = """
[out:json][timeout:60];
area["name"="Madrid"]["admin_level"="8"]->.a;
(
  nwr["amenity"="bus_depot"](area.a);
  nwr["landuse"="depot"](area.a);
  nwr["industrial"="bus_depot"](area.a);
  nwr["name"~"EMT",i]["landuse"](area.a);
  nwr["operator"~"EMT|Empresa Municipal de Transportes",i]["building"](area.a);
  nwr["name"~"Centro de Operaciones",i](area.a);
  nwr["name"~"Cocheras",i](area.a);
);
out center tags;
"""


def main():
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    for depot, queries in QUERIES.items():
        for k, q in enumerate(queries):
            try:
                r = requests.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={
                        "q": q,
                        "format": "jsonv2",
                        "addressdetails": 1,
                        "limit": 5,
                        "countrycodes": "es",
                    },
                    headers=UA,
                    timeout=60,
                )
                data = r.json() if r.status_code == 200 else []
            except Exception as e:
                print(depot, "| query failed:", type(e).__name__)
                data = []
            name = "nominatim_%s_%d.json" % (
                depot.replace(" ", "_").replace("í", "i"),
                k,
            )
            with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
                json.dump(
                    {"query": q, "results": data}, f, ensure_ascii=False, indent=1
                )
            print("==", depot, "|", q)
            for d in data:
                a = d.get("address", {})
                print(
                    "   %.6f, %.6f | %s/%s | %s | cp %s | %s | %s"
                    % (
                        float(d["lat"]),
                        float(d["lon"]),
                        d.get("category"),
                        d.get("type"),
                        d.get("display_name", "")[:110],
                        a.get("postcode"),
                        a.get("quarter") or a.get("suburb"),
                        a.get("city_district") or a.get("city"),
                    )
                )
            time.sleep(1.2)
    for url in (
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
    ):
        try:
            r = requests.post(url, data={"data": OVERPASS}, headers=UA, timeout=120)
            if r.status_code != 200:
                print("overpass", url, r.status_code)
                continue
            data = r.json()
            with open(
                os.path.join(out_dir, "overpass_bus_depots_madrid.json"),
                "w",
                encoding="utf-8",
            ) as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            print("== Overpass elements:", len(data.get("elements", [])))
            for el in data.get("elements", []):
                c = el.get("center") or {"lat": el.get("lat"), "lon": el.get("lon")}
                t = el.get("tags", {})
                print(
                    "   %s/%s | %.6f, %.6f | name=%s | operator=%s | landuse=%s amenity=%s"
                    % (
                        el["type"],
                        el["id"],
                        c["lat"],
                        c["lon"],
                        t.get("name"),
                        t.get("operator"),
                        t.get("landuse"),
                        t.get("amenity"),
                    )
                )
            break
        except Exception as e:
            print("overpass failed", url, type(e).__name__)


if __name__ == "__main__":
    main()
