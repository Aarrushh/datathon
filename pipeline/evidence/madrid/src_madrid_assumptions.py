"""src-madrid: write pipeline/register/assumptions/src-madrid.csv (assumptions and proxies introduced by this task).

Run from the project root:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/madrid/src_madrid_assumptions.py
Classes: V verified, D derived, P proxy, A assumption.
"""

import csv
import os

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
OUT = os.path.join(ROOT, "pipeline", "register", "assumptions", "src-madrid.csv")
COLS = [
    "variable",
    "value_or_range",
    "class",
    "evidence_url",
    "why_it_matters",
    "sensitivity_check",
    "model",
    "status",
]

GTFS = "https://datos.emtmadrid.es/dataset/gtfs-de-emtmadrid"
SUP = "https://datos.emtmadrid.es/dataset/oferta-de-autobuses-diaria"
CAL = "https://datos.emtmadrid.es/dataset/calendario-de-operacion-de-lineas-de-autobuses-de-emtmadrid"
LIN = "https://datos.emtmadrid.es/dataset/lineas-emt"
RID = "https://datos.emtmadrid.es/dataset/demanda-diaria-viajeros-autobus"
FLE = "https://datos.emtmadrid.es/es/dataset/historico-de-flota-de-autobuses"
REE = "https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year"
CRTM = "https://www.crtm.es/comunicacion/actualidad-del-servicio/avisos/informacion-actualizada?lang=es"
BOCM = "https://www.bocm.es/boletin/CM_Orden_BOCM/2026/06/04/BOCM-20260604-13.PDF"
LAB = "https://datos.madrid.es/dataset/300082-0-calendario_laboral"
CARTA = "https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/CS_TransporteUrbano_2026.pdf"

ROWS = [
    (
        "reference_date_timetable",
        "2026-11-18 (Wednesday)",
        "D",
        GTFS,
        "Sets daily_km of every line (File 2), reference_date and n_bus_lines (File 1) and the duties.",
        "Not needed: every regular Tuesday or Wednesday in the feed has the same timetable (38,396 trips, 338,946.3 km).",
        "M1, M3, M17",
        "proposed; keeps the team's current date",
    ),
    (
        "supply_proxy_date",
        "2026-09-30 (Wednesday) stands for 2026-11-18; becomes 2026-10-21 if the October file is published before the freeze",
        "P",
        SUP,
        "Sets peak_buses (File 2), hence km per bus, charging strategy, buses per depot and fleet need.",
        "Recompute with 29 Sep 2026 and with the median of the six regular late-September days: lines over 300 km per bus are 6, 7 and 8. 2025 check: late September vs mid November +0.07 % in sum of line peaks.",
        "M2, M5, M9",
        "open; re-check the portal from 16 Nov 2026",
    ),
    (
        "no_disruption_on_reference_date",
        "none known for 18 Nov 2026 as of 14 Nov 2026, 20:32 Madrid time",
        "A",
        CRTM,
        "The brief requires a day with no known strike, major event or disruption. 18 Nov was four days ahead when checked.",
        "Re-open the status page after 18 Nov. If a strike is called, move to Wed 25 Nov 2026 (same timetable, same km).",
        "M1",
        "open; repeat the check before the files are frozen",
    ),
    (
        "peak_buses_SE730_SE766",
        "1 bus each",
        "D",
        SUP,
        "The brief keeps feed lines without supply record in File 2 with a documented proxy. Both lines showed 1 bus on every day they ran (23 Nov 2025 to 1 Apr 2026).",
        "Not needed: 94 km a day together, far below the range limit.",
        "M2",
        "proposed; list both lines in the report",
    ),
    (
        "file2_row_count",
        "234 lines (232 with supply record + 2 proxied)",
        "D",
        GTFS,
        "File 2 rows and File 1 n_bus_lines must equal the lines with a trip on the reference date.",
        "Not applicable.",
        "M1, M19",
        "proposed; the current team dataset has 232 rows",
    ),
    (
        "frozen_feed_snapshot",
        "transitemt.zip downloaded 2026-11-14T17:37:20Z, validity 2026-11-14 to 2027-12-31",
        "D",
        "https://servicios.emtmadrid.es:8443/gtfs/transitemt.zip",
        "The feed start date moves with each build (6, 12 and 14 Nov seen). A later download drops 18 Nov and the date filter finds no service.",
        "Compare any new download with the frozen copy on Wednesday trips and km.",
        "M1, M3, M20",
        "proposed; notebooks must read the frozen copy",
    ),
    (
        "gtfs_frequencies_ignored",
        "each trip in trips.txt counted once; frequencies.txt not expanded",
        "D",
        GTFS,
        "Expanding frequencies would multiply service km.",
        "Count check: 38,392 distinct line-direction-shape-departure combinations for 38,396 trips.",
        "M1, M3",
        "verified by count",
    ),
    (
        "shape_distance_unit",
        "shape_dist_traveled is in metres; trip km = last value of its shape / 1000",
        "D",
        GTFS,
        "Sets every km figure.",
        "Geodesic length of the shapes gives 339,053 km against 338,946 km (+0.03 %).",
        "M1",
        "verified by geodesic check",
    ),
    (
        "emt_calendar_code_meaning",
        "LA working day, SA Saturday, FE holiday; NA Christmas, SS Easter week, HU strike, EV event, PU bridge day; season IV = winter timetable",
        "A",
        CAL,
        "Used to call a date regular.",
        "The recommendation holds with only LA/SA/FE, which the supply file documents: 18 Nov and 30 Sep are LA.",
        "reference day",
        "open; no dictionary published",
    ),
    (
        "emt_calendar_flag_BBB",
        "days flagged BBB in the Clima column treated as not regular",
        "A",
        CAL,
        "Rules out 28 Oct, 10-12 Nov and 27 Nov 2026 as reference or proxy dates.",
        "No effect on the recommendation: 18 Nov, 30 Sep and 21 Oct are not flagged.",
        "reference day",
        "open; meaning not found",
    ),
    (
        "school_calendar_scope",
        "public non-university calendar of the Comunidad de Madrid 2026/27 stands for school travel",
        "A",
        BOCM,
        "The brief requires a date outside school holidays.",
        "Not needed: both dates are inside term. Note: primary schools may teach mornings only until 30 Sep.",
        "reference day",
        "accepted",
    ),
    (
        "day_after_holiday_excluded",
        "Wed 9 Dec 2026 not used (follows the 7-8 Dec holidays)",
        "A",
        LAB,
        "Avoids a possible bridge-day pattern.",
        "No effect: not the recommended date.",
        "reference day",
        "accepted",
    ),
    (
        "electricity_factor_2025",
        "0.1084 tCO2eq/MWh = 108.4 g/kWh; national, generation-based, direct emissions, CO2 and N2O",
        "V",
        REE,
        "Sets electricity emissions in Files 1, 2 and 4.",
        "Peninsular factor 0.0861 (-20.6 %) as labelled sensitivity. The API value moved -0.028 % since the team notebook ran.",
        "M6, M13, M18",
        "verified; fix the number in settings, do not call the API live",
    ),
    (
        "electricity_factor_scope_national",
        "an API request without geographic filter is read as national",
        "D",
        REE,
        "The brief asks for the Spanish factor.",
        "Compare with the peninsular request (258.2 TWh against 272.4 TWh).",
        "M6, M13",
        "inferred from technologies and totals in the response",
    ),
    (
        "ridership_counts_boardings",
        "TotalViajeros = passengers boarding that line in that hour; a transfer is counted on each line",
        "P",
        RID,
        "Used for the bus-size fallback, passenger benefit and ranking.",
        "Rank lines with and without the temporary lines; check 2025 against Jan-Sep 2026.",
        "M4, M11",
        "open; the 2025 total equals EMT's published 512,085,714",
    ),
    (
        "ridership_M_bands",
        "bands M00-M07 are the hours after midnight of the same service day",
        "D",
        RID,
        "Aligns ridership hours with supply bands 24-31.",
        "Not needed.",
        "M4",
        "verified by the night-line pattern",
    ),
    (
        "fleet_active_rule",
        "active on 31 Dec 2025 if dateIni <= 2025-12-31 <= dateEnd, counted by vehicleId: 2,210",
        "D",
        FLE,
        "Baseline of File 4 and of Madrid's row in File 1.",
        "Not needed: equals EMT's published 2210 buses.",
        "M12",
        "verified against the Carta de Servicios 2026",
    ),
    (
        "depot_code_in_lines_file",
        "depo codes 62825, 62835, 62845, 62865, 62875 read as the five depots; code-to-name match not established",
        "P",
        LIN,
        "Could give an official line-to-depot split for File 3.",
        "Compare with the capacity-capped allocation. 12 reference-day lines changed code over time; most rows date from 2017-2018.",
        "M8",
        "open; lead for the depot work, not used in any output yet",
    ),
    (
        "temporary_lines_group_171",
        "SE730, SE766, SE3, SC1, SC2, S10, SE2 read as temporary services: 5,533 km and 51 peak buses, plus 2 proxied",
        "P",
        LIN,
        "They are in File 2 because they run on the reference date, but they are not permanent network. They raise fleet need and distort ridership ranking.",
        "Run totals with and without them: -1.6 % km, -2.6 % peak buses.",
        "M5, M11, M12",
        "open; S10 confirmed by the transport authority, the rest read from names",
    ),
    (
        "supply_is_observed_service",
        "NumCCReal counts buses actually in service per hour, not the plan",
        "V",
        SUP,
        "peak_buses carries daily noise: about three lines in ten move by one bus between two days.",
        "One bus more or fewer on every line: lines over 300 km per bus range from 2 to 28.",
        "M2, M5, M7",
        "verified from the portal's file description",
    ),
    (
        "annualisation_overstates_km",
        "reference day x 365 = 123.7 million km; EMT published 101.9 million km for 2025",
        "D",
        CARTA,
        "The x365 rule is mandatory. Absolute km, energy and CO2 come out about a fifth above the published annual total.",
        "Supplementary day mix: a winter week from the feed gives about 110 million km a year.",
        "M6, M13",
        "noted; mandatory rule unchanged",
    ),
]


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        w.writerow(COLS)
        for r in ROWS:
            assert len(r) == len(COLS), r[0]
            w.writerow(r)
    print("rows:", len(ROWS), "->", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
