"""Build the sourced inputs of the solar exploration (feature F-10, task T-018).

Usage:
    python pipeline/evidence/depots/depots_solar_inputs.py

It reads saved raw copies only: the PVGIS answers saved by depots_solar_fetch.py
(pipeline/evidence/data_raw/depots_solar/), press notes and one tender report, plus the depot
table (pipeline/evidence/tables/depots.csv) and the settings. It downloads nothing. Every figure
is taken out of the saved text by the pattern next to it, so no value is typed here. The run
stops with an error when a quote is no longer in its raw copy.

It writes two tables in pipeline/evidence/tables/:

depot_solar_inputs.csv, one row per value:
    item, value, unit, class, source_name, source_url, published_date, quote, raw_file, notes

depot_solar_yield.csv, one row per depot and month (PVGIS, 1 kWp of panels):
    depot_name, month, flat_kwh_per_kwp_day, flat_kwh_per_kwp_month, flat_kwh_per_kwp_year,
    optimal_kwh_per_kwp_day, optimal_kwh_per_kwp_month, optimal_kwh_per_kwp_year,
    optimal_slope_deg, irradiance_in_charging_window_w_m2, irradiance_share_in_charging_window,
    radiation_database, years, system_loss_pct, class, source_name, source_url, raw_file

class is the evidence tag: V verified source, D derived from source data, P proxy, A assumption.
"""

import datetime as dt
import json
import re
import sys
import zoneinfo
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from pipeline.common.paths import project_root
from pipeline.common.tables import read_table, write_table
from pipeline.evidence.depots.depots_solar_fetch import DEPOTS, RAW, slug, urls
from pipeline.settings.settings import load_settings

DATA_RAW = "pipeline/evidence/data_raw"
OUT_INPUTS = "pipeline/evidence/tables/depot_solar_inputs.csv"
OUT_YIELD = "pipeline/evidence/tables/depot_solar_yield.csv"
PVGIS_NAME = "PVGIS 5.3, European Commission Joint Research Centre"
TIME_ZONE = "Europe/Madrid"
CLOCK_YEAR = 2025  # the year whose clock changes decide the UTC offsets of each month
COLUMNS = [
    "item",
    "value",
    "unit",
    "class",
    "source_name",
    "source_url",
    "published_date",
    "quote",
    "raw_file",
    "notes",
]
YIELD_COLUMNS = [
    "depot_name",
    "month",
    "flat_kwh_per_kwp_day",
    "flat_kwh_per_kwp_month",
    "flat_kwh_per_kwp_year",
    "optimal_kwh_per_kwp_day",
    "optimal_kwh_per_kwp_month",
    "optimal_kwh_per_kwp_year",
    "optimal_slope_deg",
    "irradiance_in_charging_window_w_m2",
    "irradiance_share_in_charging_window",
    "radiation_database",
    "years",
    "system_loss_pct",
    "class",
    "source_name",
    "source_url",
    "raw_file",
]

CARABANCHEL = (
    "depots_press/carabanchel_118.txt",
    "Ayuntamiento de Madrid, press note (diario.madrid.es)",
    "https://diario.madrid.es/blog/notas-de-prensa/arranca-la-nueva-estacion-de-carga-electrica-de-emt-madrid-en-carabanchel-que-puede-abastecer-de-energia-a-118-autobuses-a-la-vez/",
    "2024-03-18",
)
LA_ELIPA = (
    "depots_tenders/one_informe_23_2025.txt",
    "Oficina Nacional de Evaluacion, report 25023 on the La Elipa works concession (Ministerio de Hacienda)",
    "https://www.hacienda.gob.es/rsc/one/informes-one/informe-one-23-2025.pdf",
    "2025-10-24",
)
FUENCARRAL = (
    "depots_press/electrive_second_life_2026-01-08.txt",
    "electrive.com, trade press",
    "https://www.electrive.com/es/2026/01/08/las-baterias-second-life-apoyan-la-recarga-de-autobuses-electricos-en-madrid/",
    "2026-01-08",
)
MALAGA = (
    "fleet_costs/smartgrids_malaga.txt",
    "smartgridsinfo.es, trade press (EMT Malaga depot)",
    "https://www.smartgridsinfo.es/2023/09/29/malaga-nuevo-centro-carga-autobuses-electricos",
    "2023-09-29",
)

# (item, document, quote that must be in the raw copy, pattern whose first group is the figure
#  inside that quote, unit, multiplier, note)
PRESS_VALUES = [
    (
        "carabanchel_pv_panels",
        CARABANCHEL,
        "la cubierta fotovoltaica dotada con 1.055 paneles",
        r"dotada con ([\d.]+) paneles",
        "panels",
        1,
        "Solar roof of the phase 3 charging station at Carabanchel, in service since March 2024.",
    ),
    (
        "carabanchel_pv_panel_wp",
        CARABANCHEL,
        "una potencia de 660 Vatios pico (Wp) cada uno",
        r"potencia de (\d+) Vatios pico",
        "Wp per panel",
        1,
        "Peak power of one panel of that roof.",
    ),
    (
        "carabanchel_pv_energy_mwh_year",
        CARABANCHEL,
        "La energía estimada de esta instalación es de 924,6 MWh/año",
        r"es de ([\d.,]+) MWh/año",
        "MWh per year",
        1,
        "Energy EMT expects from that roof in a year.",
    ),
    (
        "carabanchel_pv_share_of_station_pct",
        CARABANCHEL,
        "esta instalación fotovoltaica cubre el 10 % de la energía requerida",
        r"cubre el (\d+) % de la energía",
        "% of the energy the charging station needs",
        1,
        "EMT's own figure for the share of the phase 3 station's energy that its solar roof covers.",
    ),
    (
        "carabanchel_pv_station_positions",
        CARABANCHEL,
        "La nueva estación, que dispone de 118 pantógrafos invertidos",
        r"que dispone de (\d+) pantógrafos invertidos",
        "charging positions",
        1,
        "Bus places under the phase 3 station that carries the solar roof.",
    ),
    (
        "la_elipa_pv_kwp",
        LA_ELIPA,
        "tendrá una capacidad máxima de generación de 2MW",
        r"generación de (\d+)MW",
        "kWp",
        1000,
        "Solar roof planned at the rebuilt La Elipa depot (feasibility study of the concession).",
    ),
    (
        "la_elipa_pv_self_used_kwh_year",
        LA_ELIPA,
        "una minoración del consumo de la red de 468.535,65 kWh al año",
        r"de la red de ([\d.,]+) kWh al año",
        "kWh per year",
        1,
        "Solar energy EMT's base case counts as used on site at La Elipa in a year.",
    ),
    (
        "la_elipa_pv_share_of_energy_pct",
        LA_ELIPA,
        "placas fotovoltaicas del 1,85% del total de energía necesaria",
        r"fotovoltaicas del ([\d,]+)% del total",
        "% of all the energy the depot needs",
        1,
        "EMT's base case for La Elipa: share of all the energy of the depot (buildings and bus "
        "charging) that the solar roof produces. It is all used by the buildings, none by the buses.",
    ),
    (
        "storage_container_mwh",
        FUENCARRAL,
        "una capacidad energética máxima de 1 MWh",
        r"máxima de (\d+) MWh",
        "MWh",
        1,
        "The battery container in service at the Fuencarral depot (second-life bus batteries).",
    ),
    (
        "storage_container_kw",
        FUENCARRAL,
        "una potencia de carga y descarga de hasta 500 kW",
        r"de hasta (\d+) kW",
        "kW",
        1,
        "Charging and discharging power of that container.",
    ),
    (
        "malaga_pv_area_m2",
        MALAGA,
        "la instalación de 26.000 m2 de placas fotovoltaicas con una potencia generada de hasta 4 megavatios",
        r"instalación de ([\d.]+) m2",
        "m2",
        1,
        "Solar roof planned at the bus depot of EMT Malaga: its area.",
    ),
    (
        "malaga_pv_kwp",
        MALAGA,
        "la instalación de 26.000 m2 de placas fotovoltaicas con una potencia generada de hasta 4 megavatios",
        r"de hasta (\d+) megavatios",
        "kWp",
        1000,
        "Solar roof planned at the bus depot of EMT Malaga: its peak power.",
    ),
]


def squeeze(text):
    return re.sub(r"\s+", " ", text)


def figure(text):
    """A Spanish-format figure ('924,6', '468.535,65', '1.055') as a number."""
    return float(text.replace(".", "").replace(",", "."))


def press_rows(root):
    rows = {}
    for item, document, quote, pattern, unit, times, note in PRESS_VALUES:
        name, source, url, date = document
        text = squeeze((root / DATA_RAW / name).read_text(encoding="utf-8"))
        if squeeze(quote) not in text:
            raise SystemExit(f"quote for {item} is not in {DATA_RAW}/{name}: {quote}")
        found = re.search(pattern, squeeze(quote))
        if found is None:
            raise SystemExit(f"no figure for {item} in its quote: {quote}")
        rows[item] = {
            "item": item,
            "value": figure(found.group(1)) * times,
            "unit": unit,
            "class": "V",
            "source_name": source,
            "source_url": url,
            "published_date": date,
            "quote": quote,
            "raw_file": f"{DATA_RAW}/{name}",
            "notes": note,
        }
    return rows


def derived(item, value, unit, tag, source, like, note):
    """A row calculated from other rows; `like` is the sourced row whose URL and date it keeps."""
    return {
        "item": item,
        "value": value,
        "unit": unit,
        "class": tag,
        "source_name": source,
        "source_url": like["source_url"],
        "published_date": like["published_date"],
        "quote": "",
        "raw_file": "",
        "notes": note,
    }


def window_hours(window):
    """The clock hours of the charging window, both ends included: 23:00 to 06:00 gives 23, 0, ..., 6."""
    start, end = (int(text.split(":")[0]) for text in window)
    hours = [start]
    while hours[-1] != end:
        hours.append((hours[-1] + 1) % 24)
    return set(hours)


def utc_offsets(month):
    """The UTC offsets, in hours, of the local clock on the first and the last day of a month."""
    zone = zoneinfo.ZoneInfo(TIME_ZONE)
    last = (dt.date(CLOCK_YEAR + month // 12, month % 12 + 1, 1) - dt.timedelta(1)).day
    return {
        int(dt.datetime(CLOCK_YEAR, month, day, 12, tzinfo=zone).utcoffset().seconds)
        // 3600
        for day in (1, last)
    }


def window_irradiance(profile, month, hours):
    """Highest irradiance inside the charging window and its share of the day's total, for one month.

    `profile` is the PVGIS average day: one row per month and UTC hour. A month in which the
    clocks change is tested with both offsets and the higher result is kept.
    """
    day = {int(r["time"][:2]): float(r["G(i)"]) for r in profile if r["month"] == month}
    total = sum(day.values())
    highest, share = 0.0, 0.0
    for offset in utc_offsets(month):
        inside = [value for hour, value in day.items() if (hour + offset) % 24 in hours]
        highest = max(highest, max(inside))
        share = max(share, sum(inside) / total)
    return highest, share


def yield_rows(root, depots, hours):
    rows = []
    for depot in DEPOTS:
        lat = float(depots.loc[depot, "latitude"])
        lon = float(depots.loc[depot, "longitude"])
        asked = urls(lat, lon)
        answer = {}
        for name in asked:
            path = root / RAW / f"{name}_{slug(depot)}.json"
            answer[name] = json.loads(path.read_text(encoding="utf-8"))
        flat, best = answer["pvgis_pvcalc_flat"], answer["pvgis_pvcalc_optimal"]
        meteo = flat["inputs"]["meteo_data"]
        mount = best["inputs"]["mounting_system"]["fixed"]
        assert flat["inputs"]["mounting_system"]["fixed"]["slope"]["value"] == 0
        profile = answer["pvgis_drcalc_flat"]["outputs"]["daily_profile"]
        flat_months = {m["month"]: m for m in flat["outputs"]["monthly"]["fixed"]}
        best_months = {m["month"]: m for m in best["outputs"]["monthly"]["fixed"]}
        for month in sorted(flat_months):
            highest, share = window_irradiance(profile, month, hours)
            rows.append(
                {
                    "depot_name": depot,
                    "month": month,
                    "flat_kwh_per_kwp_day": flat_months[month]["E_d"],
                    "flat_kwh_per_kwp_month": flat_months[month]["E_m"],
                    "flat_kwh_per_kwp_year": flat["outputs"]["totals"]["fixed"]["E_y"],
                    "optimal_kwh_per_kwp_day": best_months[month]["E_d"],
                    "optimal_kwh_per_kwp_month": best_months[month]["E_m"],
                    "optimal_kwh_per_kwp_year": best["outputs"]["totals"]["fixed"][
                        "E_y"
                    ],
                    "optimal_slope_deg": mount["slope"]["value"],
                    "irradiance_in_charging_window_w_m2": highest,
                    "irradiance_share_in_charging_window": round(share, 6),
                    "radiation_database": meteo["radiation_db"],
                    "years": f"{meteo['year_min']}-{meteo['year_max']}",
                    "system_loss_pct": flat["inputs"]["pv_module"]["system_loss"],
                    "class": "V",
                    "source_name": PVGIS_NAME,
                    "source_url": asked["pvgis_pvcalc_flat"],
                    "raw_file": f"{RAW}/pvgis_*_{slug(depot)}.json",
                }
            )
    return pd.DataFrame(rows, columns=YIELD_COLUMNS)


def input_rows(root, depots):
    rows = press_rows(root)
    value = {item: row["value"] for item, row in rows.items()}

    capacity = re.match(
        r"\d+", str(depots.loc["La Elipa", "capacity_buses_if_published"])
    )
    if capacity is None:
        raise SystemExit("depots.csv holds no published capacity for La Elipa")
    rows["la_elipa_capacity_buses"] = {
        "item": "la_elipa_capacity_buses",
        "value": float(capacity.group(0)),
        "unit": "buses",
        "class": "V",
        "source_name": "Published capacity of the rebuilt La Elipa depot, as held in depots.csv",
        "source_url": "",
        "published_date": "",
        "quote": "",
        "raw_file": "pipeline/evidence/tables/depots.csv",
        "notes": "Bus places of the depot the planned solar roof belongs to.",
    }

    kwp = value["carabanchel_pv_panels"] * value["carabanchel_pv_panel_wp"] / 1000
    like = rows["carabanchel_pv_panels"]
    rows["carabanchel_pv_kwp"] = derived(
        "carabanchel_pv_kwp",
        round(kwp, 2),
        "kWp",
        "D",
        "carabanchel_pv_panels x carabanchel_pv_panel_wp / 1000 (both rows of this table)",
        like,
        "Peak power of the solar roof of the phase 3 station at Carabanchel.",
    )
    rows["carabanchel_pv_yield_kwh_per_kwp"] = derived(
        "carabanchel_pv_yield_kwh_per_kwp",
        round(value["carabanchel_pv_energy_mwh_year"] * 1000 / kwp, 1),
        "kWh per kWp per year",
        "D",
        "carabanchel_pv_energy_mwh_year x 1000 / carabanchel_pv_kwp (both rows of this table)",
        like,
        "Yearly energy EMT expects per kWp at Carabanchel. Used only to check the PVGIS yield.",
    )
    rows["canopy_kwp_per_place"] = derived(
        "canopy_kwp_per_place",
        round(kwp / value["carabanchel_pv_station_positions"], 3),
        "kWp per bus place",
        "D",
        "carabanchel_pv_kwp / carabanchel_pv_station_positions (both rows of this table)",
        like,
        "Solar power EMT fitted per bus place under the one charging station it has built with a "
        "solar roof. Used as the main size of a solar canopy over a bus place.",
    )
    rows["canopy_kwp_per_place_la_elipa"] = derived(
        "canopy_kwp_per_place_la_elipa",
        round(value["la_elipa_pv_kwp"] / rows["la_elipa_capacity_buses"]["value"], 3),
        "kWp per bus place",
        "D",
        "la_elipa_pv_kwp / la_elipa_capacity_buses (both rows of this table)",
        rows["la_elipa_pv_kwp"],
        "Solar power per bus place in EMT's plan for La Elipa. Used as the second level.",
    )
    rows["canopy_m2_per_kwp"] = derived(
        "canopy_m2_per_kwp",
        round(value["malaga_pv_area_m2"] / value["malaga_pv_kwp"], 3),
        "m2 per kWp",
        "P",
        "malaga_pv_area_m2 / malaga_pv_kwp (both rows of this table)",
        rows["malaga_pv_area_m2"],
        "Proxy from another city's bus depot: roof area per kWp of panels. No source gives the "
        "roof or canopy area of an EMT Madrid depot. Used only to show the canopy size in m2.",
    )
    return pd.DataFrame(list(rows.values()), columns=COLUMNS)


def main():
    root = project_root()
    settings = load_settings()
    depots = read_table(root / "pipeline/evidence/tables/depots.csv").set_index(
        "depot_name"
    )
    inputs = input_rows(root, depots)
    write_table(inputs, root / OUT_INPUTS, index=False, encoding="utf-8")
    print(f"saved {OUT_INPUTS}  rows={len(inputs)}  columns={list(inputs.columns)}")
    print(inputs[["item", "value", "unit", "class"]].to_string(index=False))

    hours = window_hours(settings["CHARGE_WINDOW"])
    table = yield_rows(root, depots, hours)
    write_table(table, root / OUT_YIELD, index=False, encoding="utf-8")
    print(f"\nsaved {OUT_YIELD}  rows={len(table)}  columns={list(table.columns)}")
    print(table[YIELD_COLUMNS[:11]].head(12).to_string(index=False))
    print(
        "\nyearly kWh per kWp, panels lying flat:",
        table.groupby("depot_name", sort=False).flat_kwh_per_kwp_year.first().to_dict(),
    )
    print(
        "highest irradiance inside the charging window, all depots and months (W/m2):",
        table.irradiance_in_charging_window_w_m2.max(),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
