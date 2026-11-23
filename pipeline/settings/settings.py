"""The one settings file: the brief's fixed values, the reference dates, the CO2 factors and every city input.

Every script and notebook calls load_settings(); there is no other source of settings.
To run the same code for another city, change this file only.
Nothing here reads data or calculates a result (groundwork/rules.md, R-13).
"""

import copy

# ---- city and reference day ----------------------------------------------------------------
CITY = "Madrid"
OPERATOR = "EMT Madrid"
GTFS_DATE = (
    "20261118"  # Wed 18 Nov 2026: regular working Wednesday inside the feed validity
)
SUPPLY_DATE = "2026-09-30"  # Wed 30 Sep 2026: latest published regular winter Wednesday of the supply data
SUPPLY_DATE_RULE = (
    "latest date in the supply file with the same weekday as GTFS_DATE and, in EMT's operation calendar, "
    "day type LA, season IV and no 'BBB' flag"
)
BASELINE_DATE = "2025-12-31"  # fleet baseline used by File 1 and File 4
HISTORY_YEARS = [
    2020,
    2021,
    2022,
    2023,
    2024,
    2025,
]  # year-ends for the zero-emission history

# ---- raw files: (saved copy under the raw-data folder, public URL it came from) ------------
RAW_FILES = {
    "gtfs": (
        "emt_gtfs/transitemt.zip",
        "https://servicios.emtmadrid.es:8443/gtfs/transitemt.zip",
    ),
    "supply": (
        "emt_supply/2026busoferta.zip",
        "https://datos.emtmadrid.es/dataset/03c64a21-3ee8-461a-9f9a-cb4c727a41be/resource/678433fc-174c-4575-a5f0-d16852994624/download/2026busoferta.zip",
    ),
    "fleet": (
        "fleet/vehicles.csv",
        "https://datos.emtmadrid.es/dataset/071db69e-5e59-4ceb-a6da-92d895f56b62/resource/48d59bf3-93a8-48b7-96bd-cf78cc7c902b/download/vehicles.csv",
    ),
    "ridership": (
        "emt_ridership/2026demdialineafranjaanual.csv",
        "https://datos.emtmadrid.es/dataset/29b27217-429f-44a0-a90a-2db7f13529b6/resource/07622d4b-6c64-43ea-a398-69134d6128bc/download/2026demdialineafranjaanual.csv",
    ),
    "calendar": (
        "emt_calendar/calendar.csv",
        "https://datos.emtmadrid.es/dataset/405a6ed0-9464-4d04-9edb-939031717b20/resource/b8cceab8-9173-4eec-8431-21f5e9e25834/download/calendar.csv",
    ),
    "lines": (
        "emt_lines/linesemt.csv",
        "https://datos.emtmadrid.es/dataset/5dd43938-23ee-4076-8246-32b86019136f/resource/0a2e9620-ba0a-4109-b8f3-7400bea97124/download/linesemt.csv",
    ),
    "ree": (
        "ree/ree_2025_emisiones_nacional_year.json",
        "https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year",
    ),
}
# evidence tables built by the team (not downloadable)
RESEARCH_FILES = {
    "emission_factors": "emission_factors.csv",
    "articulated_lines": "articulated_lines.csv",
    "ze_lines": "ze_lines_2025.csv",
    "fleet_published": "fleet_published_totals.csv",
}

# ---- fixed brief values (the mandatory outputs use only these) -----------------------------
BUS_TYPES = {
    "std12": {
        "bus_type": "Standard",
        "name": "Irizar ieBus 12 m",
        "kwh_per_km": 1.30,
        "range_km": 300,
        "price_eur": 615_000,
        "cng_kg_per_km": 0.45,
    },
    "art18": {
        "bus_type": "Articulated",
        "name": "Solaris Urbino 18 electric",
        "kwh_per_km": 1.85,
        "range_km": 240,
        "price_eur": 800_000,
        "cng_kg_per_km": 0.65,
    },
}
CHARGER_KW = 100  # brief: 100 kW charger
CHARGE_HOURS = 7  # brief: 23:00 to 06:00
CHARGE_WINDOW = ("23:00", "06:00")
GRID_EFF = 0.90  # brief: 90 %
SERVICE_DAYS_PER_YEAR = 365  # brief: 365 equivalent service days

# ---- depot runs ----------------------------------------------------------------------------
# Road km per straight-line km for the runs between a depot and a line end (assumption, tested 1.2 to 1.4).
DEPOT_RUN_DETOUR = 1.30

# ---- solar exploration (F-10, supplementary) -------------------------------------------------
# Evidence tag A (assumption, no source): share of the solar energy put into a depot battery that comes back out
# in the charging window. No public figure gives the losses of the battery container at Fuencarral; tested at
# 0.75, 0.85 and 0.95 in NB2a section 10.2 (register: nb2-depots, depots_solar_storage_efficiency). Decision D-043.
SOLAR_STORAGE_EFF = 0.85

# ---- CO2 factors ---------------------------------------------------------------------------
# Electricity: REE 2025 annual national factor (series 'tCO2 eq./MWh'), at full precision (decision D-022).
ELEC_TCO2_PER_MWH = 0.10839290929042573
# CNG: MITECO 2025, kg CO2e per kg CNG, tank-to-wheel (the row named in CNG_FACTOR_ROW).
CNG_KGCO2_PER_KG = 2.787
CNG_FACTOR_ROW = "cng_bus_ttw_co2e_per_kg (recommended for mandatory outputs)"

# ---- published EMT figures, used only for reconciliation -----------------------------------
PUBLISHED = {
    "annual_km_2025": 101_903_622.714,
    "lines_2025": 228,
    "fleet_2025_12_31": 2210,
    "passengers_2025": 512_085_714,
    "source": "EMT Carta de Servicios Transporte en Autobus Urbano 2026, printed page 3 (data_raw/emt_published_figures/CS_TransporteUrbano_2026.pdf)",
    "url": "https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/CS_TransporteUrbano_2026.pdf",
}

# ---- cleaning thresholds -------------------------------------------------------------------
MADRID_BBOX = (40.25, 40.60, -3.95, -3.45)  # lat_min, lat_max, lon_min, lon_max
DIST_MISMATCH_PCT = (
    5  # flag shapes where GTFS distance and real geometry differ by more than 5 %
)
PEAK_GAP_PCT = (
    30  # flag lines where timetable peak and official peak differ by more than 30 %
)
TEMPORARY_LINE_GROUPS = ["171"]  # grpLin of the short-lived services in linesemt.csv

# ---- brief rule: keep every active line ----------------------------------------------------
EXCLUDE_NO_OFFICIAL_PEAK = (
    False  # keep lines without a supply record and proxy their peak buses
)
NO_SUPPLY_PEAK_PROXY = (
    "timetable peak from GTFS blocks (most blocks in service at the same moment)"
)

# ---- rules for the bus type and the charging strategy --------------------------------------
ARTICULATED_RULE = {
    "evidence_excluded_if_reliability": ["not_current"],
    "evidence_excluded_if_note_contains": [
        "Predominant type stays Standard",
        "Do not treat as predominantly articulated",
    ],
    "capacity": "floor(articulated buses on BASELINE_DATE x sum of line peak buses / fleet total on BASELINE_DATE)",
    "fallback_ranking": "passengers per peak bus on SUPPLY_DATE (trips per hour if ridership is missing)",
    "eligible_line_types": ["day"],
}
OPPORTUNITY_RULE = {
    "charger_kw": 360,
    "max_topup_minutes_per_arrival": 5,
    "sweep_kw": [150, 360, 600],
    "sweep_minutes": [3, 5, 8],
    "layover_min_minutes": 5,
    "layover_max_minutes": 60,
    "docking_minutes": 2,
    "rule": (
        "Opportunity if the daily battery shortfall per bus, spread over the bus's terminal arrivals (trips_day / peak_buses), "
        "needs at most max_topup_minutes_per_arrival of charging at charger_kw x 0.90; otherwise Not_feasible"
    ),
}

_SETTINGS = {
    "CITY": CITY,
    "OPERATOR": OPERATOR,
    "GTFS_DATE": GTFS_DATE,
    "SUPPLY_DATE": SUPPLY_DATE,
    "SUPPLY_DATE_RULE": SUPPLY_DATE_RULE,
    "BASELINE_DATE": BASELINE_DATE,
    "HISTORY_YEARS": HISTORY_YEARS,
    "RAW_FILES": RAW_FILES,
    "RESEARCH_FILES": RESEARCH_FILES,
    "BUS_TYPES": BUS_TYPES,
    "CHARGER_KW": CHARGER_KW,
    "CHARGE_HOURS": CHARGE_HOURS,
    "CHARGE_WINDOW": CHARGE_WINDOW,
    "GRID_EFF": GRID_EFF,
    "SERVICE_DAYS_PER_YEAR": SERVICE_DAYS_PER_YEAR,
    "DEPOT_RUN_DETOUR": DEPOT_RUN_DETOUR,
    "SOLAR_STORAGE_EFF": SOLAR_STORAGE_EFF,
    "ELEC_TCO2_PER_MWH": ELEC_TCO2_PER_MWH,
    "CNG_KGCO2_PER_KG": CNG_KGCO2_PER_KG,
    "CNG_FACTOR_ROW": CNG_FACTOR_ROW,
    "PUBLISHED": PUBLISHED,
    "MADRID_BBOX": MADRID_BBOX,
    "DIST_MISMATCH_PCT": DIST_MISMATCH_PCT,
    "PEAK_GAP_PCT": PEAK_GAP_PCT,
    "TEMPORARY_LINE_GROUPS": TEMPORARY_LINE_GROUPS,
    "EXCLUDE_NO_OFFICIAL_PEAK": EXCLUDE_NO_OFFICIAL_PEAK,
    "NO_SUPPLY_PEAK_PROXY": NO_SUPPLY_PEAK_PROXY,
    "ARTICULATED_RULE": ARTICULATED_RULE,
    "OPPORTUNITY_RULE": OPPORTUNITY_RULE,
}


def load_settings():
    """Return the one set of settings as a dictionary, keyed by the names above.

    Each call returns its own copy, so a caller that changes a value does not change it for anyone else.
    """
    return copy.deepcopy(_SETTINGS)
