"""src-madrid: build pipeline/evidence/data_raw/SOURCES.csv, one row per raw file collected by this task.

Run from the project root (after src_madrid_download.py):
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/madrid/src_madrid_sources.py
bytes and sha256 are recomputed from disk and compared with the download log.
"""

import csv
import datetime as dt
import hashlib
import json
import os

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
RAW = os.path.join(ROOT, "pipeline", "evidence", "data_raw")

EMT = "https://datos.emtmadrid.es/dataset/"
LAND = {
    "emt_gtfs": EMT + "gtfs-de-emtmadrid",
    "emt_supply": EMT + "oferta-de-autobuses-diaria",
    "emt_calendar": EMT + "calendario-de-operacion-de-lineas-de-autobuses-de-emtmadrid",
    "emt_lines": EMT + "lineas-emt",
    "emt_ridership": EMT + "demanda-diaria-viajeros-autobus",
    "fleet": "https://datos.emtmadrid.es/es/dataset/historico-de-flota-de-autobuses",
    "ree": "https://www.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2",
    "madrid_calendars": "https://datos.madrid.es/dataset/300082-0-calendario_laboral",
    "press_disruptions": "",
}
NAME = {
    "emt_gtfs": "EMT Madrid timetable feed (GTFS)",
    "emt_supply": "EMT daily bus supply by line and hour band (Oferta de autobuses)",
    "emt_calendar": "EMT operation calendar (day types)",
    "emt_lines": "EMT lines and identifiers (Lineas EMT)",
    "emt_ridership": "EMT daily bus ridership by line and hour band",
    "fleet": "EMT bus fleet history (Historico de flota de autobuses)",
    "ree": "Red Electrica REData API: CO2 emissions and generation, Spain, 2025",
    "madrid_calendars": "Madrid public-holiday and school calendars",
    "press_disruptions": "Press evidence on service disruptions",
}
LIC = {
    "emt_gtfs": "odc-by (Open Data Commons Attribution), per CKAN package",
    "emt_supply": "odc-by (Open Data Commons Attribution), per CKAN package",
    "emt_calendar": "odc-by (Open Data Commons Attribution), per CKAN package",
    "emt_lines": "cc-nc (Creative Commons Non-Commercial), per CKAN package",
    "emt_ridership": "odc-by (Open Data Commons Attribution), per CKAN package",
    "fleet": "odc-odbl (Open Database License), per CKAN package",
    "ree": "public REData API, no token; licence not stated in the response",
    "madrid_calendars": "",
    "press_disruptions": "copyrighted press article; evidence snapshot only, do not redistribute",
}
LAND["emt_published_figures"] = (
    ""  # landing page not identified; the file URL came from a web search
)
NAME["emt_published_figures"] = "EMT published headline figures (reconciliation)"
LIC["emt_published_figures"] = "public administration document; licence not stated"
CRTM_LIC = "public web page of the transport authority (CRTM); licence not stated; evidence snapshot only"
CRTM_LAND = "https://www.crtm.es/comunicacion/actualidad-del-servicio/avisos/"
# (folder, file): (source_id, period_covered, notes, licence override or None, landing override or None)
META = {
    ("emt_gtfs", "transitemt.zip"): (
        "S1a",
        "calendar.txt 2026-11-14 to 2027-12-31; files dated 2026-11-12/14",
        "URL used by the team notebook; no feed_info.txt; rolling feed whose start date moves forward with each build",
        "no licence file at this URL; the portal copy of the same feed is odc-by",
        None,
    ),
    ("emt_gtfs", "gtfs_emt.zip"): (
        "S1b",
        "calendar.txt 2026-11-12 to 2027-12-31; files dated 2026-11-13",
        "portal (CKAN) copy of the feed; same regular Tue/Wed timetable as transitemt.zip (38,396 trips, 234 lines)",
        None,
        None,
    ),
    ("emt_gtfs", "ckan_package_gtfs-de-emtmadrid.json"): (
        "S1c",
        "metadata snapshot 2026-11-14",
        "CKAN package_show: resource list, licence, modification dates",
        None,
        None,
    ),
    ("emt_supply", "2026busoferta.zip"): (
        "S2a",
        "2026-01-01 to 2026-09-30",
        "fullest 2026 file (resource modified 2026-10-15); use this one",
        None,
        None,
    ),
    ("emt_supply", "2026busoferta.csv"): (
        "S2b",
        "2026-01-01 to 2026-08-31",
        "older resource (modified 2026-09-15); every row is also in the zip with the same value; first line of the file is blank",
        None,
        None,
    ),
    ("emt_supply", "contenidocochescc_.md"): (
        "S2c",
        "n/a (field description)",
        "official description of the supply file fields",
        None,
        None,
    ),
    ("emt_supply", "202512ccr.csv"): (
        "S2d",
        "2025-12-01 to 2025-12-31",
        "2025 monthly file; header in capitals, date carries 00:00:00",
        None,
        None,
    ),
    ("emt_supply", "202511ccr.csv"): (
        "S2e",
        "2025-11-01 to 2025-11-30",
        "2025 monthly file; used for the seasonal check September vs November",
        None,
        None,
    ),
    ("emt_supply", "202509ccr.csv"): (
        "S2f",
        "2025-09-01 to 2025-09-30",
        "2025 monthly file; October 2025 has no download URL on the portal (not available)",
        None,
        None,
    ),
    ("emt_supply", "ckan_package_oferta-de-autobuses-diaria.json"): (
        "S2g",
        "metadata snapshot 2026-11-14",
        "CKAN package_show; lists Jan-Aug 2025 monthly files and 2022-2024 zips that were not downloaded (out of task scope)",
        None,
        None,
    ),
    ("emt_supply", "datastore_fields_2026busoferta.json"): (
        "S2h",
        "metadata snapshot 2026-11-14",
        "CKAN datastore field list of the 2026 csv resource (no descriptions filled in)",
        None,
        None,
    ),
    ("emt_calendar", "calendar.csv"): (
        "S3a",
        "2024-01-01 to 2027-12-31",
        "one row per date; day-type and season codes have no published dictionary",
        None,
        None,
    ),
    ("emt_calendar", "ckan_package_calendario-de-operacion.json"): (
        "S3b",
        "metadata snapshot 2026-11-14",
        "CKAN package_show",
        None,
        None,
    ),
    ("emt_calendar", "datastore_fields_calendar.json"): (
        "S3c",
        "metadata snapshot 2026-11-14",
        "CKAN datastore field list (no descriptions filled in)",
        None,
        None,
    ),
    ("emt_lines", "linesemt.csv"): (
        "S4a",
        "line versions dated 2008-05-01 to open-ended",
        "one row per line version; carries a depot code per line",
        None,
        None,
    ),
    ("emt_lines", "lines_detail.zip"): (
        "S4b",
        "snapshot 2026-11-14",
        "member is named .geojson but is CSV text with Python-literal dicts (itinerary, stops) for 238 lines",
        None,
        None,
    ),
    ("emt_lines", "ckan_package_lineas-emt.json"): (
        "S4c",
        "metadata snapshot 2026-11-14",
        "CKAN package_show",
        None,
        None,
    ),
    ("emt_lines", "datastore_fields_linesemt.json"): (
        "S4d",
        "metadata snapshot 2026-11-14",
        "CKAN datastore field list (no descriptions filled in); datastore holds 250 rows, the csv has 430",
        None,
        None,
    ),
    ("emt_ridership", "2026demdialineafranjaanual.csv"): (
        "S5a",
        "2026-01-01 to 2026-09-30",
        "current-year file, updated monthly in arrears",
        None,
        None,
    ),
    ("emt_ridership", "2019_2025_dem_linea_franja.zip"): (
        "S5b",
        "2019-01-01 to 2025-12-31",
        "seven yearly csv files",
        None,
        None,
    ),
    ("emt_ridership", "ckan_package_demanda-diaria-viajeros-autobus.json"): (
        "S5c",
        "metadata snapshot 2026-11-14",
        "CKAN package_show with the dataset description",
        None,
        None,
    ),
    ("emt_ridership", "datastore_fields_2026demanda.json"): (
        "S5d",
        "metadata snapshot 2026-11-14",
        "CKAN datastore field descriptions (Linea, Franja, TotalViajeros)",
        None,
        None,
    ),
    ("fleet", "vehicles.csv"): (
        "FLEETa",
        "entries 1994-01-08 to 2025-06-05; retirements to 2026-09-22; file dated 2026-11-13",
        "byte-identical copy of the project-root vehicles.csv (team download); not downloaded by this script",
        None,
        None,
    ),
    ("fleet", "vehicles_portal_download.csv"): (
        "FLEETb",
        "same content; portal file modified 2026-11-14",
        "fresh portal download for comparison; same rows as vehicles.csv after trimming spaces",
        None,
        None,
    ),
    ("fleet", "ckan_package_historico-de-flota-de-autobuses.json"): (
        "FLEETc",
        "metadata snapshot 2026-11-14",
        "CKAN package_show",
        None,
        None,
    ),
    ("fleet", "datastore_fields_vehicles.json"): (
        "FLEETd",
        "metadata snapshot 2026-11-14",
        "DATA DICTIONARY: code tables for typeCapacity, fuelType, accesibility, colour and field meanings",
        None,
        None,
    ),
    ("ree", "ree_2025_emisiones_nacional_year.json"): (
        "REEa",
        "calendar year 2025, national",
        "CO2-eq emissions of generation by technology, total and factor (tCO2 eq./MWh)",
        None,
        None,
    ),
    ("ree", "ree_2025_estructura_generacion_nacional_year.json"): (
        "REEb",
        "calendar year 2025, national",
        "generation by technology and total (MWh)",
        None,
        "https://www.ree.es/es/datos/generacion/estructura-generacion",
    ),
    ("ree", "ree_2025_emisiones_nacional_month.json"): (
        "REEc",
        "2025-01 to 2025-12, national",
        "monthly cross-check of the annual figure",
        None,
        None,
    ),
    ("ree", "ree_2025_estructura_generacion_nacional_month.json"): (
        "REEd",
        "2025-01 to 2025-12, national",
        "monthly cross-check of the annual figure",
        None,
        "https://www.ree.es/es/datos/generacion/estructura-generacion",
    ),
    ("ree", "ree_2025_emisiones_peninsular_year.json"): (
        "REEe",
        "calendar year 2025, peninsular system",
        "supplementary boundary (not the mandatory factor)",
        None,
        None,
    ),
    ("ree", "ree_2025_estructura_generacion_peninsular_year.json"): (
        "REEf",
        "calendar year 2025, peninsular system",
        "supplementary boundary (not the mandatory factor)",
        None,
        "https://www.ree.es/es/datos/generacion/estructura-generacion",
    ),
    ("ree", "ree_page_emisiones_co2_generacion.html"): (
        "REEg",
        "page as shown 2026-11-14",
        "REE page presenting the series; links the methodology document",
        "public web page; licence not stated",
        None,
    ),
    ("ree", "ree_metodologia_emisiones_co2_marzo2021.pdf"): (
        "REEh",
        "method document dated March 2021",
        "REE method: direct emissions of generation only, CO2 and N2O, factors in tCO2-eq per MWh produced",
        "public document; licence not stated",
        None,
    ),
    ("madrid_calendars", "ayto_madrid_calendario_laboral_2013_2027.csv"): (
        "CALa",
        "2013-01-01 to 2027-12-31",
        "Madrid city labour calendar: working day / holiday per date, with holiday type and name",
        "CC BY 4.0, per CKAN package",
        None,
    ),
    ("madrid_calendars", "ayto_madrid_calendario_laboral_estructura.pdf"): (
        "CALb",
        "n/a (field description)",
        "structure of the labour calendar dataset",
        "CC BY 4.0, per CKAN package",
        None,
    ),
    ("madrid_calendars", "ckan_package_calendario_laboral.json"): (
        "CALc",
        "metadata snapshot 2026-11-14",
        "CKAN package_show of the labour calendar dataset",
        "CC BY 4.0, per CKAN package",
        None,
    ),
    ("madrid_calendars", "orden_2034_2026_calendario_escolar_2026-27.pdf"): (
        "CALd",
        "school year 2026/27",
        "ORDEN 2034/2026, BOCM no. 131 of 4 June 2026 (BOCM-20260604-13): official school calendar, Comunidad de Madrid",
        "official gazette; licence not stated",
        "https://www.bocm.es/boletin/CM_Orden_BOCM/2026/06/04/BOCM-20260604-13.PDF",
    ),
    ("madrid_calendars", "calendario-escolar_26-27.pdf"): (
        "CALe",
        "school year 2026/27",
        "summary table of the school calendar (Comunidad de Madrid)",
        "public administration document; licence not stated",
        "https://www.comunidad.madrid/educacion/calendario-escolar",
    ),
    ("press_disruptions", "articulo14_huelga_general_11N_2026.html"): (
        "PRESSa",
        "article updated 2026-11-10",
        "general strike of Wed 11 Nov 2026: minimum services for Madrid transport",
        None,
        "https://www.articulo14.es/",
    ),
    ("press_disruptions", "democrata_huelga_11N_2026.html"): (
        "PRESSb",
        "article dated 2026-11-11",
        "general strike of Wed 11 Nov 2026: account of the day, EMT depots mentioned",
        None,
        "https://www.democrata.es/",
    ),
    ("press_disruptions", "crtm_informacion_actualizada_20261114.html"): (
        "CRTMa",
        "status shown 2026-11-14 20:32 Madrid time",
        "transport authority status page, all modes: no strike listed; EMT items are Sunday 15 Nov detours and long-running works",
        CRTM_LIC,
        CRTM_LAND,
    ),
    ("press_disruptions", "crtm_avisos_emt_20261114.html"): (
        "CRTMb",
        "status shown 2026-11-14 20:32 Madrid time",
        "transport authority notices for EMT: three detours on Sunday 15 Nov 2026, nothing for 17-18 Nov",
        CRTM_LIC,
        CRTM_LAND,
    ),
    ("press_disruptions", "crtm_metro_l10_suspension.html"): (
        "CRTMc",
        "notice dated 2026-03-28",
        "Metro line 10 closed between Cuzco and Nuevos Ministerios from 28 Mar 2026 to the end of the year",
        CRTM_LIC,
        CRTM_LAND,
    ),
    ("press_disruptions", "crtm_metro_l10_alternativas_s10.html"): (
        "CRTMd",
        "page dated 2026-03-19, updated September 2026",
        "EMT substitute service S10 Plaza de Castilla - Nuevos Ministerios: 15 buses at peak (matches the supply data for line 881)",
        CRTM_LIC,
        CRTM_LAND,
    ),
    ("emt_published_figures", "CS_TransporteUrbano_2026.pdf"): (
        "PUBa",
        "headline figures for 2025; PDF created 2026-03-23",
        "Carta de Servicios de Transporte en Autobus Urbano 2026 (author: EMT): 2210 buses, 512,085,714 passengers, 101,903,622.714 km, 228 lines; byte-identical to pipeline/evidence/data_raw/madrid_carta_servicios/CS_TransporteUrbano_2026.pdf saved by another agent",
        None,
        None,
    ),
}
# D-043 (Q-152 option 2): these 5 pages were first committed with their CR characters removed and
# their original bytes cannot be rebuilt (mixed line endings). bytes and sha256 are those of the copy
# stored in git (recomputed from disk below); the original download values are kept here.
ORIGINAL_DOWNLOAD = {
    ("press_disruptions", "articulo14_huelga_general_11N_2026.html"): (
        252417,
        "9503f8555750dfb847afb8e4b6a272008cc2804e843f8a2dce52b4981a5ba92a",
    ),
    ("press_disruptions", "crtm_avisos_emt_20261114.html"): (
        92468,
        "bf574c71e8e4c9456bcaee21a1c18c18d7a66a746881ad4db278fce56e3cc561",
    ),
    ("press_disruptions", "crtm_informacion_actualizada_20261114.html"): (
        100193,
        "c4f4ac231d3994338ebb3f43d4d978cf64c8603851a9b1ad5cb9bacd8000e2c6",
    ),
    ("press_disruptions", "crtm_metro_l10_alternativas_s10.html"): (
        93850,
        "b20b78bf670bfabfba941bd0a65c2bc9bfd056a687543061a88b924d10ea608d",
    ),
    ("press_disruptions", "crtm_metro_l10_suspension.html"): (
        84270,
        "e180d00ee7766ba8df71a21eacaf130b0d7c4df2095d506b584a060f96fbf1b0",
    ),
}
CHECKSUM_NOTE = (
    "original download: %s bytes, sha256 %s. The file was first committed with its CR characters "
    "removed (mixed line endings, so they cannot be put back); bytes and sha256 are those of the copy "
    "stored in git, whose text is the same apart from the CR characters (D-043, Q-152)"
)
INHERITED = "file was on disk from an earlier run of this task; URL re-verified on 2026-11-14 by downloading again and matching sha256; downloaded_utc is the file's modification time"


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def mtime_utc(path):
    return dt.datetime.fromtimestamp(os.path.getmtime(path), dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def main():
    with open(os.path.join(RAW, "_download_log.json"), encoding="utf-8") as f:
        log = {(r["folder"], r["file"]): r for r in json.load(f)}
    rows, problems = [], []
    for folder in LAND:
        d = os.path.join(RAW, folder)
        for fn in sorted(os.listdir(d)):
            p = os.path.join(d, fn)
            if not os.path.isfile(p):
                continue
            key = (folder, fn)
            if key not in META:
                problems.append("no metadata for %s/%s" % key)
                continue
            sid, period, notes, lic, land = META[key]
            r = log.get(key, {})
            sha, size = sha256_of(p), os.path.getsize(p)
            original = ORIGINAL_DOWNLOAD.get(key)
            if original and r.get("sha256") and r["sha256"] != original[1]:
                problems.append("sha256 differs from download log: %s/%s" % key)
            elif not original and r.get("sha256") and r["sha256"] != sha:
                problems.append("sha256 differs from download log: %s/%s" % key)
            when = r.get("downloaded_utc")
            url = r.get("url", "")
            if key == ("fleet", "vehicles.csv"):
                url = "copied from project root vehicles.csv; portal resource: https://datos.emtmadrid.es/dataset/071db69e-5e59-4ceb-a6da-92d895f56b62/resource/48d59bf3-93a8-48b7-96bd-cf78cc7c902b/download/vehicles.csv"
                when = mtime_utc(p)
                notes += (
                    "; downloaded_utc is the file's modification time (team download)"
                )
            elif not when:
                when = mtime_utc(p)
                notes += "; " + INHERITED
            if r.get("http_status") and r["http_status"] != 200:
                problems.append("http %s for %s/%s" % (r["http_status"], folder, fn))
            rows.append(
                {
                    "source_id": sid,
                    "name": NAME[folder],
                    "landing_url": land if land is not None else LAND[folder],
                    "file_url": url,
                    "local_path": "pipeline/evidence/data_raw/%s/%s" % (folder, fn),
                    "bytes": size,
                    "sha256": sha,
                    "downloaded_utc": when,
                    "period_covered": period,
                    "licence_note": lic if lic is not None else LIC[folder],
                    "notes": notes,
                    "checksum_note": CHECKSUM_NOTE % original if original else "",
                }
            )
    for key in META:
        if not os.path.exists(os.path.join(RAW, key[0], key[1])):
            problems.append("listed but missing on disk: %s/%s" % key)
    out = os.path.join(RAW, "SOURCES.csv")
    cols = [
        "source_id",
        "name",
        "landing_url",
        "file_url",
        "local_path",
        "bytes",
        "sha256",
        "downloaded_utc",
        "period_covered",
        "licence_note",
        "notes",
        "checksum_note",
    ]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        w.writerows(rows)
    print("rows:", len(rows), "->", os.path.relpath(out, ROOT))
    print("total bytes:", sum(r["bytes"] for r in rows))
    print("problems:", problems or "none")


if __name__ == "__main__":
    main()
