"""Gate A check: depot coordinates vs OSM polygons (Nominatim), REE API live, MITECO file reachable,
saved Carta de Servicios text. Reads into memory only."""

import io, json, math, os, time
import pandas as pd
import requests

P = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
UA = {"User-Agent": "datathon-gate-check/1.0"}


def hav(a, b, c, d):
    r = 6371000
    p1, p2 = math.radians(a), math.radians(c)
    x = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(d - b) / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(x))


d = pd.read_csv(os.path.join(P, "evidence", "tables", "depots.csv"), dtype=str)
osm = {
    "Carabanchel": "R1519753",
    "Fuencarral": "W31719863",
    "La Elipa": "W48545911",
    "Entrev": "W28816296",
}
r = requests.get(
    "https://nominatim.openstreetmap.org/lookup",
    params={"osm_ids": ",".join(osm.values()), "format": "json"},
    headers=UA,
    timeout=60,
)
looked = {x["osm_type"][0].upper() + str(x["osm_id"]): x for x in r.json()}
print("lookup HTTP", r.status_code, "found", list(looked))
for _, row in d.iterrows():
    lat, lon = float(row.latitude), float(row.longitude)
    key = next((v for k, v in osm.items() if row.depot_name.startswith(k)), None)
    msg = ""
    if key and key in looked:
        x = looked[key]
        bb = [float(v) for v in x["boundingbox"]]
        inside = bb[0] <= lat <= bb[1] and bb[2] <= lon <= bb[3]
        msg = f"OSM '{x.get('display_name', '')[:70]}' centre dist {hav(lat, lon, float(x['lat']), float(x['lon'])):.0f} m, inside bbox={inside}"
    time.sleep(1.1)
    rv = requests.get(
        "https://nominatim.openstreetmap.org/reverse",
        params={"lat": lat, "lon": lon, "format": "json", "zoom": 18},
        headers=UA,
        timeout=60,
    ).json()
    print(
        f"{row.depot_name}: {lat},{lon} | {msg} | reverse: {rv.get('display_name', '')[:120]}"
    )

# REE live
u = "https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year"
j = requests.get(u, headers=UA, timeout=60)
print("REE live HTTP", j.status_code)
if j.ok:
    for inc in j.json()["included"]:
        if "MWh" in inc["attributes"]["title"]:
            print(
                "   REE live factor",
                inc["attributes"]["title"],
                inc["attributes"]["values"][0]["value"],
            )
# MITECO xlsx reachable (headers only)
mu = "https://www.miteco.gob.es/content/dam/miteco/es/cambio-climatico/temas/mitigacion-politicas-y-medidas/calculadora_hc_tcm30-485617.xlsx"
h = requests.head(
    mu, headers={"User-Agent": "Mozilla/5.0"}, timeout=60, allow_redirects=True
)
print(
    "MITECO HEAD",
    h.status_code,
    h.headers.get("content-length"),
    h.headers.get("last-modified"),
)
# Carta de Servicios saved copy
from pypdf import PdfReader

t = " ".join(
    p.extract_text() or ""
    for p in PdfReader(
        os.path.join(
            P,
            "evidence",
            "data_raw",
            "madrid_carta_servicios",
            "CS_TransporteUrbano_2026.pdf",
        )
    ).pages
)
import re

i = t.find("2210")
print(
    "Carta saved: '2210' found:",
    i >= 0,
    "|",
    re.sub(r"\s+", " ", t[max(0, i - 150) : i + 80]) if i >= 0 else "",
)
