"""src-madrid: download the Madrid raw data (layer L0) into pipeline/evidence/data_raw/<source>/.

Run from the project root:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/madrid/src_madrid_download.py

What it does
- Downloads each file listed in JOBS with requests (stream, no execution of content).
- Writes pipeline/evidence/data_raw/_download_log.json with HTTP status, bytes, sha256 and UTC time.
- Never overwrites a file that already exists unless --force is given.
Downloads are untrusted data. Nothing in them is executed.
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys

import requests

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
RAW = os.path.join(ROOT, "pipeline", "evidence", "data_raw")
UA = {"User-Agent": "datathon-research-client/1.0"}

CKAN = "https://datos.emtmadrid.es/api/3/action/package_show?id="
DS = "https://datos.emtmadrid.es/api/3/action/datastore_search?resource_id="
D = "https://datos.emtmadrid.es/dataset/"
SUP = D + "03c64a21-3ee8-461a-9f9a-cb4c727a41be/resource/"
REE = "https://apidatos.ree.es/es/datos/"
Y25 = "start_date=2025-01-01T00:00&end_date=2025-12-31T23:59"
PEN = "&geo_trunc=electric_system&geo_limit=peninsular&geo_ids=8741"

# (folder, filename, url)
JOBS = [
    # 1 GTFS
    ("emt_gtfs", "ckan_package_gtfs-de-emtmadrid.json", CKAN + "gtfs-de-emtmadrid"),
    (
        "emt_gtfs",
        "gtfs_emt.zip",
        D
        + "9b23259a-4491-494b-9695-36a7709b2c12/resource/3cba2058-9833-422c-a704-bf992d31d2ee/download/gtfs_emt.zip",
    ),
    (
        "emt_gtfs",
        "transitemt.zip",
        "https://servicios.emtmadrid.es:8443/gtfs/transitemt.zip",
    ),
    # 2 Supply
    (
        "emt_supply",
        "ckan_package_oferta-de-autobuses-diaria.json",
        CKAN + "oferta-de-autobuses-diaria",
    ),
    (
        "emt_supply",
        "2026busoferta.csv",
        SUP + "8400b44b-ca21-45b9-b3cf-7a15b754b739/download/2026busoferta.csv",
    ),
    (
        "emt_supply",
        "2026busoferta.zip",
        SUP + "678433fc-174c-4575-a5f0-d16852994624/download/2026busoferta.zip",
    ),
    (
        "emt_supply",
        "contenidocochescc_.md",
        SUP + "4b7b03e0-d7f4-41ae-9470-52b5ecfe6d8f/download/contenidocochescc_.md",
    ),
    (
        "emt_supply",
        "202512ccr.csv",
        SUP + "d3682be1-a8ea-4d6c-93d3-256af179b497/download/202512ccr.csv",
    ),
    (
        "emt_supply",
        "202511ccr.csv",
        SUP + "faa37246-a5cb-4a63-9f23-58d9022e8349/download/202511ccr.csv",
    ),
    (
        "emt_supply",
        "202509ccr.csv",
        SUP + "9283bf60-fffe-4847-a2e5-fa55f0adb261/download/202509ccr.csv",
    ),
    # 3 Calendar
    (
        "emt_calendar",
        "ckan_package_calendario-de-operacion.json",
        CKAN + "calendario-de-operacion-de-lineas-de-autobuses-de-emtmadrid",
    ),
    (
        "emt_calendar",
        "calendar.csv",
        D
        + "405a6ed0-9464-4d04-9edb-939031717b20/resource/b8cceab8-9173-4eec-8431-21f5e9e25834/download/calendar.csv",
    ),
    # 4 Lines
    ("emt_lines", "ckan_package_lineas-emt.json", CKAN + "lineas-emt"),
    (
        "emt_lines",
        "linesemt.csv",
        D
        + "5dd43938-23ee-4076-8246-32b86019136f/resource/0a2e9620-ba0a-4109-b8f3-7400bea97124/download/linesemt.csv",
    ),
    (
        "emt_lines",
        "lines_detail.zip",
        D
        + "5dd43938-23ee-4076-8246-32b86019136f/resource/f215c0f0-f75b-4f35-888b-fe4ddd971642/download/lines_detail.zip",
    ),
    # 5 Ridership
    (
        "emt_ridership",
        "ckan_package_demanda-diaria-viajeros-autobus.json",
        CKAN + "demanda-diaria-viajeros-autobus",
    ),
    (
        "emt_ridership",
        "2026demdialineafranjaanual.csv",
        D
        + "29b27217-429f-44a0-a90a-2db7f13529b6/resource/07622d4b-6c64-43ea-a398-69134d6128bc/download/2026demdialineafranjaanual.csv",
    ),
    (
        "emt_ridership",
        "2019_2025_dem_linea_franja.zip",
        D
        + "29b27217-429f-44a0-a90a-2db7f13529b6/resource/2cb506b7-d236-4ef2-8c4a-71ccd5bfa9a3/download/2019_2025_dem_linea_franja.zip",
    ),
    # 6 Fleet (portal copy, kept beside the team's own copy for comparison)
    (
        "fleet",
        "ckan_package_historico-de-flota-de-autobuses.json",
        CKAN + "historico-de-flota-de-autobuses",
    ),
    (
        "fleet",
        "vehicles_portal_download.csv",
        D
        + "071db69e-5e59-4ceb-a6da-92d895f56b62/resource/48d59bf3-93a8-48b7-96bd-cf78cc7c902b/download/vehicles.csv",
    ),
    # 7 REE electricity, calendar year 2025
    (
        "ree",
        "ree_2025_emisiones_nacional_year.json",
        REE
        + "generacion/no-renovables-detalle-emisiones-CO2?"
        + Y25
        + "&time_trunc=year",
    ),
    (
        "ree",
        "ree_2025_emisiones_nacional_month.json",
        REE
        + "generacion/no-renovables-detalle-emisiones-CO2?"
        + Y25
        + "&time_trunc=month",
    ),
    (
        "ree",
        "ree_2025_estructura_generacion_nacional_year.json",
        REE + "generacion/estructura-generacion?" + Y25 + "&time_trunc=year",
    ),
    (
        "ree",
        "ree_2025_estructura_generacion_nacional_month.json",
        REE + "generacion/estructura-generacion?" + Y25 + "&time_trunc=month",
    ),
    (
        "ree",
        "ree_2025_emisiones_peninsular_year.json",
        REE
        + "generacion/no-renovables-detalle-emisiones-CO2?"
        + Y25
        + "&time_trunc=year"
        + PEN,
    ),
    (
        "ree",
        "ree_2025_estructura_generacion_peninsular_year.json",
        REE + "generacion/estructura-generacion?" + Y25 + "&time_trunc=year" + PEN,
    ),
    # 7b REE page that presents the series and the methodology document it links to (boundary and gases covered)
    (
        "ree",
        "ree_page_emisiones_co2_generacion.html",
        "https://www.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2",
    ),
    (
        "ree",
        "ree_metodologia_emisiones_co2_marzo2021.pdf",
        "https://api.esios.ree.es/documents/580/download?locale=es",
    ),
    # 8 Data dictionaries: CKAN datastore field descriptions (labels, notes, code tables), no records
    (
        "fleet",
        "datastore_fields_vehicles.json",
        DS + "48d59bf3-93a8-48b7-96bd-cf78cc7c902b&limit=0",
    ),
    (
        "emt_calendar",
        "datastore_fields_calendar.json",
        DS + "b8cceab8-9173-4eec-8431-21f5e9e25834&limit=0",
    ),
    (
        "emt_lines",
        "datastore_fields_linesemt.json",
        DS + "0a2e9620-ba0a-4109-b8f3-7400bea97124&limit=0",
    ),
    (
        "emt_supply",
        "datastore_fields_2026busoferta.json",
        DS + "8400b44b-ca21-45b9-b3cf-7a15b754b739&limit=0",
    ),
    (
        "emt_ridership",
        "datastore_fields_2026demanda.json",
        DS + "07622d4b-6c64-43ea-a398-69134d6128bc&limit=0",
    ),
    # 9 Madrid public-holiday and school calendars (for the reference-day check)
    (
        "madrid_calendars",
        "ckan_package_calendario_laboral.json",
        "https://datos.madrid.es/api/3/action/package_show?id=300082-0-calendario_laboral",
    ),
    (
        "madrid_calendars",
        "ayto_madrid_calendario_laboral_2013_2027.csv",
        "https://datos.madrid.es/dataset/300082-0-calendario_laboral/resource/300082-1-calendario_laboral-csv/download/300082-3-calendario_laboral-xls_v2.csv",
    ),
    (
        "madrid_calendars",
        "ayto_madrid_calendario_laboral_estructura.pdf",
        "https://datos.madrid.es/dataset/300082-0-calendario_laboral/resource/300082-4-calendario_laboral/download/estructura_conjuntodatos.pdf",
    ),
    (
        "madrid_calendars",
        "orden_2034_2026_calendario_escolar_2026-27.pdf",
        "https://www.bocm.es/boletin/CM_Orden_BOCM/2026/06/04/BOCM-20260604-13.PDF",
    ),
    (
        "madrid_calendars",
        "calendario-escolar_26-27.pdf",
        "https://www.comunidad.madrid/docs/2026-10/calendario-escolar_26-27.pdf",
    ),
    # 10 Press evidence on the general strike of Wed 11 Nov 2026 (EMT calendar day type HU)
    (
        "press_disruptions",
        "articulo14_huelga_general_11N_2026.html",
        "https://www.articulo14.es/espana-por-la-igualdad/comunidad-de-madrid/huelga-general-del-11-de-noviembre-en-madrid-horarios-y-servicios-minimos-de-metro-cercanias-y-autobuses-20261110.html",
    ),
    (
        "press_disruptions",
        "democrata_huelga_11N_2026.html",
        "https://www.democrata.es/economia/la-huelga-sacude-madrid-con-piquetes-y-protestas-pese-a-la-normalidad-en-los-servicios-publicos/",
    ),
    # 11 Transport authority (CRTM) service-status pages as seen on 14 Nov 2026: known disruptions around the reference date
    (
        "press_disruptions",
        "crtm_informacion_actualizada_20261114.html",
        "https://www.crtm.es/comunicacion/actualidad-del-servicio/avisos/informacion-actualizada?lang=es",
    ),
    (
        "press_disruptions",
        "crtm_avisos_emt_20261114.html",
        "https://www.crtm.es/comunicacion/actualidad-del-servicio/avisos/avisos-emt/",
    ),
    (
        "press_disruptions",
        "crtm_metro_l10_suspension.html",
        "https://www.crtm.es/comunicacion/actualidad-del-servicio/avisos/avisos-metro/28_03_2026-suspension-metro-l10-cuzco-nuevos-ministerios/",
    ),
    (
        "press_disruptions",
        "crtm_metro_l10_alternativas_s10.html",
        "https://www.crtm.es/comunicacion/actualidad-del-servicio/avisos/19032026-alternativas-de-transporte-suspension-l10-metro-cuzco-nuevos-ministerios/",
    ),
    # 12 Official headline figures used to reconcile the fleet and ridership datasets (Carta de Servicios 2026, author EMT)
    (
        "emt_published_figures",
        "CS_TransporteUrbano_2026.pdf",
        "https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/CS_TransporteUrbano_2026.pdf",
    ),
]


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(folder, fname, url, force):
    out_dir = os.path.join(RAW, folder)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, fname)
    rec = {
        "folder": folder,
        "file": fname,
        "url": url,
        "local_path": os.path.relpath(path, ROOT).replace("\\", "/"),
    }
    if os.path.exists(path) and not force:
        rec.update(
            status="kept_existing", bytes=os.path.getsize(path), sha256=sha256_of(path)
        )
        return rec
    tmp = path + ".part"
    try:
        with requests.get(url, headers=UA, stream=True, timeout=(30, 600)) as r:
            rec["http_status"] = r.status_code
            rec["content_type"] = r.headers.get("Content-Type")
            rec["last_modified_header"] = r.headers.get("Last-Modified")
            if r.status_code != 200:
                rec["status"] = "failed"
                return rec
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    if chunk:
                        f.write(chunk)
        shutil.move(tmp, path)
        rec.update(
            status="downloaded",
            bytes=os.path.getsize(path),
            sha256=sha256_of(path),
            downloaded_utc=dt.datetime.now(dt.timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
        )
    except Exception as e:  # network errors are recorded, not hidden
        rec.update(status="failed", error=repr(e)[:300])
        if os.path.exists(tmp):
            os.remove(tmp)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="", help="comma list of folders")
    a = ap.parse_args()
    only = set(x for x in a.only.split(",") if x)
    log_path = os.path.join(RAW, "_download_log.json")
    log = []
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8") as f:
            log = json.load(f)
    by_path = {r["local_path"]: r for r in log}
    for folder, fname, url in JOBS:
        if only and folder not in only:
            continue
        rec = fetch(folder, fname, url, a.force)
        if rec["status"] == "kept_existing" and rec["local_path"] in by_path:
            pass  # keep the original record with its download time
        else:
            by_path[rec["local_path"]] = rec
        print(
            rec["status"],
            rec.get("http_status", ""),
            rec.get("bytes", ""),
            rec["local_path"],
            rec.get("error", ""),
        )
        sys.stdout.flush()
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(list(by_path.values()), f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
