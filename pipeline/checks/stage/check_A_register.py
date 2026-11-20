"""Gate A: check that the register holds every assumption of the topic files; write the citation audit.

This script used to write the assumptions register. A check must not change what it checks
(rules R-04 and R-10), so it now only reads the register; merge_register builds it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import json, os
import pandas as pd

P = str(Path(__file__).resolve().parents[2])
G = os.path.join(P, "register")

# ---------- assumptions register ----------
reg_path = need(os.path.join(G, "assumptions_register.csv"))
need(os.path.join(G, "assumptions"))
live_path = need(
    os.path.join(P, "checks", "verdicts", "reports", "_citation_live_A.json")
)
old = pd.read_csv(reg_path, dtype=str)
not_in_register = []
ids = {(r.source_file, r.variable): r.id for r in old.itertuples()}
nxt = max([int(i.split("-")[1]) for i in old.id] + [0]) + 1

HOLDS = {  # tested by gate A checks (check_A_*.py), result holds
    "reference_date_timetable": "check_A_refday: Wed 18 Nov 2026, services LA+LJ, no calendar_dates exception, inside 14 Nov 2026-31 Dec 2027",
    "file2_row_count": "check_A_refday: 234 routes on 18 Nov; 232 with supply on 30 Sep",
    "peak_buses_SE730_SE766": "check_A_refday: 730 and 766 have trips but no supply record on 30 Sep",
    "gtfs_frequencies_ignored": "annualised km 123.7M already above EMT's 101.9M, so expansion would be wrong",
    "shape_distance_unit": "check_A_refday: shape and stop_times spans agree (338,946 vs 338,945 km)",
    "electricity_factor_2025": "check_A_factors: saved and live REE response 0.108393 t/MWh; recomputed 29,526,808 t / 272,405,350 MWh",
    "electricity_co2_factor_2025": "check_A_factors: same as above",
    "electricity_factor_scope_national": "check_A_factors: peninsular response gives 0.0861, so the 0.1084 series is the national one",
    "cng_co2_factor": "check_A_factors: MITECO V32 sheet 10 row 168, column 2025 = 2.787 kgCO2e/kg",
    "baseline_fleet_2025-12-31": "check_A_fleet: 2,210 distinct vehicles = 452 EL + 10 H + 1,748 GN",
    "depot_coordinates (five existing depots)": "check_A_live2: all five points fall inside the OSM depot polygons (5-97 m from centre)",
    "las_tablas_capacity": "browser re-open: 'aforo de 620 autobuses' on the 28 Mar 2026 note",
    "fleet_active_rule": "check_A_fleet: same rule reproduces 2,210",
    "supply_proxy_date": "check_A_refday: 30 Sep 2026 is a Wed, day type LA, in the zip (not in the .csv copy)",
}


def status_of(var, st):
    s = str(st).lower()
    if var in HOLDS:
        return "tested-holds", HOLDS[var]
    if "decision" in s or "team lead" in s or "team decision" in s:
        return "needs-team-decision", ""
    return "open", ""


rows = []
for f in sorted(os.listdir(os.path.join(G, "assumptions"))):
    d = pd.read_csv(os.path.join(G, "assumptions", f), dtype=str)
    for r in d.itertuples(index=False):
        key = (f, r.variable)
        if key not in ids:
            not_in_register.append(key)
            ids[key] = f"AS-{nxt:03d}"
            nxt += 1
        st, note = status_of(r.variable, r.status)
        rows.append(
            dict(
                id=ids[key],
                gate="A",
                owner=f.replace(".csv", ""),
                source_file=f,
                variable=r.variable,
                value_or_range=r.value_or_range,
                **{"class": r._2},
                evidence_url=r.evidence_url,
                why_it_matters=r.why_it_matters,
                sensitivity_check=r.sensitivity_check,
                model=r.model,
                builder_status=r.status,
                status=st,
                gate_note=note,
            )
        )
merged = pd.DataFrame(rows)
print("assumptions in the topic files", len(merged), "| register rows", len(old))
check(
    "every assumption of every topic file has an entry in the register",
    len(merged) > 0 and not not_in_register,
    f"{len(merged) - len(not_in_register)} of {len(merged)} found"
    + (f"; not in the register: {not_in_register[:5]}" if not_in_register else ""),
)
check(
    "no register ID is repeated",
    bool(old.id.is_unique),
    f"{len(old)} rows, {old.id.nunique()} IDs",
)
still_open = sorted(
    set(old[old.variable.isin(list(HOLDS)) & (old.status == "open")].variable)
)
check(
    "no assumption that stage A tested is recorded as open",
    not still_open,
    f"{len(HOLDS)} tested at stage A" + (f"; open: {still_open}" if still_open else ""),
)

# ---------- citation audit ----------
live = json.load(open(live_path, encoding="utf-8"))
BROWSER = {  # re-opened in a real browser on 2026-11-15 (scripted fetch got HTTP 403)
    "arranca-la-nueva-estacion": (
        "confirmed",
        "browser 2026-11-15: '320 puntos de recarga', '230 por el sistema de pantografo', '90 por enchufe' found; dated 18/03/2024",
    ),
    "nueva-carga-inteligente": (
        "confirmed",
        "browser: '20 autobuses electricos conectados' found, dated 18/03/2025. Note: counts buses connected at the bay, read as 20 pantograph points (D, not V)",
    ),
    "obras-del-nuevo-centro-de-operaciones-de-la-elipa": (
        "confirmed",
        "browser: '318 pantografos invertidos', 'subestacion electrica de hasta 20 MW', '32 meses' found; dated 30/09/2026",
    ),
    "cuentas-anuales-que-arrojan-resultado-positivo-en-2025": (
        "confirmed",
        "browser: 'diez cargadores ... Entrevias', '263.333', '456 autobuses electricos', 'diez de hidrogeno', '1.773' found; dated 25/03/2026",
    ),
    "114-pantografos": (
        "confirmed",
        "browser: '20 puntos de recarga', '114', '8 megavatios', '5 MW', '12 meses' found; dated 29/03/2026",
    ),
    "centro-de-operaciones-de-las-tablas": (
        "confirmed",
        "browser: 'aforo de 620 autobuses', '95.000', 'subestacion y la linea de alta tension' found; dated 28/03/2026",
    ),
    "120-nuevos-autobuses-electricos-para-2026-y-2027": (
        "confirmed",
        "browser: '2.215 autobuses', '615.000', '800.000', 'linea 34', 'Carabanchel' found; dated 03/12/2025",
    ),
    "para-2027-superara": (
        "confirmed",
        "browser: '65 autobuses electricos', '34,3' found; dated 30/10/2026",
    ),
    "30-seran-articulados": (
        "confirmed",
        "browser: Irizar, eCitaro, Solaris, 'linea 34', '30,75', '24,6', '24 millones', '25 % de flota electrica en 2027' found; dated 30/03/2026",
    ),
    "para-2026-rozara": (
        "confirmed",
        "browser: '70 nuevos autobuses electricos', '47,7', '27 nuevos puntos de recarga' found; dated 30/10/2025",
    ),
    "primera-hidrogenera": (
        "confirmed",
        "browser: 'en 2030, los 2.000 autobuses que circulan ... seran cero emisiones' found; dated 18/11/2024. Says buses in daily service, not the whole fleet",
    ),
    "ultimos-autobuses-propulsados": (
        "confirmed",
        "browser: 'en 2033 el 100 % de los autobuses' and '2.038 autobuses' found; dated 29/08/2023",
    ),
    "40-lineas-completamente": (
        "confirmed",
        "browser: '40 lineas', 'M1 (Sevilla-Embajadores)', 'la 76' found; dated 24/03/2025",
    ),
}
out = []
for x in live:
    if x["result"] == "unreachable":
        for k, (res, note) in BROWSER.items():
            if k in x["url"]:
                x = dict(x, result=res, note=f"scripted fetch HTTP 403; {note}")
                break
        else:
            if "Folleto_AutBusUrb" in x["url"]:
                x = dict(
                    x,
                    result="confirmed",
                    note="live URL serves a file download (not opened); saved copy data_raw/madrid_carta_servicios/CS_TransporteUrbano_2026.pdf contains 'El transporte en autobus en cifras 2210 autobuses' (check_A_live2)",
                )
    out.append(x)
extra = [
    (
        "research/depots.csv",
        2,
        "17.3 MW",
        "https://contrataciondelestado.es/wps/poc?uri=deeplink:detalle_licitacion&idEvl=GwK8w6ZtYg7IGlsa0Wad%2Bw%3D%3D",
        "confirmed",
        "saved annex place_24_141_2_anexo_potencias_contratadas.xlsx (check_A_power): P6 2,300 + 7,500 + 7,500 kW. P1-P5 are lower (1,000 + 7,500 + 5,000-7,500): the 23:00-24:00 hour is not P6",
    ),
    (
        "research/depots.csv",
        3,
        "7.75 MW",
        "same tender annex",
        "confirmed",
        "P6 5,300 + 2,000 + 451 kW = 7,751. In P1-P5 the same points are 2,500 + 1,000 + 410 = 3.9 MW",
    ),
    (
        "research/depots.csv",
        5,
        "2.65 MW",
        "same tender annex",
        "confirmed",
        "P6 2,200 + 451 kW; P1-P5 1,000 + 175",
    ),
    (
        "research/depots.csv",
        6,
        "3.235 MW",
        "same tender annex",
        "confirmed",
        "P6 2,300 + 935 kW; P1-P5 1,550-2,000 + 253",
    ),
    (
        "research/depots.csv",
        4,
        "0.04 MW today",
        "same tender annex",
        "confirmed",
        "ELIPA PROVISIONAL 43.64 kW",
    ),
    (
        "research/depots.csv",
        2,
        "40.371920,-3.724516",
        "https://nominatim.openstreetmap.org/lookup?osm_ids=R1519753",
        "confirmed",
        "inside OSM depot polygon bbox, 61 m from its centre; reverse geocode 'EMT - Deposito de Carabanchel'",
    ),
    (
        "research/depots.csv",
        3,
        "40.479401,-3.682288",
        "https://nominatim.openstreetmap.org/lookup?osm_ids=W31719863",
        "confirmed",
        "inside bbox, 97 m from centre; reverse 'EMT - Deposito de Fuencarral'",
    ),
    (
        "research/depots.csv",
        4,
        "40.420265,-3.649686",
        "https://nominatim.openstreetmap.org/lookup?osm_ids=W48545911",
        "confirmed",
        "inside bbox, 14 m from centre",
    ),
    (
        "research/depots.csv",
        5,
        "40.374508,-3.676009",
        "https://nominatim.openstreetmap.org/lookup?osm_ids=W28816296",
        "confirmed",
        "inside bbox, 5 m from centre",
    ),
    (
        "research/depots.csv",
        6,
        "40.483769,-3.646270",
        "https://nominatim.openstreetmap.org/reverse",
        "confirmed",
        "reverse geocode returns 'EMT - Cocheras de Sanchinarro'",
    ),
    (
        "research/depots.csv",
        7,
        "40.5160,-3.6740 (P)",
        "https://nominatim.openstreetmap.org/reverse",
        "confirmed",
        "lands on Carretera de Fuencarral a Alcobendas (M-603) as described; approximate by design",
    ),
    (
        "research/emission_factors.csv",
        2,
        "2.787 kgCO2e/kg",
        "https://www.miteco.gob.es/content/dam/miteco/es/cambio-climatico/temas/mitigacion-politicas-y-medidas/calculadora_hc_tcm30-485617.xlsx",
        "confirmed",
        "HEAD 200, 1,367,514 bytes, last-modified 7 May 2026; saved copy sheet 10 row 168 'Autobuses (M2, M3)', column 2025 = 2.787 under 'kgCO2e/ud'",
    ),
    (
        "research/emission_factors.csv",
        3,
        "2.719 kgCO2/kg",
        "same MITECO file",
        "confirmed",
        "row 262 'Autobuses (M2, M3)' CO2 column, 2025 group",
    ),
    (
        "research/electricity_factor_facts.json",
        1,
        "0.108393 t/MWh",
        "https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year",
        "confirmed",
        "live API 2026-11-15 returns 0.10839290929; recomputed from saved JSON 29,526,808.344 t / 272,405,349.55 MWh",
    ),
    (
        "research/fleet_published_totals.csv",
        5,
        "2210 (452/10/1748)",
        "pipeline/data_raw/fleet/vehicles.csv",
        "confirmed",
        "check_A_fleet recount: 2,210 distinct vehicleId active on 31 Dec 2025; 85 articulated, all GN",
    ),
]
for f, r, v, u, res, n in extra:
    out.append(dict(file=f, row=r, value=v, url=u, result=res, note=n))
au = pd.DataFrame(out)[["file", "row", "value", "url", "result", "note"]]
report_path = os.path.join(P, "checks", "verdicts", "reports", "citation_audit_A.csv")
au.to_csv(report_path, index=False, encoding="utf-8")
print("audit rows", len(au), au.result.value_counts().to_dict())
not_confirmed = au[au.result != "confirmed"]
check(
    "every audited citation of stage A is confirmed",
    len(au) > 0 and len(not_confirmed) == 0,
    f"{len(au) - len(not_confirmed)} of {len(au)} confirmed"
    + (
        f"; not confirmed: {not_confirmed.result.value_counts().to_dict()}"
        if len(not_confirmed)
        else ""
    ),
)
finish()
