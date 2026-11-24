"""research-fleet: build the evidence tables in pipeline/evidence/tables/ from the saved raw sources.

Usage (from the project root):
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/fleet/rf_build_tables.py

What it does
- Holds every researched row (value, URL, quote, date) in plain Python lists below.
- Checks that every text quote is under 20 words and appears word for word in the saved raw file.
- Reads the MITECO workbook and the REE API responses directly, so those numbers are not retyped.
- Writes emission_factors.csv, fleet_published_totals.csv, announced_plans.csv, articulated_lines.csv,
  ze_lines_2025.csv, unit_costs.csv, hydrogen_baseline_evidence.csv to pipeline/evidence/tables/ and the
  assumptions register to pipeline/register/assumptions/research-fleet.csv.
- Run rf_fleet_crosscheck.py first: it writes the register counts this script reads.
Nothing in the raw files is executed. Class tags: V verified, D derived, P proxy, A assumption.
"""

import csv
import io
import json
import os
import re
import sys
import warnings

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
warnings.filterwarnings("ignore")

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
RAW = "pipeline/evidence/data_raw"
OUT = os.path.join(ROOT, "pipeline", "evidence", "tables")
ACCESSED = "2026-11-14"
DM = "https://diario.madrid.es/blog/notas-de-prensa/"

# ---------------------------------------------------------------------------------------------
# Sources: key -> (url, raw text file, published date, source name)
# ---------------------------------------------------------------------------------------------
S = {
    "cuentas_2025": (
        DM
        + "emt-madrid-aprueba-sus-cuentas-anuales-que-arrojan-resultado-positivo-en-2025/",
        RAW + "/fleet_press/cuentas_2025.txt",
        "2026-03-25",
        "Ayuntamiento de Madrid press note: EMT 2025 annual accounts",
    ),
    "cuentas_2024": (
        DM
        + "emt-madrid-cierra-sus-cuentas-anuales-de-2024-con-record-de-viajeros-y-resultado-positivo/",
        RAW + "/fleet_press/cuentas_2024.txt",
        "2025-03-26",
        "Ayuntamiento de Madrid press note: EMT 2024 annual accounts",
    ),
    "licita_120": (
        DM
        + "emt-madrid-licita-el-suministro-de-120-nuevos-autobuses-electricos-para-2026-y-2027/",
        RAW + "/fleet_press/licita_120.txt",
        "2025-12-03",
        "Ayuntamiento de Madrid press note: tender for 120 electric buses",
    ),
    "incorpora_120": (
        DM
        + "el-ayuntamiento-incorporara-a-la-flota-de-emt-madrid-120-nuevos-autobuses-electricos-"
        "de-los-que-30-seran-articulados-por-primera-vez/",
        RAW + "/fleet_press/incorpora_120.txt",
        "2026-03-30",
        "Ayuntamiento de Madrid press note: award of 120 electric buses",
    ),
    "flota_450": (
        DM
        + "madrid-alcanza-una-flota-de-450-autobuses-electricos-y-45-lineas-100-electrificadas/",
        RAW + "/fleet_press/flota_450.txt",
        "2025-07-02",
        "Ayuntamiento de Madrid press note: 450 electric buses and 45 electrified lines",
    ),
    "presupuesto_2026": (
        DM + "el-presupuesto-de-emt-madrid-para-2026-rozara-los-900-millones-de-euros/",
        RAW + "/fleet_press/presupuesto_2026.txt",
        "2025-10-30",
        "Ayuntamiento de Madrid press note: EMT 2026 budget",
    ),
    "presupuesto_2027": (
        DM
        + "el-presupuesto-de-emt-madrid-para-2027-superara-los-930-millones-de-euros/",
        RAW + "/fleet_press/presupuesto_2027.txt",
        "2026-10-30",
        "Ayuntamiento de Madrid press note: EMT 2027 budget",
    ),
    "sanchinarro_114": (
        DM
        + "emt-madrid-instalara-114-pantografos-para-electrificar-el-centro-de-operaciones-de-sanchinarro/",
        RAW + "/fleet_press/sanchinarro_114.txt",
        "2026-03-29",
        "Ayuntamiento de Madrid press note: 114 pantographs at Sanchinarro",
    ),
    "lineas_40": (
        DM
        + "emt-madrid-alcanza-las-40-lineas-completamente-operadas-con-autobuses-cero-emisiones/",
        RAW + "/fleet_press/lineas_40.txt",
        "2025-03-24",
        "Ayuntamiento de Madrid press note: 40 fully electric lines",
    ),
    "lineas_cero_6": (
        "https://diario.madrid.es/?p=175897",
        RAW + "/fleet_press/diario_p175897.txt",
        "2026-02-18",
        "Ayuntamiento de Madrid press note: six years of zero-emission lines",
    ),
    "mayor_flota": (
        DM
        + "madrid-es-la-ciudad-espanola-con-la-mayor-flota-de-autobuses-100-limpios-y-con-el-mayor-"
        "numero-de-lineas-electrificadas/",
        RAW + "/fleet_press/mayor_flota_limpia.txt",
        "2023-12-26",
        "Ayuntamiento de Madrid press note: award of 100 electric buses",
    ),
    "ultimos_gnc": (
        DM
        + "la-emt-incorpora-a-su-flota-100-limpia-los-ultimos-autobuses-propulsados-por-gas-natural-"
        "comprimido-que-tendra-la-ciudad/",
        RAW + "/fleet_press/ultimos_gnc.txt",
        "2023-08-29",
        "Ayuntamiento de Madrid press note: last CNG buses",
    ),
    "gnc_520": (
        DM
        + "la-emt-invierte-177-millones-en-la-compra-de-520-autobuses-de-gas-y-50-electricos/",
        RAW + "/fleet_press/emt_177m_520_gnc.txt",
        "2021-04-23",
        "Ayuntamiento de Madrid press note: 520 CNG and 50 electric buses",
    ),
    "ebus_150": (
        "https://diario.madrid.es/?p=101038",
        RAW + "/fleet_press/diario_p101038.txt",
        "2022-05-12",
        "Ayuntamiento de Madrid press note: 150 electric buses",
    ),
    "hidrogenera": (
        DM
        + "la-hidrogenera-de-la-emt-en-entrevias-estara-construida-a-finales-de-2023/",
        RAW + "/fleet_press/hidrogenera_2023.txt",
        "2023-03-08",
        "Ayuntamiento de Madrid press note: hydrogen station at Entrevias",
    ),
    "carabanchel_118": (
        DM
        + "arranca-la-nueva-estacion-de-carga-electrica-de-emt-madrid-en-carabanchel-que-puede-"
        "abastecer-de-energia-a-118-autobuses-a-la-vez/",
        RAW + "/fleet_press/carabanchel_118.txt",
        "2024-03-18",
        "Ayuntamiento de Madrid press note: Carabanchel 118-pantograph station",
    ),
    "carabanchel_ref": (
        DM
        + "el-centro-de-operaciones-de-carabanchel-de-emt-madrid-un-referente-en-la-electrificacion-"
        "del-transporte-publico/",
        RAW + "/fleet_press/carabanchel_referente.txt",
        "2024-08-26",
        "Ayuntamiento de Madrid press note: Carabanchel depot visit",
    ),
    "fuencarral": (
        DM
        + "emt-madrid-avanza-en-su-estrategia-de-electrificacion-con-la-nueva-carga-inteligente-para-autobuses/",
        RAW + "/fleet_press/fuencarral_carga_2025.txt",
        "2025-03-18",
        "Ayuntamiento de Madrid press note: Fuencarral smart charging",
    ),
    "elipa": (
        DM
        + "emt-madrid-adjudica-la-ejecucion-de-las-obras-del-nuevo-centro-de-operaciones-de-la-elipa/",
        RAW + "/fleet_press/elipa_adjudica_obras.txt",
        "2026-09-30",
        "Ayuntamiento de Madrid press note: La Elipa works awarded",
    ),
    "lastablas": (
        DM
        + "emt-madrid-adjudica-el-proyecto-para-construir-el-nuevo-centro-de-operaciones-de-las-tablas/",
        RAW + "/fleet_press/lastablas_adjudica.txt",
        "2026-03-28",
        "Ayuntamiento de Madrid press note: Las Tablas design awarded",
    ),
    "principales": (
        "https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Somos/Principales-cifras-(1)?lang=es-ES",
        RAW + "/fleet_press/emt_principales_cifras.txt",
        "not_shown (text says: a 31 de diciembre de 2025)",
        "EMT web page: Principales cifras",
    ),
    "nuestra_flota": (
        "https://www.emtmadrid.es/Empresa/Somos/NuestraFlota?lang=es-ES",
        RAW + "/fleet_press/emt_nuestra_flota.txt",
        "2026-07-30 (data update date shown on page)",
        "EMT web page: Nuestra flota",
    ),
    "folleto": (
        "https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/"
        "66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/Folleto_AutBusUrb_2026.pdf",
        RAW + "/fleet_press/folleto_autbusurb_2026.txt",
        "2026-03-23 (PDF creation date)",
        "Ayuntamiento de Madrid: Carta de Servicios Transporte en Autobus Urbano 2026 (leaflet)",
    ),
    "cef": (
        "https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Fondos-europeos/Fondos-CEF/"
        "Electrificacion-de-los-centros-de-operaciones-de-S.aspx",
        RAW + "/fleet_press/emt_fondos_cef.txt",
        "not_shown",
        "EMT web page: CEF funds",
    ),
    "feder": (
        "https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Fondos-europeos/Fondos-FEDER/"
        "Proyecto-infraestructura-recarga-electrica.aspx",
        RAW + "/fleet_press/emt_fondos_feder.txt",
        "not_shown",
        "EMT web page: FEDER funds",
    ),
    "mcd204": (
        "https://www.madrid.es/UnidadesDescentralizadas/OficinaDigital/Nav_OfDigital/ficheros/proyectosMCD/204.pdf",
        RAW + "/fleet_costs/madrid_mcd_204.txt",
        "2024-10-15 (PDF creation date)",
        "Ayuntamiento de Madrid, Madrid Capital Digital project sheet 204: smart charging EMT",
    ),
    "malaga": (
        "https://www.esmartcity.es/2023/11/21/endesa-x-instalara-40-cargadores-autobuses-electricos-nuevas-cocheras-emt-malaga",
        RAW + "/fleet_costs/esmartcity_malaga_endesax.txt",
        "2023-11-21",
        "ESMARTCITY: EMT Malaga chargers",
    ),
    "fraunhofer": (
        "https://publica-rest.fraunhofer.de/server/api/core/bitstreams/c7b00dbe-d594-4ccf-9e01-6f70eecb5ca0/content",
        RAW + "/fleet_costs/fraunhofer_c7b00dbe.txt",
        "2025-06 (EVS38, 15-18 June 2025)",
        "Fraunhofer ISI, Ploetz et al.: Future demand and costs of megawatt charging (EVS38)",
    ),
    "te_depot": (
        "https://www.transportenvironment.org/uploads/files/202502_General-Briefing_Depot-Charging.pdf",
        RAW + "/fleet_costs/te_depot_charging_2025.txt",
        "2025-02",
        "Transport & Environment briefing: depot charging",
    ),
    "ted_sanch": (
        "https://ted.europa.eu/es/notice/3953-2026/pdf",
        RAW + "/fleet_costs/ted_3953_2026.txt",
        "2026-01-06",
        "TED contract notice 3953-2026 (EMT, Sanchinarro charging works)",
    ),
    "boe_2016": (
        "https://www.boe.es/boe/dias/2016/08/02/pdfs/BOE-B-2016-37154.pdf",
        RAW + "/fleet_press/BOE-B-2016-37154.txt",
        "2016-08-02",
        "BOE-B-2016-37154 (EMT tender, standard CNG buses)",
    ),
    "boe_2018": (
        "https://www.boe.es/boe/dias/2018/04/10/pdfs/BOE-B-2018-21333.pdf",
        RAW + "/fleet_press/BOE-B-2018-21333.txt",
        "2018-04-10",
        "BOE-B-2018-21333 (EMT tender, 460 CNG buses)",
    ),
    "man_2012": (
        "https://movilidadelectrica.com/la-emt-de-madrid-ejemplo-de-sostenibilidad/",
        RAW + "/fleet_press/me_emt_ejemplo.txt",
        "2012-10-24",
        "movilidadelectrica.com: EMT articulated CNG buses",
    ),
    "electrive_120": (
        "https://www.electrive.com/es/2026/03/31/emt-madrid-incorpora-120-autobuses-electricos-de-bateria/",
        RAW + "/fleet_press/electrive_120.txt",
        "2026-03-31",
        "electrive.com: EMT orders 120 battery buses",
    ),
    "electrive_fc": (
        "https://www.electrive.com/es/2023/03/24/el-emt-madrid-encarga-los-primeros-autobuses-fc-a-caetanobus",
        RAW + "/fleet_press/electrive_fc_2023.txt",
        "2023-03-24 (updated after delivery)",
        "electrive.com: EMT orders first fuel-cell buses",
    ),
    "sb_caetano": (
        "https://www.sustainable-bus.com/fuel-cell-bus/caetanobus-hydrogen-emt-madrid-delivery/",
        RAW + "/fleet_press/sb_caetano_delivery.txt",
        "not_shown (delivery reported for late December 2024)",
        "Sustainable Bus: CaetanoBus delivers hydrogen buses to EMT",
    ),
    "wiki_27": (
        "https://es.wikipedia.org/wiki/L%C3%ADnea_27_(EMT_Madrid)",
        RAW + "/wikipedia_emt_lines/rf_raw_linea_27.txt",
        "last edit 2026-10-14",
        "Wikipedia (es): Linea 27 (EMT Madrid)",
    ),
    "wiki_34": (
        "https://es.wikipedia.org/wiki/L%C3%ADnea_34_(EMT_Madrid)",
        RAW + "/wikipedia_emt_lines/rf_raw_linea_34.txt",
        "last edit 2026-10-17",
        "Wikipedia (es): Linea 34 (EMT Madrid)",
    ),
    "wiki_70": (
        "https://es.wikipedia.org/wiki/L%C3%ADnea_70_(EMT_Madrid)",
        RAW + "/wikipedia_emt_lines/rf_raw_linea_70.txt",
        "last edit 2026-11-09",
        "Wikipedia (es): Linea 70 (EMT Madrid)",
    ),
    "wiki_A": (
        "https://es.wikipedia.org/wiki/L%C3%ADnea_A_(EMT_Madrid)",
        RAW + "/wikipedia_emt_lines/rf_raw_linea_A.txt",
        "last edit 2026-10-04",
        "Wikipedia (es): Linea A (EMT Madrid)",
    ),
    "wiki_N18": (
        "https://es.wikipedia.org/wiki/L%C3%ADnea_N18_(EMT_Madrid)",
        RAW + "/wikipedia_emt_lines/rf_raw_linea_N18.txt",
        "last edit 2025-02-03",
        "Wikipedia (es): Linea N18 (EMT Madrid)",
    ),
    "wiki_N19": (
        "https://es.wikipedia.org/wiki/L%C3%ADnea_N19_(EMT_Madrid)",
        RAW + "/wikipedia_emt_lines/rf_raw_linea_N19.txt",
        "last edit 2026-08-01",
        "Wikipedia (es): Linea N19 (EMT Madrid)",
    ),
    "wiki_N21": (
        "https://es.wikipedia.org/wiki/L%C3%ADnea_N21_(EMT_Madrid)",
        RAW + "/wikipedia_emt_lines/rf_raw_linea_N21.txt",
        "last edit 2026-09-29",
        "Wikipedia (es): Linea N21 (EMT Madrid)",
    ),
    "wiki_19": (
        "https://es.wikipedia.org/wiki/L%C3%ADnea_19_(EMT_Madrid)",
        RAW + "/wikipedia_emt_lines/rf_raw_linea_19.txt",
        "last edit 2026-11-02",
        "Wikipedia (es): Linea 19 (EMT Madrid)",
    ),
    # --- added in the second session (14 Nov 2026, evening) ---
    "hidro_inaug": (
        DM
        + "el-ayuntamiento-pone-en-marcha-la-primera-hidrogenera-de-autobuses-de-europa-un-hito-en-la-"
        "descarbonizacion-del-transporte-publico/",
        RAW + "/fleet_press/hidrogenera_inaugura_2024.txt",
        "2024-11-18",
        "Ayuntamiento de Madrid press note: hydrogen station opened",
    ),
    "ted_90": (
        "https://ted.europa.eu/es/notice/809938-2025/pdf",
        RAW + "/fleet_tenders/ted_809938_2025.txt",
        "2025-12-05",
        "TED contract notice 809938-2025 (EMT, 90 standard electric buses, two lots)",
    ),
    "ted_carab27": (
        "https://ted.europa.eu/es/notice/94970-2026/pdf",
        RAW + "/fleet_tenders/ted_94970_2026.txt",
        "2026-02-10",
        "TED contract notice 94970-2026 (EMT, 27 charging points for articulated buses, Carabanchel)",
    ),
    "hye_award": (
        "https://www.hibridosyelectricos.com/autobuses/madrid-no-ha-aceptado-recurso-byd-se-gasta-79000000-en-120-"
        "autobuses-electricos-mercedes-otros-dos-fabricantes-europeos_85964_102.html",
        RAW + "/fleet_press/hye_byd_120_award.txt",
        "2026-03-26",
        "hibridosyelectricos.com: award of the 120 electric buses after the BYD appeal",
    ),
    "emt_news": (
        "https://www.emtmadrid.es/Noticias",
        RAW + "/fleet_press/emt_noticias_index.txt",
        "news index; each entry carries its own date",
        "EMT web page: news index",
    ),
    "rd1048": (
        "https://www.boe.es/buscar/act.php?id=BOE-A-2013-13767",
        RAW + "/fleet_costs/boe_rd_1048_2013.txt",
        "2013-12-30 (consolidated text)",
        "BOE: Real Decreto 1048/2013, article 25 (grid extension works)",
    ),
    "h2_central": (
        "https://hydrogen-central.com/madrid-municipal-transport-company-inaugurated-the-first-public-hydrogen-"
        "refuelling-station-for-buses-in-europe-cetil-dispensers-at-europes-first-public-hydrogen-station-for-buses/",
        RAW + "/fleet_press/hydrogen_central_2024.txt",
        "2024-12-04",
        "Hydrogen Central: Cetil dispensers at the EMT hydrogen station",
    ),
}
MITECO_URL = (
    "https://www.miteco.gob.es/content/dam/miteco/es/cambio-climatico/temas/mitigacion-politicas-y-medidas/"
    "calculadora_hc_tcm30-485617.xlsx"
)
MITECO_FILE = RAW + "/miteco/rf_calculadora_hc.xlsx"
MITECO_PUB = "2026-05-07 (calculator version V32)"
REE_NAT_URL = (
    "https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2"
    "?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year"
)
REE_PEN_URL = (
    REE_NAT_URL + "&geo_trunc=electric_system&geo_limit=peninsular&geo_ids=8741"
)
REE_GEN_URL = (
    "https://apidatos.ree.es/es/datos/generacion/estructura-generacion"
    "?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year"
)
REE_SERIES_URL = (
    "https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2"
    "?start_date=2021-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year"
)
REE_DIR = RAW + "/ree_emissions/"

_text_cache = {}
problems = []


def norm(s):
    s = s.replace(" ", " ").replace(" ", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip()


def raw_text(path):
    if path not in _text_cache:
        with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as fh:
            _text_cache[path] = norm(fh.read())
    return _text_cache[path]


def check_quote(table, key, quote):
    """Quote must be under 20 words and appear word for word in the saved raw text."""
    q = norm(quote)
    if len(q.split()) >= 20:
        problems.append("%s: quote has %d words: %s" % (table, len(q.split()), q[:60]))
    if q not in raw_text(S[key][1]):
        problems.append("%s: quote not found in %s: %s" % (table, S[key][1], q[:80]))


def src(key):
    url, path, pub, name = S[key]
    return {
        "source_name": name,
        "source_url": url,
        "published_date": pub,
        "accessed_date": ACCESSED,
        "raw_file": path,
    }


def write_csv(name, cols, rows, folder=OUT):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})
    print("wrote %-34s rows=%d" % (name, len(rows)))
    return path


# ---------------------------------------------------------------------------------------------
# 1. emission_factors.csv  (numbers read from the MITECO workbook and the REE API responses)
# ---------------------------------------------------------------------------------------------
def build_emission_factors():
    import openpyxl

    wb = openpyxl.load_workbook(
        os.path.join(ROOT, MITECO_FILE), read_only=True, data_only=True
    )
    rows = list(wb["10. Factores de emisión"].iter_rows(values_only=True))
    cell = lambda r, c: rows[r - 1][
        c
    ]  # r is the 1-based sheet row, c the 0-based column
    assert cell(115, 24) == 2025 and cell(115, 23) == 2024, "year header moved"
    assert cell(166, 4) == "CNG (kg)" and cell(168, 5) == "Autobuses (M2, M3)", (
        "CNG CO2e block moved"
    )
    assert (
        cell(262, 5).startswith("Autobuses (M2, M3)") and cell(209, 60) == "CO2 (kg/ud)"
    ), "CNG gas block moved"
    assert (
        cell(290, 5).startswith("Autobuses (M2, M3)") and cell(288, 4) == "CNG (km)"
    ), "CNG per-km block moved"
    assert str(cell(10, 4)).startswith("Gas natural (kWhPCS)"), "natural gas row moved"
    rev = list(wb["11. Revisiones calculadora"].iter_rows(values_only=True))
    version = [c for c in rev[3] if c is not None][0]
    assert version == "V32", "calculator version changed: %s" % version
    co2e_25, co2e_24 = cell(168, 24), cell(168, 23)
    co2_25, ch4_25, co2_24, ch4_24 = (
        cell(262, 60),
        cell(262, 61),
        cell(262, 57),
        cell(262, 58),
    )
    perkm_25 = cell(290, 24)
    ng_pcs = cell(10, 24)
    pcs_to_pci = 0.901  # stated in the workbook note, row 48
    note48 = str(cell(48, 4))
    assert "0,901" in note48, "PCS to PCI note changed"
    ng_pci = ng_pcs / pcs_to_pci
    lhv_kwh_kg = co2_25 / ng_pci

    def ree(fn):
        with open(os.path.join(ROOT, REE_DIR + fn), encoding="utf-8") as fh:
            d = json.load(fh)
        out = {
            inc["attributes"]["title"]: inc["attributes"]["values"]
            for inc in d["included"]
        }
        return out, d["data"]["attributes"].get("last-update", "")

    nat, nat_upd = ree("rf_ree_co2_2025_year_national.json")
    pen, _ = ree("rf_ree_co2_2025_year_peninsular.json")
    gen, _ = ree("rf_ree_generation_2025_year_national.json")
    ser, _ = ree("rf_ree_co2_2021_2025_year_national.json")
    f_nat = nat["tCO2 eq./MWh"][0]["value"]
    f_pen = pen["tCO2 eq./MWh"][0]["value"]
    t_nat = nat["Total tCO2 eq."][0]["value"]
    g_nat = gen["Generación total"][0]["value"]
    f_derived = t_nat / g_nat
    series = {v["datetime"][:4]: v["value"] for v in ser["tCO2 eq./MWh"]}
    ree_pub = "API last-update " + nat_upd[:10]

    # factor implied by the team's line dataset (cross-check only)
    implied = ""
    try:
        with open(
            os.path.join(ROOT, "FINAL BUSSES DATASET.csv"), encoding="utf-8", newline=""
        ) as fh:
            vals = []
            for r in csv.DictReader(fh):
                try:
                    km, t = float(r["daily_service_km"]), float(r["std12_bev_tco2_yr"])
                    if km > 0:
                        vals.append(t / (km * 1.30 / 0.90 * 365 / 1000.0))
                except (ValueError, KeyError):
                    pass
            vals.sort()
            implied = vals[len(vals) // 2] if vals else ""
    except OSError:
        pass

    sheet = "sheet '10. Factores de emisión'"
    m = {
        "source_url": MITECO_URL,
        "published_date": MITECO_PUB,
        "accessed_date": ACCESSED,
        "raw_file": MITECO_FILE,
    }
    rn = {
        "source_url": REE_NAT_URL,
        "published_date": ree_pub,
        "accessed_date": ACCESSED,
        "raw_file": REE_DIR + "rf_ree_co2_2025_year_national.json",
    }
    out = [
        dict(
            m,
            factor="cng_bus_ttw_co2e_per_kg (recommended for mandatory outputs)",
            value=co2e_25,
            unit="kg CO2e per kg CNG",
            boundary="Tank-to-wheel (tailpipe, Scope 1). Buses M2/M3. CO2 plus CH4 as CO2e; no N2O given for CNG buses. "
            "No upstream or methane-leak emissions.",
            year=2025,
            quote=sheet
            + ", section 2 A.1, row 168 'CNG (kg) / Autobuses (M2, M3)', column 2025",
            **{"class": "V"},
            notes="Given per kg, so no density or heating-value conversion is needed. 0.45 kg/km x %.3f = %.4f kg CO2e/km (standard); "
            "0.65 x %.3f = %.4f (articulated)."
            % (co2e_25, 0.45 * co2e_25, co2e_25, 0.65 * co2e_25),
        ),
        dict(
            m,
            factor="cng_bus_ttw_co2_only_per_kg (alternative)",
            value=co2_25,
            unit="kg CO2 per kg CNG",
            boundary="Tank-to-wheel, CO2 only. Buses M2/M3.",
            year=2025,
            quote=sheet
            + ", 'Factores de emisión por gases', row 262 'CNG (kg) / Autobuses (M2, M3)', CO2 2025",
            **{"class": "V"},
            notes="%.1f%% below the CO2e factor. Use if the team reads the brief's 'CO2 factor' as CO2 only."
            % (100 * (1 - co2_25 / co2e_25)),
        ),
        dict(
            m,
            factor="cng_bus_ttw_ch4_per_kg",
            value=ch4_25,
            unit="g CH4 per kg CNG",
            boundary="Tailpipe methane. Buses M2/M3.",
            year=2025,
            quote=sheet + ", 'Factores de emisión por gases', row 262, CH4 2025",
            **{"class": "V"},
            notes="Explains the gap between the CO2-only and CO2e factors: %.3f kg CO2e per kg."
            % (co2e_25 - co2_25),
        ),
        dict(
            m,
            factor="cng_bus_ttw_co2e_per_kg_previous_year",
            value=co2e_24,
            unit="kg CO2e per kg CNG",
            boundary="Same as the 2025 factor.",
            year=2024,
            quote=sheet + ", row 168, column 2024",
            **{"class": "V"},
            notes="CO2 only %.3f, CH4 %.3f g/kg. Sensitivity value." % (co2_24, ch4_24),
        ),
        dict(
            m,
            factor="cng_bus_ttw_co2e_per_km_miteco_average (cross-check)",
            value=perkm_25,
            unit="kg CO2e per km",
            boundary="Tank-to-wheel, average CNG bus in the Spanish inventory. Not used in mandatory outputs.",
            year=2025,
            quote=sheet
            + ", section 2 A.2, row 290 'CNG (km) / Autobuses (M2, M3)', column 2025",
            **{"class": "V"},
            notes="Brief's 0.45 kg/km x %.3f = %.3f kg CO2e/km, %.0f%% above this MITECO average. The fixed consumption is on the high side."
            % (co2e_25, 0.45 * co2e_25, 100 * (0.45 * co2e_25 / perkm_25 - 1)),
        ),
        dict(
            m,
            factor="natural_gas_co2_per_kwh_pcs",
            value=ng_pcs,
            unit="kg CO2 per kWh (higher heating value, PCS)",
            boundary="Combustion in stationary plant, CO2e column of the calculator.",
            year=2025,
            quote=sheet + ", section 1, row 10 'Gas natural (kWhPCS)*', column 2025",
            **{"class": "V"},
            notes="Conversion note in the workbook (row 48): 'Para el paso de PCS a PCI se utiliza el factor de conversión de 0,901'.",
        ),
        dict(
            m,
            factor="natural_gas_co2_per_kwh_pci (conversion shown)",
            value=round(ng_pci, 5),
            unit="kg CO2 per kWh (lower heating value, PCI)",
            boundary="Derived: %.3f / 0.901." % ng_pcs,
            year=2025,
            quote="derived from rows 10 and 48 of " + sheet,
            **{"class": "D"},
            notes="Only used to check the per-kg factor.",
        ),
        dict(
            m,
            factor="cng_implied_lower_heating_value (consistency check)",
            value=round(lhv_kwh_kg, 2),
            unit="kWh per kg CNG",
            boundary="Derived: %.3f kg CO2/kg divided by %.4f kg CO2/kWh PCI. Equals %.1f MJ/kg."
            % (co2_25, ng_pci, lhv_kwh_kg * 3.6),
            year=2025,
            quote="derived from rows 262, 10 and 48 of " + sheet,
            **{"class": "D"},
            notes="Plausible for natural gas, so the per-kg and per-kWh factors agree. No density is needed.",
        ),
        dict(
            rn,
            factor="electricity_generation_co2e_national_2025 (recommended for mandatory outputs)",
            value=f_nat,
            unit="t CO2e per MWh generated",
            boundary="Spain national (peninsula, Balearic and Canary Islands, Ceuta, Melilla). "
            "Production-based: emissions of non-renewable generation divided by total generation. Annual average.",
            year=2025,
            quote="REE API 'Emisiones y factor de emisión de CO2 en generación no renovables', series 'tCO2 eq./MWh', 2025",
            **{"class": "V"},
            notes="Equals %.1f g CO2e per kWh. Grid losses are not included; the brief's 90%% covers charger losses only."
            % (1000 * f_nat),
        ),
        dict(
            rn,
            factor="electricity_generation_co2e_national_2025_recomputed (cross-check)",
            value=round(f_derived, 6),
            unit="t CO2e per MWh generated",
            boundary="Derived: %.0f t CO2e / %.0f MWh total generation."
            % (t_nat, g_nat),
            year=2025,
            quote="REE API series 'Total tCO2 eq.' and 'Generación total', 2025",
            source_url=REE_GEN_URL,
            raw_file=REE_DIR + "rf_ree_generation_2025_year_national.json",
            **{"class": "D"},
            notes="Matches the published factor to %.6f." % abs(f_derived - f_nat),
        ),
        dict(
            rn,
            factor="electricity_generation_co2e_peninsular_2025 (alternative boundary)",
            value=f_pen,
            unit="t CO2e per MWh generated",
            boundary="Peninsular system only. Production-based. Annual average.",
            year=2025,
            quote="REE API same indicator with geo_limit=peninsular, series 'tCO2 eq./MWh', 2025",
            source_url=REE_PEN_URL,
            raw_file=REE_DIR + "rf_ree_co2_2025_year_peninsular.json",
            **{"class": "V"},
            notes="%.1f%% below the national factor. Madrid is on the peninsular system; the brief asks for the Spanish factor."
            % (100 * (1 - f_pen / f_nat)),
        ),
    ]
    for y in ("2021", "2022", "2023", "2024"):
        out.append(
            dict(
                rn,
                factor="electricity_generation_co2e_national_%s (context)" % y,
                value=series[y],
                unit="t CO2e per MWh generated",
                boundary="Spain national. Production-based. Annual average.",
                year=int(y),
                quote="REE API series 'tCO2 eq./MWh', %s" % y,
                source_url=REE_SERIES_URL,
                raw_file=REE_DIR + "rf_ree_co2_2021_2025_year_national.json",
                **{"class": "V"},
                notes="Shows year-to-year movement; 2025 is above 2024.",
            )
        )
    if implied != "":
        out.append(
            dict(
                factor="electricity_factor_implied_by_team_line_dataset (cross-check)",
                value=round(implied, 6),
                unit="t CO2e per MWh",
                boundary="Back-calculated from std12_bev_tco2_yr in FINAL BUSSES DATASET.csv.",
                year=2025,
                source_url="not_applicable (local file)",
                quote="median of std12_bev_tco2_yr / (daily_service_km x 1.30 / 0.90 x 365 / 1000)",
                published_date="",
                accessed_date=ACCESSED,
                raw_file="FINAL BUSSES DATASET.csv",
                **{"class": "D"},
                notes="Differs from the REE value by %.3f%%. Same series, likely an earlier or rounded reading."
                % (100 * (implied / f_nat - 1)),
            )
        )
    cols = [
        "factor",
        "value",
        "unit",
        "boundary",
        "year",
        "source_url",
        "quote",
        "class",
        "published_date",
        "accessed_date",
        "raw_file",
        "notes",
    ]
    write_csv("emission_factors.csv", cols, out)
    return {
        "co2e_25": co2e_25,
        "co2_25": co2_25,
        "f_nat": f_nat,
        "f_pen": f_pen,
        "perkm_25": perkm_25,
    }


# ---------------------------------------------------------------------------------------------
# 2. fleet_published_totals.csv
# ---------------------------------------------------------------------------------------------
def build_fleet_totals():
    hist = {}
    p = os.path.join(OUT, "fleet_history_crosscheck.csv")
    with open(p, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            hist[r["as_of_date"]] = r
    h25, h20 = hist["2025-12-31"], hist["2020-12-31"]
    T = [
        (
            "principales",
            "2025-12-31",
            2150,
            "",
            "",
            "",
            "",
            "V",
            "Opera una flota de 2.150 autobuses y 72 vehículos de ayuda a la movilidad.",
            "No split by technology on this page. The page labels its figures 31 Dec 2025, but 2,150 is the register count from 7 March 2026 "
            "onward, after 60 CNG buses of 2010-2012 left service between 9 Jan and 6 Mar 2026 (2,210 - 60 = 2,150; class D). "
            "The same 2,150 is on 'Nuestra flota' dated 30 July 2026. Do not use it as the 31 Dec 2025 baseline. Same page, useful for "
            "the km check in M7: 229 lines, 'Recorre 101.903.622,714 de kilómetros', 512,028,994 passengers.",
        ),
        (
            "cuentas_2025",
            "2025-12-31",
            2239,
            456,
            10,
            1773,
            "",
            "V",
            "a finales de 2025 había 456 autobuses eléctricos (frente a 428 en 2024), diez de hidrógeno y 1.773",
            "The note gives no total; 2,239 is the sum 456+10+1,773 (class D). This is the March 2026 accounts communication named in the brief. "
            "It is 29 above the register (4 electric, 25 CNG). The accounts also show 428 electric at end 2024 against 380 in the register, "
            "so they appear to count buses owned, including units delivered but not yet in service or withdrawn but not yet written off "
            "(interpretation, class A).",
        ),
        (
            "folleto",
            "2025-12-31",
            2210,
            "",
            "",
            "",
            "",
            "V",
            "2210 autobuses",
            "Leaflet header 'Datos 31/12/2025'. Equals the count of active vehicles in the EMT fleet-history dataset on that date.",
        ),
        (
            "licita_120",
            "2025-12-03",
            2215,
            452,
            "",
            "",
            "",
            "V",
            "que representan un 20,41 % del total de los 2.215 autobuses municipales de Madrid",
            "452 electric = 20.41% of 2,215. Hydrogen not counted in the 452. The register shows 2,215 on 30 June 2025 and 2,210 on "
            "3 Dec 2025, so the note used a mid-2025 total (class D).",
        ),
        (
            "nuestra_flota",
            "2026-07-30",
            2150,
            452,
            10,
            1688,
            "",
            "V",
            "Autobuses en explotación ............................... 2.150 vehículos",
            "Counts derived from the published shares 21.02% / 0.47% / 78.51% of 2,150 (class D). 'Articulado 18 metros' 3.91% = 84 buses. "
            "Seven months after the baseline date; shown for reconciliation.",
        ),
        (
            "sanchinarro_114",
            "2026-03-29",
            "",
            452,
            "",
            "",
            "",
            "V",
            "para los 452 autobuses 100 % eléctricos de los que dispone en su flota",
            "No total given. 313 charging points in service on that date.",
        ),
        (
            "incorpora_120",
            "2026-03-30",
            "",
            452,
            "",
            "",
            "",
            "V",
            "que ya cuenta con 452 autobuses 100 % eléctricos",
            "No total given.",
        ),
        (
            "electrive_120",
            "2026-03-31",
            "",
            452,
            "",
            "",
            "",
            "V",
            "La flota de la EMT de Madrid ya incluye 452 autobuses eléctricos de batería",
            "Trade press repeating the EMT figure.",
        ),
        (
            "flota_450",
            "2025-07-02",
            "",
            450,
            "",
            "",
            "",
            "V",
            "la empresa municipal ha superado ya los 450 autobuses cero emisiones",
            "'More than 450', about 20% of the fleet. Also says about 2,000 buses run daily (buses in service, not fleet).",
        ),
        (
            "lineas_40",
            "2025-03-24",
            "",
            432,
            "",
            "",
            "",
            "V",
            "la empresa municipal ya cuenta con 432 autobuses eléctricos en su flota",
            "17.5% of the fleet on that date; EMT expected 463 by end of 2025 (outcome: 452 to 456).",
        ),
        (
            "carabanchel_ref",
            "2024-08-26",
            2106,
            338,
            "",
            1768,
            "",
            "V",
            "de los 2.106 autobuses que componen la flota municipal, 338 son vehículos 100 % eléctricos",
            "Context, mid 2024. CNG = remainder (class D).",
        ),
        (
            "carabanchel_118",
            "2024-03-18",
            2100,
            276,
            "",
            1824,
            "",
            "V",
            "de los 2.100 autobuses que componen la flota municipal, 276 son vehículos 100 % eléctricos",
            "Context, early 2024.",
        ),
        (
            "ultimos_gnc",
            "2023-08-29",
            2038,
            222,
            "",
            1811,
            5,
            "V",
            "La totalidad de la flota municipal se compone de 2.038 autobuses",
            "Context. 'other' = 5 plug-in CNG hybrids. These five units appear twice (as EL and GN) in the fleet-history dataset until Aug 2023.",
        ),
    ]
    check_quote(
        "fleet_published_totals", "principales", "Recorre 101.903.622,714 de kilómetros"
    )
    check_quote(
        "fleet_published_totals",
        "principales",
        "Explota una red de 229 líneas de autobús",
    )
    out = []
    for key, date, tot, el, h2, cng, other, cl, quote, notes in T:
        check_quote("fleet_published_totals", key, quote)
        out.append(
            dict(
                src(key),
                as_of_date=date,
                total_buses=tot,
                electric=el,
                hydrogen=h2,
                cng=cng,
                other=other,
                quote=quote,
                notes=notes,
                **{"class": cl},
            )
        )
    out.insert(
        3,
        dict(
            as_of_date="2025-12-31",
            total_buses=h25["total_unique"],
            electric=h25["electric"],
            hydrogen=h25["hydrogen"],
            cng=h25["cng"],
            other=h25["other"],
            source_name="EMT open data: fleet history (vehicles.csv), counted by research-fleet",
            source_url="https://datos.emtmadrid.es/api/3/action/package_show?id=historico-de-flota-de-autobuses",
            quote="count of vehicleId with dateIni <= 2025-12-31 < dateEnd, by fuelType (EL, H, GN)",
            published_date="",
            accessed_date=ACCESSED,
            raw_file="vehicles.csv (same bytes as pipeline/evidence/data_raw/fleet/vehicles.csv)",
            notes="Cross-check only; NB1 owns the baseline. Articulated (typeCapacity 02): %s, all CNG. "
            "Zero-emission stock 31 Dec 2020: %s if the five plug-in CNG hybrids coded EL are counted, %s if not."
            % (
                h25["articulated_18m"],
                h20["electric"],
                h20["electric_excl_two_fuel_ids"],
            ),
            **{"class": "D"},
        ),
    )
    # register snapshots on the dates of the other published totals (written by rf_fleet_crosscheck.py)
    snap_notes = {
        "2025-06-30": "Matches the 2,215 quoted in the December 2025 tender note.",
        "2026-03-31": "Matches the 2,150 on 'Principales cifras' and 'Nuestra flota'. 60 CNG buses left between 9 Jan and 6 Mar 2026; "
        "no bus entered. The 40 buses lent to Burgos on 24 Apr 2026 do not change the register count.",
    }
    try:
        with open(
            os.path.join(OUT, "fleet_register_snapshots.csv"),
            encoding="utf-8",
            newline="",
        ) as fh:
            for r in csv.DictReader(fh):
                if r["as_of_date"] in snap_notes:
                    out.append(
                        dict(
                            as_of_date=r["as_of_date"],
                            total_buses=r["total_unique"],
                            electric=r["electric"],
                            hydrogen=r["hydrogen"],
                            cng=r["cng"],
                            other=0,
                            source_name="EMT open data: fleet history (vehicles.csv), counted by research-fleet",
                            source_url="https://datos.emtmadrid.es/api/3/action/package_show?id=historico-de-flota-de-autobuses",
                            quote="count of vehicleId with dateIni <= date < dateEnd, by fuelType (EL, H, GN)",
                            published_date="",
                            accessed_date=ACCESSED,
                            raw_file="vehicles.csv (same bytes as pipeline/evidence/data_raw/fleet/vehicles.csv)",
                            notes="Reconciliation row. " + snap_notes[r["as_of_date"]],
                            **{"class": "D"},
                        )
                    )
    except OSError:
        problems.append(
            "fleet_published_totals: fleet_register_snapshots.csv missing; run rf_fleet_crosscheck.py first"
        )
    cols = [
        "as_of_date",
        "total_buses",
        "electric",
        "hydrogen",
        "cng",
        "other",
        "source_name",
        "source_url",
        "quote",
        "class",
        "published_date",
        "accessed_date",
        "raw_file",
        "notes",
    ]
    write_csv("fleet_published_totals.csv", cols, out)
    return hist


# ---------------------------------------------------------------------------------------------
# 3. announced_plans.csv
# ---------------------------------------------------------------------------------------------
def build_plans():
    P = [
        # key, item, n_buses, technology, bus_size, delivery_year, value_eur, class, quote, notes
        (
            "licita_120",
            "Tender announced: 90 standard electric buses in two lots (50 + 40), no chargers",
            90,
            "battery-electric",
            "12 m",
            "2026-2027 (last quarter 2026 to March 2027)",
            55350000,
            "V",
            "El precio máximo por unidad es de 615.000 euros",
            "Value = 90 x 615,000 (class D); the note rounds it to 55.3 million, ex VAT.",
        ),
        (
            "licita_120",
            "Tender announced: 30 articulated electric buses, one lot, for line 34 and Carabanchel depot",
            30,
            "battery-electric",
            "18 m",
            "2026-2027 (end 2026 to mid January 2027)",
            24000000,
            "V",
            "El precio máximo por vehículo será de 800.000 euros",
            "Ex VAT. Minimum range in the specification: 320 km (400 km for standard).",
        ),
        (
            "incorpora_120",
            "Contract awarded: 50 Irizar ieBus, to Sanchinarro depot",
            50,
            "battery-electric",
            "12 m",
            "2026-2027 (this year and first half of 2027)",
            30750000,
            "V",
            "por importe de hasta 30,75 millones de euros (sin IVA)",
            "615,000 per bus, equal to the tender ceiling.",
        ),
        (
            "incorpora_120",
            "Contract awarded: 40 Mercedes-Benz eCitaro, to Fuencarral depot",
            40,
            "battery-electric",
            "12 m",
            "2026-2027 (this year and first half of 2027)",
            24600000,
            "V",
            "por un importe de hasta 24,6 millones de euros (sin IVA)",
            "615,000 per bus.",
        ),
        (
            "incorpora_120",
            "Contract awarded: 30 Solaris Urbino 18, to Carabanchel depot for line 34. First electric articulated buses",
            30,
            "battery-electric",
            "18 m",
            "2026-2027 (this year and first half of 2027)",
            24000000,
            "V",
            "por un precio de hasta 24 millones de euros (sin IVA)",
            "800,000 per bus.",
        ),
        (
            "incorpora_120",
            "Stated target: more than 25% of the fleet electric in 2027",
            "",
            "battery-electric",
            "other",
            "2027",
            "",
            "V",
            "EMT Madrid superará el 25 % de flota eléctrica en 2027",
            "452 + 120 = 572 buses; 25.9% of 2,210.",
        ),
        (
            "presupuesto_2026",
            "Budget 2026: purchase of 70 electric buses, to pass 500 zero-emission buses",
            70,
            "battery-electric",
            "other",
            "2026",
            47700000,
            "V",
            "adquisición de 70 nuevos autobuses eléctricos, por un importe de 47,7 millones de euros",
            "Budget line, not a delivery count. Overlaps with the 120-bus contract. The fleet-history dataset shows no electric bus entering "
            "service between June 2025 and its last record (September 2026).",
        ),
        (
            "presupuesto_2027",
            "Budget 2027: purchase of 65 electric buses, to reach almost 600 zero-emission buses (close to 30%)",
            65,
            "battery-electric",
            "other",
            "2027",
            34300000,
            "V",
            "adquisición de 65 autobuses eléctricos por un importe de 34,3 millones de euros",
            "70 + 65 = 135 buses in 2026-2027, of which 120 are contracted. 462 + 135 = 597, which matches 'almost 600'.",
        ),
        (
            "cuentas_2025",
            "Delivered in 2025: 28 electric buses",
            28,
            "battery-electric",
            "other",
            "2025",
            15100000,
            "V",
            "en 2025 se incorporaron 28 autobuses eléctricos a la flota, con una inversión total de 15,1 millones de euros",
            "539,286 per bus (class D). The accounts count 428 electric at end 2024 and 456 at end 2025.",
        ),
        (
            "cuentas_2024",
            "Purchased in 2024: 159 buses",
            159,
            "not stated (zero-emission; may include the 10 hydrogen buses)",
            "other",
            "2024",
            87400000,
            "V",
            "la compra de 159 autobuses por un importe de 87,4 millones de euros",
            "Technology split not given in the note. 549,686 per bus on average (class D). The register shows 115 electric buses entering "
            "service in 2024 and 73 electric plus 10 hydrogen in 2025, so part of the 159 entered service in 2025.",
        ),
        (
            "mayor_flota",
            "Contract awarded: 100 electric buses (50 BYD and 30 Solaris 12 m; 20 Solaris midibuses 9.3 m)",
            100,
            "battery-electric",
            "12 m (80) and other (20 midibuses)",
            "2024 (March to December)",
            54845000,
            "V",
            "La adjudicación de este centenar de autobuses asciende a 54.845.000 euros",
            "Published December 2023, delivered in 2024-2025. Next Generation EU grant of 200,000 per bus.",
        ),
        (
            "lineas_40",
            "Stated plan (March 2025): 463 electric buses and 25% electric share by end of 2025; six more lines to electrify in 2025",
            463,
            "battery-electric",
            "other",
            "2025",
            "",
            "V",
            "una cifra que alcanzará las 463 unidades a finales del presente año",
            "Outcome: 452 (fleet register) or 456 (accounts) and about 21%. Five more lines were electrified, not six. The plan was missed.",
        ),
        (
            "ultimos_gnc",
            "Stated policy: no more CNG purchases; only electric and green-hydrogen buses from August 2023",
            "",
            "policy",
            "other",
            "",
            "",
            "V",
            "Las próximas adjudicaciones se centrarán, exclusivamente, en autobuses 100 % eléctricos",
            "Basis for S0 buying no CNG buses.",
        ),
        (
            "ultimos_gnc",
            "Stated target (August 2023): 100% zero-emission fleet in 2033; 25% electric in 2025",
            "",
            "zero-emission target",
            "other",
            "2033",
            "",
            "V",
            "en 2033 el 100 % de los autobuses de la EMT sea de cero emisiones",
            "Quoted from the mobility councillor. Three years later than the brief's S1 date.",
        ),
        (
            "carabanchel_ref",
            "Stated target (August 2024): whole fleet zero-emission in 2030; 25% electric in 2025",
            "",
            "zero-emission target",
            "other",
            "2030",
            "",
            "V",
            "en 2030 toda la flota será cero emisiones",
            "Conflicts with the 2033 date given in August 2023. Neither date is backed by a published purchase schedule.",
        ),
        (
            "mcd204",
            "EMT planning table (city digital-project sheet): electric 429 / 529 / 629 / 729 and hydrogen 10 / 10 / 20 / 20 for "
            "2024 / 2025 / 2026 / 2027; fleet 2,100. Milestone: 100% electric fleet in 2030",
            729,
            "battery-electric plus hydrogen",
            "other",
            "2027",
            "",
            "V",
            "Año 2030, el 100% de su flota será eléctrica.",
            "Plan pace is +100 electric per year. Actual end-2025 electric stock is 452 to 456 against 529 planned: about 75 behind. "
            "Table text: 'Eléctrico 81 179 254 329 429 529 629 729'.",
        ),
        (
            "hidrogenera",
            "Hydrogen: station built for 10 buses, can be extended to 20",
            10,
            "hydrogen fuel-cell",
            "12 m",
            "2024-2025",
            "",
            "V",
            "puedan repostar los 10 autobuses (con posibilidad de ampliar la capacidad hasta 20 vehículos)",
            "The 10 CaetanoBus H2.City Gold were delivered in late December 2024 and entered the fleet register in February-March 2025. "
            "No tender for more hydrogen buses was found.",
        ),
        (
            "sanchinarro_114",
            "Depot capacity: 114 inverted-pantograph charging points at Sanchinarro; 8 MW main connection plus 5 MW backup",
            114,
            "charging positions",
            "other",
            "2027 (12 months after the works licence)",
            12581413.59,
            "V",
            "El plazo estimado de ejecución de las obras es de 12 meses",
            "Not a bus purchase. Sets how many electric buses Sanchinarro can host. Ex VAT.",
        ),
        (
            "presupuesto_2026",
            "Depot capacity: 27 new pantograph points at Carabanchel and 115 at Sanchinarro in the 2026 budget",
            142,
            "charging positions",
            "other",
            "2026-2027",
            78400000,
            "V",
            "donde se instalarán 27 nuevos puntos de recarga por pantógrafo invertido",
            "Not a bus purchase. The 78.4 million is the whole 'sustainable infrastructure' budget line, not only these chargers.",
        ),
        (
            "elipa",
            "Depot capacity: new La Elipa depot for 318 electric buses (20 of them articulated), 318 pantographs, substation up to 20 MW",
            318,
            "charging positions",
            "12 m (298) and 18 m (20)",
            "2029 (32 months from contract signature after 30 Sep 2026)",
            112119303,
            "V",
            "dispone de un plazo máximo de 32 meses desde la fecha de formalización del contrato",
            "Not a bus purchase. Opening year is derived (class D): award 30 Sep 2026 + 32 months = mid 2029 at the earliest. Ex VAT.",
        ),
        (
            "lastablas",
            "Depot capacity: Las Tablas depot project for 620 buses; design contract only, 12 months",
            620,
            "charging positions",
            "other",
            "not_found (no construction date published)",
            1665065.62,
            "V",
            "tendrá un aforo de 620 autobuses de EMT Madrid",
            "Not a bus purchase. Value is the design budget, ex VAT. Replaces Fuencarral depot. Do not treat as available before 2030.",
        ),
        # --- added in the second session ---
        (
            "ted_90",
            "Tender notice (TED): lot 1, 50 standard electric buses, 30 to be delivered in 2026 and 20 in 2027",
            50,
            "battery-electric",
            "12 m",
            "2026 (30) and 2027 (20)",
            36900000,
            "V",
            "con entrega de 30 vehículos en 2026 y 20 en 2027",
            "Contractual delivery split. Value is the notice's estimated value ex VAT (738,000 per bus, 1.2 x the 615,000 ceiling; it "
            "includes possible modifications). Notice text: 'Suministro no sujeto a fondos europeos', so no EU grant on these buses.",
        ),
        (
            "ted_90",
            "Tender notice (TED): lot 2, 40 standard electric buses, 20 to be delivered in 2026 and 20 in 2027",
            40,
            "battery-electric",
            "12 m",
            "2026 (20) and 2027 (20)",
            29520000,
            "V",
            "con entrega de 20 vehículos en 2026 y 20 en 2027",
            "Standard buses by contract: 50 in 2026 and 40 in 2027. The 30 articulated buses are a separate procedure "
            "(end 2026 to mid January 2027); its TED notice was not found.",
        ),
        (
            "hye_award",
            "Delivery schedule after the award (trade press): first buses in service November 2026, about 70 by year end, "
            "rest during 2027",
            120,
            "battery-electric",
            "12 m (90) and 18 m (30)",
            "2026 (about 70) and 2027 (about 50)",
            79350000,
            "V",
            "Las primeras unidades deberían comenzar a circular en noviembre de 2026",
            "The tender was halted for several weeks by an appeal from BYD, which was then excluded. 'About 70 by year end' matches the "
            "70 buses in the 2026 budget. No arrival had been reported by 14 Nov 2026 (searched city and EMT news, trade press).",
        ),
        (
            "hidro_inaug",
            "Stated target (November 2024, mayor): the 2,000 buses in daily service zero-emission in 2030",
            "",
            "zero-emission target",
            "other",
            "2030",
            "",
            "V",
            "en 2030, los 2.000 autobuses que circulan por las calles de Madrid serán cero emisiones",
            "Third statement of a 2030 date (also August 2024 and the 2024 planning sheet). No purchase schedule behind it.",
        ),
        (
            "hidro_inaug",
            "Hydrogen: station opened 18 Nov 2024; built to refuel ten buses 'in a first phase'",
            10,
            "hydrogen fuel-cell",
            "12 m",
            "2024-2025",
            "",
            "V",
            "puedan repostar, en una primera fase, un total de diez autobuses",
            "No second phase has been tendered or budgeted (2026 and 2027 budget notes mention electric buses only).",
        ),
        (
            "emt_news",
            "Financing: EIB loan of 50 million for the zero-emission fleet; project covers 250 electric and 10 hydrogen buses",
            260,
            "battery-electric (250) and hydrogen (10)",
            "other",
            "2023-2025 (purchases already made; inference)",
            50000000,
            "V",
            "el proyecto contempla la compra de 250 autobuses eléctricos y diez de hidrógeno",
            "Loan amount, not bus value. Entry dated 02/07/2024 in the EMT news index. It finances purchases, it is not a new order.",
            "2024-07-02",
        ),
        (
            "ted_carab27",
            "Depot capacity: works for 27 charging points for articulated electric buses at Carabanchel (tender, 8 months)",
            27,
            "charging positions",
            "18 m",
            "2026-2027",
            9534507.01,
            "V",
            "27 puntos de recarga eléctrica para autobuses articulados en el C.O. Carabanchel",
            "Not a bus purchase. Estimated value ex VAT. These 27 points serve the 30 articulated buses for line 34. Award not found.",
        ),
    ]
    check_quote("announced_plans", "ted_90", "Suministro no sujeto a fondos europeos")
    check_quote(
        "announced_plans",
        "hye_award",
        "alrededor de 70 autobuses, deberá estar operativa antes de que finalice el año",
    )
    check_quote(
        "announced_plans", "hye_award", "Tras varias semanas paralizado por un recurso"
    )
    out = []
    for row in P:
        key, item, n, tech, size, year, value, cl, quote, notes = row[:10]
        check_quote("announced_plans", key, quote)
        d = src(key)
        if len(row) > 10:
            d["published_date"] = row[10]
        out.append(
            dict(
                d,
                item=item,
                n_buses=n,
                technology=tech,
                bus_size=size,
                expected_delivery_year=year,
                value_eur=value,
                quote=quote,
                notes=notes,
                **{"class": cl},
            )
        )
    out.sort(key=lambda r: r["published_date"][:10], reverse=True)
    cols = [
        "published_date",
        "item",
        "n_buses",
        "technology",
        "bus_size",
        "expected_delivery_year",
        "value_eur",
        "source_url",
        "quote",
        "class",
        "source_name",
        "accessed_date",
        "raw_file",
        "notes",
    ]
    write_csv("announced_plans.csv", cols, out)


# ---------------------------------------------------------------------------------------------
# 4. articulated_lines.csv
# ---------------------------------------------------------------------------------------------
def build_articulated(hist):
    art25 = hist["2025-12-31"]["articulated_18m"]
    A = [
        # line, key, evidence, quote, date, reliability, class, notes
        (
            "34",
            "licita_120",
            "Official: the 30 articulated electric buses of the 2025 tender are bought for line 34",
            "Los 30 buses articulados de esta adjudicación se destinarán a la línea 34 (Cibeles-Las Águilas)",
            "2025-12-03",
            "high",
            "V",
            "About future electric buses, but it shows line 34 is run with 18 m buses from Carabanchel depot.",
        ),
        (
            "34",
            "incorpora_120",
            "Official: award note repeats the assignment to line 34 and Carabanchel",
            "concretamente a la flota de la línea 34 (Cibeles-Las Águilas)",
            "2026-03-30",
            "high",
            "V",
            "",
        ),
        (
            "34",
            "wiki_34",
            "Crowd-sourced: line article says it is served with articulated buses; fleet field 'Citaro C2G GNC'",
            "Se sirve con autobuses articulados.",
            "2026-10-17",
            "medium",
            "P",
            "Wikipedia; consistent with the official notes.",
        ),
        (
            "27",
            "wiki_27",
            "Crowd-sourced: line article says it uses 18 m articulated buses; fleet field 'MAN NG/313-F GNC'",
            "empleando para ello autobuses articulados de 18 metros",
            "2026-10-14",
            "medium",
            "P",
            "The fleet-history dataset still has 31 'MAN 313GNC-ART' buses active on 31 Dec 2025.",
        ),
        (
            "27",
            "man_2012",
            "Trade press 2012: the first 14 articulated CNG buses (MAN NG-313F) were bought for line 27",
            "14 autobuses del modelo MAN articulado NG-313F GNC que circularán en la línea 27",
            "2012-10-24",
            "medium",
            "V",
            "Old, but the same model is still in the fleet and the 2026 Wikipedia text agrees.",
        ),
        (
            "70",
            "wiki_70",
            "Crowd-sourced: infobox fleet field names the articulated Citaro (C2G) only; no sentence in the text",
            "flota=Mercedes-Benz Citaro C2G GNC",
            "2026-11-09",
            "low",
            "P",
            "Weak. No official source found. Lines 27 + 34 + 70 have 66 peak buses against %s articulated buses in the fleet, "
            "so a third articulated line is plausible." % art25,
        ),
        (
            "A",
            "wiki_A",
            "Crowd-sourced: articulated buses mixed with standard ones since September 2026",
            "Desde septiembre de 2026 empezó a operar, intercalados con los buses sencillos, buses articulados.",
            "2026-10-04",
            "low",
            "P",
            "After the 31 Dec 2025 baseline and mixed operation. Do not treat as predominantly articulated.",
        ),
        (
            "N18",
            "wiki_N18",
            "Crowd-sourced: articulated buses only on Friday, Saturday and holiday-eve nights",
            "la línea está dotada con autobuses articulados, en vez de los habituales autobuses estándar",
            "2025-02-03",
            "low",
            "P",
            "Part-time use. Predominant type stays Standard.",
        ),
        (
            "N19",
            "wiki_N19",
            "Crowd-sourced: articulated buses only on Friday, Saturday and holiday-eve nights",
            "la línea está dotada con autobuses articulados, en vez de los habituales autobuses estándar",
            "2026-08-01",
            "low",
            "P",
            "Part-time use. Predominant type stays Standard.",
        ),
        (
            "N21",
            "wiki_N21",
            "Crowd-sourced: articulated buses only on Friday, Saturday and holiday-eve nights",
            "la línea está dotada con autobuses articulados, en vez de los habituales autobuses estándar",
            "2026-09-29",
            "low",
            "P",
            "Part-time use. Predominant type stays Standard.",
        ),
        (
            "34",
            "ted_carab27",
            "Official tender: 27 charging points for articulated buses at Carabanchel, the depot named for line 34",
            "27 puntos de recarga eléctrica para autobuses articulados en el C.O. Carabanchel",
            "2026-02-10",
            "high",
            "V",
            "Confirms the depot side of the line 34 / Carabanchel link given in the brief.",
        ),
        (
            "SE (Metro L6 replacement)",
            "emt_news",
            "Official: up to 20 articulated buses on the free replacement lines for Metro line 6, "
            "6 Sept 2025 to January 2026",
            "con una asignación de flota que alcanzará un máximo de 53 autobuses —20 de ellos articulados—",
            "2025-09-04",
            "high",
            "V",
            "Temporary service, not a regular line. On 31 Dec 2025 up to 20 of the %s articulated buses were here, leaving about %d for "
            "regular lines. Entry dated 04/09/2025 in the EMT news index."
            % (art25, int(art25) - 20),
        ),
        (
            "19",
            "wiki_19",
            "Negative evidence: articulated only for some years in the 1990s",
            "estuvo servida por vehículos articulados de 18 metros, en lugar de autobuses estándar",
            "2026-11-02",
            "not_current",
            "P",
            "Listed so that nobody reads the Wikipedia hit as current evidence.",
        ),
        (
            "FLEET",
            "nuestra_flota",
            "Fleet level: share of 18 m articulated buses in the EMT fleet",
            "Articulado 18 metros............ 3,91%",
            "2026-07-30",
            "high",
            "V",
            "3.91%% of 2,150 = 84 buses. The fleet-history dataset gives %s articulated buses on 31 Dec 2025 (31 MAN, 54 Mercedes), all CNG. "
            "This caps how many lines can be articulated." % art25,
        ),
    ]
    out = []
    for line, key, ev, quote, date, rel, cl, notes in A:
        check_quote("articulated_lines", key, quote)
        d = src(key)
        if key == "emt_news":
            d["published_date"] = date
        out.append(
            dict(
                d,
                line_id=line,
                evidence=ev,
                quote=quote,
                date=date,
                reliability=rel,
                notes=notes,
                **{"class": cl},
            )
        )
    cols = [
        "line_id",
        "evidence",
        "source_url",
        "quote",
        "date",
        "reliability",
        "class",
        "source_name",
        "accessed_date",
        "raw_file",
        "notes",
    ]
    write_csv("articulated_lines.csv", cols, out)


# ---------------------------------------------------------------------------------------------
# 5. ze_lines_2025.csv
# ---------------------------------------------------------------------------------------------
def build_ze_lines():
    G = {  # group -> (source key, framing statement, year fully zero-emission)
        "2008": (
            "lineas_40",
            "Las pioneras en la escalada eléctrica de la empresa municipal fueron, a principios del año 2008",
            2008,
        ),
        "2018": (
            "lineas_40",
            "Otra de las primeras líneas en emplear electricidad para circular fue la 76",
            2018,
        ),
        "2020": (
            "lineas_40",
            "fueron seis las líneas que se sumaron a la flota 100 % eléctrica de EMT Madrid",
            2020,
        ),
        "2021": (
            "lineas_40",
            "En 2021, se fueron integrando paulatinamente en la flota municipal las líneas",
            2021,
        ),
        "2022": (
            "lineas_40",
            "otras ocho líneas empezaron a circular solo con modelos eléctricos",
            2022,
        ),
        "2023": (
            "lineas_40",
            "En el año 2023, fue el turno de la electrificación para las líneas",
            2023,
        ),
        "2024": (
            "lineas_40",
            "se agregaron a la flota 100 % eléctrica madrileña las líneas",
            2024,
        ),
        "2025a": (
            "lineas_40",
            "Las últimas líneas incorporadas en lo que va de año son",
            2025,
        ),
        "2025b": (
            "lineas_40",
            "ha comenzado hoy mismo a prestar servicio exclusivamente con autobuses eléctricos",
            2025,
        ),
        "2025c": (
            "licita_120",
            "A lo largo de 2025 se han electrificado por completo las líneas",
            2025,
        ),
        "H2": (
            "licita_120",
            "A la red de líneas cero emisiones, además, se añade la 145",
            2025,
        ),
    }
    L = [
        ("M1", "2008", "las líneas M1 (Sevilla-Embajadores)"),
        ("76", "2018", "la 76 (Plaza Beata-Villaverde Alto) en 2018"),
        ("1", "2020", "la 1 (Cristo Rey-Prosperidad)"),
        ("3", "2020", "la 3 (Puerta Toledo-San Amaro)"),
        ("001", "2020", "la 001 (Atocha-Moncloa)"),
        ("002", "2020", "la 002 (Puerta Toledo-Argüelles)"),
        ("C03", "2020", "la C03 (Puerta de Toledo-Argüelles)"),
        ("M3", "2020", "la M3 (Sol/Sevilla-Puerta Toledo)"),
        ("33", "2021", "33 (Príncipe Pío-Casa Campo)"),
        ("41", "2021", "41 (Atocha-Colonia Manzanares)"),
        ("50", "2021", "50 (Plaza Mayor-Av. Manzanares)"),
        ("51", "2021", "51 (Sol/Sevilla-Plaza Perú)"),
        ("81", "2021", "81 (Oporto-Hospital 12 de Octubre)"),
        ("155", "2021", "la 155 (Plaza Elíptica-Aluche)"),
        ("6", "2022", "6 (Benavente-Orcasitas)"),
        ("23", "2022", "23 (Plaza Mayor-Villaverde Cruce)"),
        ("46", "2022", "46 (Sol/Sevilla-Moncloa)"),
        ("60", "2022", "60 (Plaza Cebada-Orcasitas)"),
        ("75", "2022", "75 (Callao-Colonia Manzanares)"),
        ("G", "2022", "G (Moncloa-Ciudad Universitaria)"),
        ("119", "2022", "119 (Atocha-Barrio Goya)"),
        ("247", "2022", "la 247 (Atocha-San José Obrero)"),
        ("17", "2023", "17 (Plaza Mayor-Parque Europa)"),
        ("31", "2023", "31 (Plaza Mayor-Aluche)"),
        ("35", "2023", "35 (Plaza Mayor-Carabanchel Alto)"),
        ("138", "2023", "138 (Cristo Rey-San Ignacio)"),
        ("E1", "2023", "E1 (Cibeles-La Peseta)"),
        ("BR1", "2023", "la BR1 (Valdebebas-Hospital Ramón y Cajal)"),
        ("18", "2024", "18 (Plaza mayor-Villaverde Cruce)"),
        ("25", "2024", "la 25 (Plaza de España-Casa Campo)"),
        ("36", "2024", "la 36 (Atocha-Campamento)"),
        ("39", "2024", "la 39 (Plaza España-San Ignacio)"),
        ("47", "2024", "la 47 (Atocha-Carabanchel Alto)"),
        ("65", "2024", "la 65 (Benavente-Gran Capitán)"),
        ("86", "2024", "la 86 (Atocha-Villaverde Alto)"),
        ("118", "2024", "la 118 (Embajadores-La Peseta)"),
        ("55", "2025a", "la 55 (Atocha-Batán)"),
        ("116", "2025a", "la 116 (Embajadores-Villaverde Cruce)"),
        ("U", "2025a", "la universitaria U (Av. Séneca-Paraninfo)"),
        ("101", "2025b", "Con la 101"),
        ("22", "2025c", "22 (Legazpi-Villaverde Alto)"),
        ("87", "2025c", "87 (República Dominicana-Las Cárcavas)"),
        ("108", "2025c", "108 (Oporto-Cementerio Carabanchel)"),
        ("121", "2025c", "121 (Campamento-12 de Octubre)"),
        ("158", "2025c", "158 (Plaza España-Los Cármenes)"),
        (
            "145",
            "H2",
            "la 145 (Conde de Casal–Ensanche Vallecas), que funciona con autobuses propulsados por hidrógeno",
        ),
    ]
    # the two statements that fix the count at the baseline date
    check_quote(
        "ze_lines_2025",
        "licita_120",
        "las líneas que prestan servicio solo con autobuses eléctricos son 45",
    )
    check_quote(
        "ze_lines_2025",
        "lineas_cero_6",
        "son 45 las líneas que prestan servicio solo con autobuses eléctricos",
    )
    peaks = {}
    try:
        with open(
            os.path.join(ROOT, "FINAL BUSSES DATASET.csv"), encoding="utf-8", newline=""
        ) as fh:
            for r in csv.DictReader(fh):
                peaks[r["route_short_name"].strip()] = (
                    r["route_id"].strip(),
                    r.get("peak_buses_used", ""),
                )
    except OSError:
        pass
    out, seen = [], set()
    for line, g, frag in L:
        key, statement, year = G[g]
        check_quote("ze_lines_2025", key, frag)
        check_quote("ze_lines_2025", key, statement)
        assert line not in seen, "duplicate line %s" % line
        seen.add(line)
        tech = "hydrogen fuel-cell" if g == "H2" else "battery-electric"
        rid, peak = peaks.get(line, ("not_in_line_dataset", ""))
        rel = "high"
        note = (
            "Named by EMT as running only electric buses. The list of 40 was restated on 24 Mar 2025; the count of 45 was "
            "restated on 3 Dec 2025 and 18 Feb 2026."
        )
        if g == "H2":
            rel = "medium"
            check_quote(
                "ze_lines_2025",
                "h2_central",
                "The hydrogen buses assigned to line 145 have recharging times of less than 10 minutes",
            )
            note = (
                "EMT adds line 145 to the zero-emission network and says it runs on hydrogen buses; it does not use the word "
                "'exclusively'. 10 hydrogen buses against a peak of %s buses on the line. A trade source (Dec 2024) also says "
                "the ten hydrogen buses are assigned to line 145." % peak
            )
        out.append(
            dict(
                src(key),
                line_id=line,
                route_id=rid,
                technology=tech,
                quote=frag,
                statement=statement,
                date=S[key][2],
                fully_ze_since_year=year,
                reliability=rel,
                peak_buses_in_line_dataset=peak,
                notes=note,
                **{"class": "V"},
            )
        )
    assert len(out) == 46, len(out)
    cols = [
        "line_id",
        "technology",
        "source_url",
        "quote",
        "date",
        "reliability",
        "route_id",
        "fully_ze_since_year",
        "statement",
        "class",
        "peak_buses_in_line_dataset",
        "source_name",
        "accessed_date",
        "raw_file",
        "notes",
    ]
    write_csv("ze_lines_2025.csv", cols, out)
    try:
        tot = sum(
            int(float(r["peak_buses_in_line_dataset"]))
            for r in out
            if r["peak_buses_in_line_dataset"] not in ("", None)
        )
    except ValueError:
        tot = None
    return tot, [r["line_id"] for r in out if r["route_id"] == "not_in_line_dataset"]


# ---------------------------------------------------------------------------------------------
# 6. unit_costs.csv
# ---------------------------------------------------------------------------------------------
def build_unit_costs():
    U = [
        # key, item, value, unit, included, year, class, quote, notes
        (
            "cuentas_2025",
            "Depot charger, plug-in, installed (Entrevias, 10 units)",
            round(263333 / 10),
            "EUR per charger",
            "Chargers for electric buses as booked in the 2025 accounts. Power rating and civil works scope not stated.",
            2025,
            "D",
            "la instalación de diez cargadores para autobuses eléctricos en Entrevías (263.333 euros)",
            "263,333 / 10. Low end: likely hardware and installation on an existing connection.",
        ),
        (
            "cuentas_2025",
            "Depot charger, plug-in, installed (Sanchinarro, 20 units)",
            round(526667 / 20),
            "EUR per charger",
            "Same scope as the Entrevias line. Sanchinarro's first 20 plug-in points.",
            2025,
            "D",
            "de 20 cargadores en Sanchinarro (526.667 euros)",
            "526,667 / 20. Same unit value as Entrevias.",
        ),
        (
            "mcd204",
            "Depot charging point, inverted pantograph, supply and installation (Carabanchel, 150 points)",
            round(3980000 / 150),
            "EUR per charging point",
            "Supply, assembly and commissioning of 150 JEMA pantograph points, low-voltage interconnection, "
            "10 years maintenance. No civil works, canopy, transformers or grid connection.",
            2024,
            "D",
            "Suministro, montaje y puesta en servicio de 150 puntos de recarga por pantógrafo invertido",
            "Contract value 'Importe: 3.980.000,00 €' on the same slide. VAT status not stated. Year is the document date, not the contract date.",
        ),
        (
            "carabanchel_118",
            "Depot electrification, all-in, per charging position (Carabanchel phase 3, 118 positions)",
            round(11300000 / 118),
            "EUR per charging position",
            "Civil works (canopy 221 x 25 m, two underground transformer centres of 10 MVA in total, fire protection), 40 chargers of "
            "360 kW, 118 pantographs, 1,055-panel solar roof. External grid line not itemised.",
            2024,
            "D",
            "el presupuesto total de la inversión -que incluye también cargadores y pantógrafos- alcanza los 11,3 millones de euros",
            "11.3 million / 118. VAT status not stated. Per MVA of transformer capacity: 1.13 million.",
        ),
        (
            "carabanchel_118",
            "Depot civil works per charging position (Carabanchel phase 3)",
            round(6700000 / 118),
            "EUR per charging position",
            "Works only: canopy, technical gallery, transformer centres, fire protection, solar roof structure.",
            2024,
            "D",
            "El importe de la obra asciende a 6,7 millones de euros",
            "6.7 million / 118.",
        ),
        (
            "carabanchel_118",
            "Charger and pantograph equipment per charging position (Carabanchel phase 3)",
            round(4600000 / 118),
            "EUR per charging position",
            "Difference between total investment and works: 40 chargers of 360 kW and 118 pantographs.",
            2024,
            "D",
            "En total se han instalado 40 cargadores con 360 kW de potencia eléctrica",
            "(11.3 - 6.7) million / 118. Equals 115,000 per 360 kW charger, each feeding three pantographs.",
        ),
        (
            "sanchinarro_114",
            "Depot electrification, all-in including grid connection, per charging position (Sanchinarro, 114 positions)",
            round(12581413.59 / 114),
            "EUR per charging position",
            "Charging systems, 114 inverted pantographs, canopy, grid connections (8 MW main and 5 MW backup from two substations), "
            "smart charging, fire protection, solar plant with battery storage.",
            2026,
            "D",
            "el importe de adjudicación ha alcanzado los 12.581.413,59 euros (sin IVA)",
            "Best single reference: recent, EMT's own, ex VAT, grid connection inside. Per MW of main connection: 1.57 million (all-in, not grid only).",
        ),
        (
            "ted_sanch",
            "Depot electrification, tender estimate, per charging position (Sanchinarro, 114 positions)",
            round(17284535.77 / 114),
            "EUR per charging position",
            "Estimated contract value in the TED notice, same scope as the award.",
            2026,
            "D",
            "Valor estimado, IVA excluido: 17 284 535,77 EUR",
            "Upper bound: the award came in 27% below the estimate.",
        ),
        (
            "cef",
            "Depot electrification programme, per charging position (Sanchinarro 115 + La Elipa 318, CEF project)",
            round(51200180 / 433),
            "EUR per charging position",
            "Electrical infrastructure, chargers and pantographs, solar plant and supporting structure for both depots.",
            2025,
            "D",
            "sobre una inversión total de 51.200.180 €",
            "51,200,180 / (115 + 318). Year not shown on the page; 2025 is an estimate (class A).",
        ),
        (
            "fuencarral",
            "Smart-charging pilot, per charging position (Fuencarral, 20 positions)",
            round(5094169 / 20),
            "EUR per charging position",
            "Pilot: chargers and pantographs of several brands, bus adaptation, fire protection, software, tests.",
            2024,
            "D",
            "con un contrato que supera los 5 millones de euros (5.094.169 de euros), sin IVA",
            "Outlier. A first-of-a-kind project; do not use as the unit cost for roll-out.",
        ),
        (
            "elipa",
            "New all-electric depot, per bus place (La Elipa, 318 places)",
            round(112119303 / 318),
            "EUR per bus place",
            "Design and construction of a whole depot: covered parking, 318 inverted pantographs, substation up to 20 MW, 2 MW solar roof, "
            "workshops and offices.",
            2026,
            "D",
            "ha sido finalmente adjudicado por 112.119.303 millones de euros (sin IVA)",
            "The word 'millones' is a slip in the original note; the figure is 112.1 million. Not comparable with retrofitting an existing depot.",
        ),
        (
            "malaga",
            "Depot charging installation, per charger (EMT Malaga, 40 chargers of 180 kW)",
            round(5981384.66 / 40),
            "EUR per 180 kW charger",
            "40 chargers (plug and inverted pantograph), one switching and metering centre, four transformer "
            "centres, medium- and low-voltage infrastructure, charge management.",
            2023,
            "D",
            "La adjudicación, que se realizó por un importe de 5.981.384,66 euros (IVA no incluido)",
            "Spanish public tender outside Madrid. Per MW of charger nameplate (7.2 MW): 830,748.",
        ),
        (
            "feder",
            "Grid connection reinforcement, EMT's own (Carabanchel, +15 MW, two underground medium-voltage lines)",
            878049.46,
            "EUR of EU co-financing (total project cost not_found)",
            "Two new 7,500 kW underground medium-voltage lines, switchgear and panels for 50 charging points.",
            "not_shown",
            "V",
            "ha cofinanciado este proyecto con 878.049,46 €",
            "Only the grant is published. As a floor: at least 58,537 per MW (class P). Searched the EMT funds pages, city press notes and "
            "TED; the contract value was not found.",
        ),
        (
            "fraunhofer",
            "Grid connection fee per MW, European reference (Germany)",
            150000,
            "EUR per MW of connection",
            "One-off grid connection fee, set from the power-price component of grid fees as recommended by the German grid regulator. "
            "Study on megawatt truck charging, not bus depots.",
            2025,
            "P",
            "we use 150 €/kW as typical value with maximally 60% simultaneity in power demand",
            "Proxy. No Spanish per-MW figure was found: above 250 kW the applicant pays the actual cost of the works (next row).",
        ),
        (
            "rd1048",
            "Grid connection in Spain: who pays (rule, no unit price)",
            "not_found",
            "no regulated EUR per MW above 250 kW",
            "Extension works for supplies above 100 kW at low voltage or 250 kW at high voltage are paid by the applicant at actual "
            "cost. A depot connection of several MW therefore has no published tariff.",
            2013,
            "V",
            "el coste será de cuenta de sus solicitantes, sin que proceda el cobro de derechos extensión",
            "Explains why only project totals exist (Sanchinarro, Carabanchel). Threshold wording in the same article: "
            "'de hasta 100 kW en baja tensión y 250 kW en alta tensión'.",
        ),
        (
            "te_depot",
            "Grid connection of a depot, subsidy ceiling (France, ADVENIR programme)",
            960000,
            "EUR per depot connection (maximum grant)",
            "Public funding cap for the grid connection of a heavy-vehicle depot. Indicates order of magnitude, not a cost.",
            2025,
            "P",
            "up to €960,000 for the depot grid connection",
            "Proxy for order of magnitude only.",
        ),
        (
            "gnc_520",
            "New CNG bus, standard 12 m (EMT award 2021, 520 buses delivered 2021-2023)",
            round(151500000 / 520),
            "EUR per bus",
            "Solaris Urbino (250), Scania N280 Castrosua (170), Mercedes Citaro (100). Award price.",
            2021,
            "D",
            "La adjudicación para autobuses de Gas Natural Comprimido (GNC) asciende a 151,5 millones de euros",
            "151.5 million / 520. In 2021 euros, VAT status not stated in the note. EMT's last CNG purchase.",
        ),
        (
            "boe_2018",
            "New CNG bus, standard 12 m (EMT tender 2018, 460 buses for 2019-2020)",
            round(138000000 / 460),
            "EUR per bus",
            "Estimated contract value in the BOE notice divided by 460 buses.",
            2018,
            "D",
            "Valor estimado: 138.000.000,00 euros.",
            "Ceiling, not award price.",
        ),
        (
            "boe_2016",
            "New CNG bus, standard 12 m, maximum unit price (EMT tender 2016)",
            300000,
            "EUR per bus, ex VAT",
            "Maximum unit price including the dearest optional items.",
            2016,
            "V",
            "estándar de GNC es de 300.000€, IVA excluido",
            "Ceiling.",
        ),
        (
            "hidrogenera",
            "New hydrogen fuel-cell bus, standard 12 m (EMT tender December 2022, 10 buses)",
            640000,
            "EUR per bus",
            "Amount per unit in the tender for 10 fuel-cell buses (CaetanoBus H2.City Gold was awarded).",
            2022,
            "V",
            "En el pliego de licitación se contemplaba un montante de 640.000 euros por cada unidad",
            "Tender amount, not award price; award price not_found (city press notes, CaetanoBus and trade press checked). VAT status not stated.",
        ),
        (
            "hidrogenera",
            "Hydrogen production and refuelling station, 2023 budget (Entrevias, for 10 buses, extendable to 20)",
            10860000,
            "EUR per station",
            "Electrolyser of about 18 kg H2 per hour, two compressors, three storage tanks, 350 bar dispensing, 2,780 solar panels.",
            2023,
            "V",
            "cuenta con una inversión de 10,86 millones de euros cofinanciados por los Fondos Europeos de Desarrollo Regional (FEDER)",
            "1.086 million per bus served at 10 buses. Needed only if the team proposes more hydrogen.",
        ),
        (
            "hidro_inaug",
            "Hydrogen production and refuelling station, final cost (Entrevias, opened 18 Nov 2024)",
            11300000,
            "EUR per station",
            "PEM electrolyser of about 18 kg H2 per hour, two compressors, three storage tanks, two dispensers at "
            "350 bar, 2,780 solar panels. ERDF grant of 2.65 million inside the figure.",
            2024,
            "V",
            "cuenta con una inversión de 11,3 millones de euros",
            "Final figure; 10.86 million was the 2023 budget. 1.13 million per bus served at ten buses. VAT status not stated.",
        ),
        (
            "hidro_inaug",
            "New hydrogen fuel-cell bus, standard 12 m (EMT tender amount as restated in November 2024)",
            639000,
            "EUR per bus",
            "Tender amount per unit for ten 12 m fuel-cell buses. 39.12% financed by NextGenerationEU.",
            2022,
            "V",
            "por un montante de 639.000 euros por cada unidad",
            "The March 2023 note gives 640,000. Award price not_found. Use 640,000 as the sourced hydrogen bus price if one is needed.",
        ),
        (
            "ted_carab27",
            "Depot electrification for articulated buses, tender estimate, per charging position (Carabanchel, 27 positions)",
            round(9534507.01 / 27),
            "EUR per charging position",
            "Works to put 27 charging points for 18 m buses into service. CPV codes: electrical installation, bus-depot construction, "
            "steel structures. Items not listed in the notice.",
            2026,
            "D",
            "Valor estimado, IVA excluido: 9 534 507,01 EUR",
            "9,534,507 / 27. Estimated value, so an upper bound that may include options; award not found. Three times the Sanchinarro "
            "award per position; the notice does not say why. Shows that the cost per position is not constant across depots.",
        ),
        (
            "cuentas_2025",
            "Pantograph installation booked in the 2025 accounts (Carabanchel, 60 pantographs)",
            round(4999470 / 60),
            "EUR per pantograph",
            "Investment recorded in 2025 for installing 60 pantographs. Scope (chargers, works) not stated.",
            2025,
            "D",
            "para la instalación de 60 pantógrafos (4.999.470 euros)",
            "4,999,470 / 60. May be one year's share of a longer contract. Named by the brief as an example to check for scope.",
        ),
        (
            "cuentas_2025",
            "Charging-point works booked in the 2025 accounts (Carabanchel, 118 points): not a unit cost",
            round(2378864 / 118),
            "EUR per charging point",
            "Investment recorded in 2025 for the 118-point station that opened in March 2024.",
            2025,
            "D",
            "118 puntos de recarga en el Centro de Operaciones de Carabanchel (2.378.864 euros)",
            "2,378,864 / 118. A residual payment: the full cost of that station was 11.3 million (95,763 per position). Do not use.",
        ),
        (
            "incorpora_120",
            "New battery-electric bus, standard 12 m (EMT award March 2026): brief's fixed price",
            round(30750000 / 50),
            "EUR per bus, ex VAT",
            "Irizar ieBus, 50 units; same unit price for the 40 Mercedes eCitaro. No charger included.",
            2026,
            "D",
            "por importe de hasta 30,75 millones de euros (sin IVA)",
            "Confirms the fixed 615,000 in the brief.",
        ),
        (
            "incorpora_120",
            "New battery-electric bus, articulated 18 m (EMT award March 2026): brief's fixed price",
            round(24000000 / 30),
            "EUR per bus, ex VAT",
            "Solaris Urbino 18, 30 units. No charger included.",
            2026,
            "D",
            "por un precio de hasta 24 millones de euros (sin IVA)",
            "Confirms the fixed 800,000 in the brief.",
        ),
        (
            "ebus_150",
            "New battery-electric bus, standard 12 m (EMT award May 2022, 150 buses): supplementary",
            round(81000000 / 150),
            "EUR per bus, ex VAT",
            "Irizar ieBus (90) and Solaris Urbino 12 (60).",
            2022,
            "D",
            "por un montante de 81 millones de euros (sin IVA)",
            "Tender ceiling was 550,000. Shows the 14% price rise to 615,000 by 2026.",
        ),
    ]
    out = []
    for key, item, value, unit, incl, year, cl, quote, notes in U:
        check_quote("unit_costs", key, quote)
        out.append(
            dict(
                src(key),
                item=item,
                value_eur=value,
                unit=unit,
                what_is_included=incl,
                year=year,
                quote=quote,
                notes=notes,
                **{"class": cl},
            )
        )
    cols = [
        "item",
        "value_eur",
        "unit",
        "what_is_included",
        "year",
        "source_url",
        "quote",
        "class",
        "source_name",
        "published_date",
        "accessed_date",
        "raw_file",
        "notes",
    ]
    write_csv("unit_costs.csv", cols, out)


# ---------------------------------------------------------------------------------------------
# 6b. hydrogen_baseline_evidence.csv  (the evidence behind hydrogen_baseline.md)
# ---------------------------------------------------------------------------------------------
def build_hydrogen():
    H = [
        # key, fact, value, class, quote
        (
            "cuentas_2025",
            "Hydrogen buses at end 2025 (annual accounts note)",
            "10",
            "V",
            "a finales de 2025 había 456 autobuses eléctricos (frente a 428 en 2024), diez de hidrógeno y 1.773",
        ),
        (
            "nuestra_flota",
            "Hydrogen share of the fleet in operation, 30 July 2026",
            "0.47% of 2,150 = 10 buses",
            "V",
            "Hidrógeno ..........................0,47%",
        ),
        (
            "flota_450",
            "Make and model",
            "CaetanoBus H2.City Gold (called Citygold H2 by EMT), standard 12 m",
            "V",
            "Son del fabricante CaetanoBus, modelo estándar Citygold H2",
        ),
        (
            "sb_caetano",
            "Delivery",
            "late December 2024",
            "V",
            "first 10 electric hydrogen-powered buses in late December",
        ),
        (
            "hidro_inaug",
            "Station opened and where",
            "18 November 2024, Entrevias depot",
            "V",
            "ha inaugurado hoy la primera hidrogenera de Europa en el Centro de Operaciones de EMT Madrid en Entrevías",
        ),
        (
            "hidro_inaug",
            "How the hydrogen is made",
            "on site, PEM water electrolysis, about 18 kg per hour",
            "V",
            "un electrolizador de tecnología PEM capaz de producir alrededor de 18 kg de hidrógeno por hora",
        ),
        (
            "hidro_inaug",
            "Station equipment",
            "two compressors, three storage tanks, two dispensers",
            "V",
            "tres tanques de almacenamientos a baja, media y alta presión y dos surtidores",
        ),
        (
            "hidro_inaug",
            "Filling pressure",
            "350 bar",
            "V",
            "La presión de llenado de los depósitos de hidrógeno verde es de 350 bares",
        ),
        (
            "hidro_inaug",
            "Electricity for the station",
            "roof of 2,780 solar panels; grid share not published",
            "V",
            "2.780 paneles fotovoltaicos distribuidos en tres espigones",
        ),
        (
            "hidro_inaug",
            "Refuelling time",
            "nine minutes (mayor); under ten minutes (note)",
            "V",
            "permite que estos autobuses se recarguen en nueve minutos con energías limpias",
        ),
        (
            "hidro_inaug",
            "Hydrogen stored on each bus",
            "37.5 kg in five type-4 tanks (1,560 litres)",
            "V",
            "con una capacidad total de 1.560 litros para almacenar 37,5 kg de hidrógeno",
        ),
        (
            "hidro_inaug",
            "Range per fill",
            "at least 280 km, or 20 hours in service",
            "V",
            "logran, al menos, 280 kilómetros de autonomía, lo que equivale a 20 horas de servicio en calle",
        ),
        (
            "hidro_inaug",
            "Traction battery on each bus",
            "three LTO batteries, 43.8 kWh, can be plugged in",
            "V",
            "tres baterías tipo LTO con una capacidad de 43,8 kWh que se pueden cargar de forma independiente",
        ),
        (
            "hidro_inaug",
            "Station cost and EU grant",
            "11.3 million EUR, of which 2.65 million ERDF",
            "V",
            "cofinanciados con una aportación de 2,65 millones de euros de Fondos Europeos de Desarrollo Regional (FEDER)",
        ),
        (
            "hidro_inaug",
            "Bus price in the tender and EU grant",
            "639,000 EUR per bus; 39.12% NextGenerationEU",
            "V",
            "financiación del 39,12 % procedente de los fondos europeos NextGenerationEU",
        ),
        (
            "licita_120",
            "Line served (3 Dec 2025)",
            "145 Conde de Casal - Ensanche de Vallecas",
            "V",
            "la 145 (Conde de Casal–Ensanche Vallecas), que funciona con autobuses propulsados por hidrógeno",
        ),
        (
            "lineas_cero_6",
            "Line served (18 Feb 2026)",
            "145, same wording",
            "V",
            "se añade la 145 (Conde de Casal–Ensanche Vallecas), que funciona con autobuses propulsados por hidrógeno",
        ),
        (
            "h2_central",
            "Buses assigned to line 145 (trade source)",
            "ten",
            "V",
            "The hydrogen buses assigned to line 145 have recharging times of less than 10 minutes",
        ),
        (
            "flota_450",
            "Station in use by mid 2025",
            "yes",
            "V",
            "El Centro de Operaciones de Entrevías cuenta desde hace meses con una hidrogenera",
        ),
        (
            "hidrogenera",
            "Room to grow",
            "station can be extended to 20 buses",
            "V",
            "puedan repostar los 10 autobuses (con posibilidad de ampliar la capacidad hasta 20 vehículos)",
        ),
        (
            "mcd204",
            "EMT planning table of 2024: hydrogen buses in 2024 / 2025 / 2026 / 2027",
            "10 / 10 / 20 / 20",
            "V",
            "Hidrógeno 10 10 20 20",
        ),
    ]
    out = []
    for key, fact, value, cl, quote in H:
        check_quote("hydrogen_baseline_evidence", key, quote)
        out.append(dict(src(key), fact=fact, value=value, quote=quote, **{"class": cl}))
    reg = dict(
        source_name="EMT open data: fleet history (vehicles.csv), counted by research-fleet",
        source_url="https://datos.emtmadrid.es/api/3/action/package_show?id=historico-de-flota-de-autobuses",
        published_date="",
        accessed_date=ACCESSED,
        raw_file="vehicles.csv (same bytes as pipeline/evidence/data_raw/fleet/vehicles.csv)",
    )
    D = [
        (
            "Hydrogen buses active on 31 Dec 2025 (fleet register)",
            "10: vehicle ids 9261 to 9270, CAETANO CITYGOLDH2, standard, 74 places",
            "rows with fuelType = H and dateEnd = 9999-12-31",
            reg,
        ),
        (
            "Entry into service (fleet register)",
            "1 Feb to 22 Mar 2025 (3 on 1 Feb, 6 on 11 Feb, 1 on 22 Mar)",
            "dateIni of vehicle ids 9261 to 9270",
            reg,
        ),
        (
            "Station output at most",
            "18 kg/h x 24 h = 432 kg per day = 11.5 full bus tanks of 37.5 kg",
            "derived from the 18 kg per hour and 37.5 kg figures above",
            dict(src("hidro_inaug")),
        ),
        (
            "Hydrogen use per km, upper bound",
            "37.5 kg / 280 km = 13.4 kg per 100 km at most (real use is lower)",
            "derived from the tank size and minimum range above",
            dict(src("hidro_inaug")),
        ),
        (
            "Solar roof size",
            "2,780 panels x 550 W = 1.53 MW peak (the note's '550 kW por cada panel' is read as 550 W)",
            "derived; the unit in the note is taken as a slip",
            dict(src("hidro_inaug")),
        ),
    ]
    for fact, value, quote, s in D:
        out.append(dict(s, fact=fact, value=value, quote=quote, **{"class": "D"}))
    NF = [
        (
            "Hydrogen produced or used per year",
            "not_found",
            "EMT press notes, EMT ERDF page, trade press",
        ),
        (
            "Electricity used per kg of hydrogen and share taken from the grid",
            "not_found",
            "same sources",
        ),
        (
            "Kilometres run by the hydrogen buses",
            "not_found",
            "EMT open-data portal lists no per-vehicle km",
        ),
        (
            "Award price of the ten buses",
            "not_found",
            "city press notes, CaetanoBus release, trade press; only the tender amount is public",
        ),
        (
            "Tender or budget line for more hydrogen buses after 2025",
            "not_found",
            "2026 and 2027 budget notes, EMT news index to 30 Oct 2026, web search of TED",
        ),
    ]
    NOT_FOUND_TAG = "A: not found by the research"
    for fact, value, where in NF:
        out.append(
            {
                "fact": fact,
                "value": value,
                "quote": "",
                "evidence_tag": NOT_FOUND_TAG,
                "class": "not_found",
                "source_name": "searched: " + where,
                "source_url": "",
                "published_date": "",
                "accessed_date": ACCESSED,
                "raw_file": "",
            }
        )
    # D-053: evidence_tag comes before class; it is filled only on the facts not found (A), the
    # other rows keep their tag in class.
    cols = [
        "fact",
        "value",
        "evidence_tag",
        "class",
        "source_url",
        "quote",
        "published_date",
        "accessed_date",
        "source_name",
        "raw_file",
    ]
    write_csv("hydrogen_baseline_evidence.csv", cols, out)


# ---------------------------------------------------------------------------------------------
# 7. assumptions register
# ---------------------------------------------------------------------------------------------
def build_assumptions(ef, hist, ze_peak):
    h25, h20 = hist["2025-12-31"], hist["2020-12-31"]
    ze25 = int(h25["electric"]) + int(h25["hydrogen"])
    pace_a = (ze25 - int(h20["electric"])) / 5.0
    pace_b = (ze25 - int(h20["electric_excl_two_fuel_ids"])) / 5.0
    A = [
        (
            "cng_co2_factor",
            "%.3f kg CO2e per kg CNG (alt. %.3f CO2 only; 2.800 for 2024)"
            % (ef["co2e_25"], ef["co2_25"]),
            "V",
            MITECO_URL,
            "Sets CNG emissions in co2_avoided_t_year (File 2) and co2_t (File 4).",
            "Swap in the CO2-only factor (-2.4%) and the 2024 factor (+0.5%).",
            "M6, M13",
            "proposed; team lead to confirm CO2e vs CO2 only",
        ),
        (
            "electricity_co2_factor_2025",
            "%.6f t CO2e per MWh, national (alt. peninsular %.6f)"
            % (ef["f_nat"], ef["f_pen"]),
            "V",
            REE_NAT_URL,
            "Sets electricity emissions in Files 1, 2 and 4.",
            "Use the peninsular factor (-20.6%) as supplementary.",
            "M6, M13, M18",
            "verified; boundary choice (national) proposed",
        ),
        (
            "baseline_fleet_2025-12-31",
            "%s buses: %s electric, %s hydrogen, %s CNG (alternatives 2,150 / 2,215 / 2,239)"
            % (h25["total_unique"], h25["electric"], h25["hydrogen"], h25["cng"]),
            "D",
            S["folleto"][0],
            "Starting stock of the File 4 ledger and Madrid's row in File 1.",
            "Run the ledger from 2,150 and from 2,239 and report the change in capex and CO2.",
            "M12, M18",
            "proposed; NB1 owns the baseline",
        ),
        (
            "fleet_total_reconciliation",
            "2,210 = register on 31 Dec 2025 (equals the Carta de Servicios leaflet); 2,150 = register from "
            "7 Mar 2026, after 60 CNG buses left in Jan-Mar 2026; 2,215 = register in mid 2025",
            "D",
            "https://datos.emtmadrid.es/api/3/action/package_show?id=historico-de-flota-de-autobuses",
            "Explains why 'Principales cifras' (2,150) and the tender note (2,215) differ from the baseline; needed in the report.",
            "Recount the register on each date (pipeline/evidence/tables/fleet_register_snapshots.csv).",
            "M7, M12",
            "supported: the three totals are reproduced exactly from EMT's own register",
        ),
        (
            "accounts_fleet_definition",
            "2,239 (456 electric, 10 hydrogen, 1,773 CNG) in the accounts note = buses owned, including units "
            "delivered but not yet in service or withdrawn but not yet written off",
            "A",
            S["cuentas_2025"][0],
            "Explains the 29-bus gap between the March 2026 accounts communication and the register.",
            "None possible with public data. Run the ledger from 2,239 as a supplementary case.",
            "M7, M12",
            "untested interpretation; the accounts are 48 electric buses above the register at end 2024 and 4 above at end 2025",
        ),
        (
            "ze_stock_2020-12-31",
            "%s (five plug-in CNG hybrids coded EL included) or %s (excluded); pace %.1f or %.1f buses per year"
            % (h20["electric"], h20["electric_excl_two_fuel_ids"], pace_a, pace_b),
            "D",
            "https://datos.emtmadrid.es/api/3/action/package_show?id=historico-de-flota-de-autobuses",
            "Unadjusted S0 pace = (ZE 2025 - ZE 2020) / 5.",
            "Report both paces; difference is 1 bus per year.",
            "M12",
            "open; NB1 to decide how to treat vehicle ids 9301-9305",
        ),
        (
            "articulated_lines",
            "27 and 34 evidenced; 70 proxy (Wikipedia infobox only); all other lines Standard unless the demand fallback says otherwise",
            "P",
            S["wiki_70"][0],
            "bus_type drives kWh per km, range limit, CNG use and bus price for the line.",
            "Run line 70 as Standard and as Articulated; check the articulated count against 84-85 buses in the fleet.",
            "M4, M5",
            "27 and 34 usable; 70 needs the demand check",
        ),
        (
            "fully_ze_lines_2025",
            "46 lines (45 battery-electric, line 145 hydrogen) taken from EMT's own statements; assumed to mean every scheduled bus",
            "A",
            S["lineas_40"][0],
            "Only these lines may carry electrification_year 2025 in File 2.",
            "Compare peak buses on the 46 lines (%s) with the ZE stock (%s): ratio %.2f."
            % (ze_peak, ze25, ze25 / float(ze_peak or 1)),
            "M11",
            "supported by the fleet count; daily vehicle assignment not checked",
        ),
        (
            "s0_deliveries_2026_2027",
            "+70 in 2026 and +65 in 2027 (EMT budgets; 120 of the 135 are contracted). The tender fixes "
            "50 standard buses in 2026 and 40 in 2027, plus 30 articulated from end 2026 to mid January 2027. Low case: +30 / +105, since "
            "the first buses were due in November 2026 and none is in the register",
            "A",
            S["presupuesto_2027"][0],
            "First two years of S0 in File 4; below the 2021-2025 pace of about 76 per year.",
            "Shift 40 buses from 2026 to 2027; total to end 2027 unchanged at 597.",
            "M12",
            "proposed",
        ),
        (
            "s0_pace_2028_2035",
            "76 zero-emission buses per year (unadjusted 2021-2025 pace). Range 67 (2026-2027 budget pace) to 100 "
            "(EMT's own planning table)",
            "A",
            S["mcd204"][0],
            "Decides the S0 share in 2030 and 2035 and therefore the cost of acceleration.",
            "Run 67, 76 and 100 per year; report ZE share in 2030 and 2035 for each.",
            "M12",
            "proposed; nothing is contracted after 2027 and the 2026 tender carries no EU grant",
        ),
        (
            "cng_retirement_age",
            "13 to 15 years. CNG buses that left the register in 2022-2026: median age 12.5 years (n = 388); "
            "the 61 that left in 2026: median 14.9",
            "D",
            "https://datos.emtmadrid.es/api/3/action/package_show?id=historico-de-flota-de-autobuses",
            "Sets natural retirements in S0 and the number of CNG buses S1 retires early (brief asks the report to discuss it).",
            "Run 13 and 15 years. At 13 years the last CNG bus (entered 2023) leaves in 2036; at 15 years in 2038.",
            "M12, M14",
            "derived from EMT's register (pipeline/evidence/tables/fleet_cng_retirement_age.csv)",
        ),
        (
            "buses_per_charging_point",
            "EMT had 313 charging points for 452 electric buses in March 2026: 1.44 buses per point. The brief "
            "fixes one 100 kW position per active electric bus",
            "V",
            S["sanchinarro_114"][0],
            "Charger counts in File 3 and capex in File 4 follow the brief's 1:1 rule, which is above EMT's current practice.",
            "Supplementary: cost chargers at 1.44 buses per point.",
            "M9, M14",
            "verified fact; using it is a supplementary choice",
        ),
        (
            "hydrogen_upstream_emissions",
            "Zero. The 10 hydrogen buses count as zero tailpipe; hydrogen production emissions are left out "
            "of the mandatory outputs",
            "A",
            S["hidro_inaug"][0],
            "co2_t in File 4. The station makes hydrogen on site by electrolysis with a solar roof; the share of grid electricity used "
            "is not published.",
            "Supplementary only: electrolysis electricity x the 2025 grid factor, applied to both scenarios. Needs a sourced kWh per kg H2.",
            "M13",
            "proposed; follows the brief's rule for mandatory outputs",
        ),
        (
            "hydrogen_fleet_constant",
            "10 hydrogen buses in every year of both scenarios",
            "A",
            S["hidrogenera"][0],
            "n_h2 in File 4. EMT's 2024 planning table shows 20 from 2026 but no tender exists.",
            "Add 10 hydrogen buses in 2028 as supplementary and price them at 640,000 each.",
            "M12, M14",
            "proposed",
        ),
        (
            "s0_no_cng_purchases",
            "S0 buys no CNG buses; CNG bus price (291,346 EUR, 2021) is recorded but unused",
            "A",
            S["ultimos_gnc"][0],
            "Brief requires a sourced CNG price only if S0 buys CNG.",
            "If the fleet is held constant and S0 retires CNG faster than it adds ZE buses, the gap needs a stated rule.",
            "M12, M14",
            "supported by EMT's stated policy of August 2023",
        ),
        (
            "depot_electrification_unit_cost",
            "110,000 EUR per charging position, all-in including grid connection (Sanchinarro 2026). "
            "Range 96,000 (Carabanchel 2024) to 152,000 (Sanchinarro tender estimate). High outlier: 353,000 (Carabanchel, 27 positions "
            "for articulated buses, tender estimate 2026)",
            "P",
            S["sanchinarro_114"][0],
            "Charger, depot-works and grid lines of capex_meur in File 4.",
            "Run 96,000 and 152,000; show the split 26,500 hardware / 57,000 works / remainder grid as indicative only.",
            "M14",
            "proposed proxy; the split between hardware, works and grid is not published",
        ),
        (
            "grid_connection_cost_per_mw",
            "150,000 EUR per MW (German reference) if grid is costed separately; EMT-specific value not_found",
            "P",
            S["fraunhofer"][0],
            "Grid-enabling capex for depots that need a larger connection.",
            "Do not add it on top of the all-in 110,000 per position (double count). Test 0 and 300,000 per MW.",
            "M14",
            "proxy; weak",
        ),
        (
            "prices_not_deflated",
            "Historic prices (2016-2024) are shown in the euros of their year; not converted to constant 2025 euros",
            "A",
            S["gnc_520"][0],
            "The brief wants capex in constant 2025 euros.",
            "Apply a price index if any pre-2025 price enters File 4; the fixed bus prices need no adjustment.",
            "M14",
            "open",
        ),
        (
            "la_elipa_opening_year",
            "2029 at the earliest (award 30 Sep 2026 + 32 months)",
            "D",
            S["elipa"][0],
            "La Elipa is one of the five depots in File 3 and is being rebuilt (5 months design, 24 months works, 3 months "
            "commissioning); its 318 positions arrive late in the S1 window. Whether it houses buses during the works is not stated.",
            "Test 2030 opening.",
            "M10, M11",
            "derived from the contract term; contract signature date not published",
        ),
    ]
    cols = [
        "variable",
        "value_or_range",
        "class",
        "evidence_url",
        "why_it_matters",
        "sensitivity_check",
        "model",
        "status",
    ]
    rows = [dict(zip(cols, a)) for a in A]
    write_csv(
        "research-fleet.csv",
        cols,
        rows,
        folder=os.path.join(ROOT, "pipeline", "register", "assumptions"),
    )
    return pace_a, pace_b, ze25


def main():
    ef = build_emission_factors()
    hist = build_fleet_totals()
    build_plans()
    build_articulated(hist)
    ze_peak, missing = build_ze_lines()
    build_unit_costs()
    build_hydrogen()
    pace_a, pace_b, ze25 = build_assumptions(ef, hist, ze_peak)
    print("\nkey numbers")
    print(
        " CNG factor 2025: %.3f kg CO2e/kg (CO2 only %.3f); MITECO per-km %.3f"
        % (ef["co2e_25"], ef["co2_25"], ef["perkm_25"])
    )
    print(
        " electricity 2025: national %.6f, peninsular %.6f t CO2e/MWh"
        % (ef["f_nat"], ef["f_pen"])
    )
    print(
        " ZE stock 2025-12-31: %d | pace %.1f (or %.1f) per year"
        % (ze25, pace_a, pace_b)
    )
    print(
        " fully ZE lines: 46 | peak buses on them: %s | not in line dataset: %s"
        % (ze_peak, missing)
    )
    if problems:
        print("\nPROBLEMS (%d)" % len(problems))
        for p in problems:
            print(" -", p)
        sys.exit(1)
    print("\nall quotes verified against the saved raw files")


if __name__ == "__main__":
    main()
