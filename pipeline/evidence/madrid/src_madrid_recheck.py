"""src-madrid: re-check the live portal against the saved snapshots (no data files are overwritten).

Run from the project root:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/madrid/src_madrid_recheck.py
For each EMT dataset it calls CKAN package_show and compares resource names, sizes and modification
times with the snapshot saved by src_madrid_download.py. For the two feed URLs and the REE annual
request it compares size / sha256 with the file on disk. Appends one record per run to
pipeline/evidence/data_raw/_recheck_log.json. Responses are parsed as JSON text only.
"""

import datetime as dt
import hashlib
import json
import os

import requests

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
RAW = os.path.join(ROOT, "pipeline", "evidence", "data_raw")
UA = {"User-Agent": "datathon-research-client/1.0"}
CKAN = "https://datos.emtmadrid.es/api/3/action/package_show?id="
PKG = [
    ("emt_gtfs", "ckan_package_gtfs-de-emtmadrid.json", "gtfs-de-emtmadrid"),
    (
        "emt_supply",
        "ckan_package_oferta-de-autobuses-diaria.json",
        "oferta-de-autobuses-diaria",
    ),
    (
        "emt_calendar",
        "ckan_package_calendario-de-operacion.json",
        "calendario-de-operacion-de-lineas-de-autobuses-de-emtmadrid",
    ),
    ("emt_lines", "ckan_package_lineas-emt.json", "lineas-emt"),
    (
        "emt_ridership",
        "ckan_package_demanda-diaria-viajeros-autobus.json",
        "demanda-diaria-viajeros-autobus",
    ),
    (
        "fleet",
        "ckan_package_historico-de-flota-de-autobuses.json",
        "historico-de-flota-de-autobuses",
    ),
]
REE_URL = "https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year"


def res_key(r):
    return (
        r.get("name"),
        r.get("size"),
        r.get("last_modified") or r.get("created"),
        r.get("url"),
    )


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    rec = {
        "checked_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "packages": {},
        "files": {},
    }
    for folder, fname, pid in PKG:
        with open(os.path.join(RAW, folder, fname), encoding="utf-8") as f:
            old = json.load(f)["result"]
        try:
            r = requests.get(CKAN + pid, headers=UA, timeout=60)
            new = r.json()["result"]
            o, n = (
                {res_key(x) for x in old["resources"]},
                {res_key(x) for x in new["resources"]},
            )
            rec["packages"][pid] = {
                "http": r.status_code,
                "metadata_modified_saved": old.get("metadata_modified"),
                "metadata_modified_live": new.get("metadata_modified"),
                "n_resources_saved": len(o),
                "n_resources_live": len(n),
                "resources_new_or_changed": [list(x) for x in sorted(n - o, key=str)],
                "resources_gone_or_changed": [list(x) for x in sorted(o - n, key=str)],
            }
        except Exception as e:
            rec["packages"][pid] = {"error": repr(e)[:300]}
    # feed at the notebook URL: headers only
    try:
        h = requests.head(
            "https://servicios.emtmadrid.es:8443/gtfs/transitemt.zip",
            headers=UA,
            timeout=60,
            allow_redirects=True,
        )
        rec["files"]["transitemt.zip"] = {
            "http": h.status_code,
            "content_length_live": h.headers.get("Content-Length"),
            "last_modified_live": h.headers.get("Last-Modified"),
            "etag": h.headers.get("ETag"),
            "bytes_on_disk": os.path.getsize(
                os.path.join(RAW, "emt_gtfs", "transitemt.zip")
            ),
        }
    except Exception as e:
        rec["files"]["transitemt.zip"] = {"error": repr(e)[:300]}
    # REE annual emissions: same body as saved?
    try:
        r = requests.get(REE_URL, headers=UA, timeout=120)
        with open(
            os.path.join(RAW, "ree", "ree_2025_emisiones_nacional_year.json"), "rb"
        ) as f:
            disk = f.read()
        live = r.json()
        fac = [
            it["attributes"]["values"][0]["value"]
            for it in live["included"]
            if it["type"] == "tCO2 eq./MWh"
        ]
        tot = [
            it["attributes"]["values"][0]["value"]
            for it in live["included"]
            if it["type"] == "Total tCO2 eq."
        ]
        rec["files"]["ree_2025_emisiones_nacional_year.json"] = {
            "http": r.status_code,
            "same_sha256_as_disk": sha(r.content) == sha(disk),
            "factor_live": fac,
            "total_tco2eq_live": tot,
            "url": REE_URL,
        }
    except Exception as e:
        rec["files"]["ree_2025_emisiones_nacional_year.json"] = {"error": repr(e)[:300]}
    log_path = os.path.join(RAW, "_recheck_log.json")
    log = []
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8") as f:
            log = json.load(f)
    log.append(rec)
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log, f, indent=1, ensure_ascii=False)
    print(json.dumps(rec, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
