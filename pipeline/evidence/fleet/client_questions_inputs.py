"""Build the sourced inputs for what a client asks beyond capex (task T-044, decision D-063).

Usage:
    python pipeline/evidence/fleet/client_questions_inputs.py

It reads saved raw copies only (pipeline/evidence/data_raw/client_questions/) and the emission
factor table. It downloads nothing. Every figure is taken out of its saved quote by the pattern
next to it, so no value is typed here. The run stops with an error when a quote is no longer in
its raw copy.

It writes pipeline/evidence/tables/client_questions_inputs.csv, one row per value:
    item, value, unit, class, source_name, source_url, published_date, quote, raw_file, notes
class is the evidence tag: V verified source, D derived from source data, P proxy, A assumption.
A figure from trade press, from one study or from a price band chosen for EMT is a proxy (P).
"""

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from pipeline.common.paths import project_root
from pipeline.common.tables import read_table, write_table

RAW = "pipeline/evidence/data_raw/client_questions"
FACTORS = "pipeline/evidence/tables/emission_factors.csv"
OUT = "pipeline/evidence/tables/client_questions_inputs.csv"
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
ES, EN, WORD = (
    "es",
    "en",
    "word",
)  # how the figure is written: 30.419,5 or 30,419.5 or "diez"
WORDS = {"diez": 10.0}
ELECTRICITY = '"value":{"0":0.1111,"1":0.1085,"2":0.1048}'
GAS = '"value":{"0":0.0472,"1":0.0393,"2":0.0472}'
GAS_BILL = "los costes de consumo de gas hasta los 28,8 millones de euros frente a los 45,9 millones en 2023"
MAINTENANCE = "Annual maintenance cost €23.514 €30.419 €15.083 €11.724"
BENCH = "CNG Euro VI***** 2 347 35992 0,61 0,19 0,13 0,42 0,26 0,024"
BATTERY_MADE = "emits between 61 and 106 gCO2 per kWh"

# (item, raw copy, date, quote that must be in the raw copy, pattern whose first group is the
#  figure, how it is written, unit, multiplier, class, note)
VALUES = [
    (
        "electricity_eur_kwh_2025_s1",
        "eurostat_electricity_es_band_ie.txt",
        "2026-10-19",
        ELECTRICITY,
        r'"0":([\d.]+)',
        EN,
        "EUR per kWh",
        1,
        "P",
        "Spain, non-household, band IE, first half of 2025, without VAT. EMT's own price is not "
        "published; the band is a choice.",
    ),
    (
        "electricity_eur_kwh_2025_s2",
        "eurostat_electricity_es_band_ie.txt",
        "2026-10-19",
        ELECTRICITY,
        r'"1":([\d.]+)',
        EN,
        "EUR per kWh",
        1,
        "P",
        "Same series, second half of 2025.",
    ),
    (
        "gas_eur_kwh_2025_s1",
        "eurostat_gas_es_band_i4.txt",
        "2026-10-19",
        GAS,
        r'"0":([\d.]+)',
        EN,
        "EUR per kWh",
        1,
        "P",
        "Spain, non-household, band I4, first half of 2025, without VAT. The gas itself: "
        "compression and the filling stations are not in it.",
    ),
    (
        "gas_eur_kwh_2025_s2",
        "eurostat_gas_es_band_i4.txt",
        "2026-10-19",
        GAS,
        r'"1":([\d.]+)',
        EN,
        "EUR per kWh",
        1,
        "P",
        "Same series, second half of 2025.",
    ),
    (
        "emt_gas_bill_2024_eur",
        "emt_cuentas_2024.txt",
        "2025-03-26",
        GAS_BILL,
        r"hasta los ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "V",
        "What EMT paid for gas in 2024. Used only to check the modelled gas bill.",
    ),
    (
        "emt_gas_bill_2023_eur",
        "emt_cuentas_2024.txt",
        "2025-03-26",
        GAS_BILL,
        r"frente a los ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "V",
        "What EMT paid for gas in 2023: the bill moves with the gas price.",
    ),
    (
        "emt_investment_2024_eur",
        "emt_cuentas_2024.txt",
        "2025-03-26",
        "el esfuerzo inversor, que supera los 123 millones de euros",
        r"supera los ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "V",
        "All EMT investment in 2024 ('more than'): the highest recent year.",
    ),
    (
        "emt_investment_2025_eur",
        "emt_cuentas_2025_inversion.txt",
        "2026-03-25",
        "una inversión de casi 52,7 millones de euros",
        r"de casi ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "V",
        "All EMT investment in 2025 ('almost').",
    ),
    (
        "emt_passengers_2025",
        "emt_cuentas_2025_inversion.txt",
        "2026-03-25",
        "512 millones de viajeros en bus",
        r"(\d+) millones de viajeros",
        ES,
        "bus trips",
        1e6,
        "V",
        "Trips made on EMT buses in 2025.",
    ),
    (
        "eib_loan_2024_eur",
        "eib_loan_2024.txt",
        "2024-06-18",
        "have signed a €50 million loan",
        r"€(\d+) million loan",
        EN,
        "EUR",
        1e6,
        "V",
        "European Investment Bank loan for 250 electric and 10 hydrogen buses and charging.",
    ),
    (
        "cef_grant_2024_eur",
        "moncloa_cef_2024.txt",
        "2024-04-10",
        "El proyecto recibe 15,4 millones de euros de fondos europeos",
        r"recibe ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "V",
        "EU grant (Connecting Europe Facility) for charging at La Elipa and Sanchinarro.",
    ),
    (
        "emt_own_target_year",
        "elespanol_emt_2033.txt",
        "2026-04-16",
        "El objetivo es que en 2033 toda nuestra flota sea de cero emisiones",
        r"en (\d{4}) toda nuestra flota",
        EN,
        "year",
        1,
        "P",
        "EMT's own target, in the words of its chief executive as reported by a newspaper.",
    ),
    (
        "emt_own_cost_estimate_eur",
        "elespanol_emt_2033.txt",
        "2026-04-16",
        "un coste superior a los 2.000 millones de euros",
        r"superior a los ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "P",
        "EMT's own order of size for 2,200 buses and all infrastructure ('more than'); not a "
        "costed plan.",
    ),
    (
        "battery_warranty_years",
        "electrive_emt_120_buses.txt",
        "2026-03-31",
        "así como de diez años para las baterías",
        r"de (diez) años para las baterías",
        WORD,
        "years",
        1,
        "P",
        "Minimum battery warranty EMT asked for in its 2026-2027 purchase, as reported by trade press.",
    ),
    (
        "battery_kwh_standard_bus",
        "sustainable_bus_irizar_2022.txt",
        "2022",
        "state-of-the-art batteries of more than 430 kWh",
        r"more than (\d+) kWh",
        EN,
        "kWh",
        1,
        "P",
        "Battery of the 12 m buses EMT ordered in 2022 ('more than'), as reported by trade press.",
    ),
    (
        "battery_eur_kwh_2018",
        "hooftman_2018_ebus_tco.txt",
        "2018",
        "Battery cost (€/kWh)* 2018 180 ... 2022 90",
        r"2018 (\d+)",
        EN,
        "EUR per kWh",
        1,
        "P",
        "Bus battery pack price in 2018 in one European study: used as a high bound.",
    ),
    (
        "maintenance_cng_eur_year",
        "hooftman_2018_ebus_tco.txt",
        "2018",
        MAINTENANCE,
        r"€[\d.]+ €([\d.]+) €",
        ES,
        "EUR per bus per year",
        1,
        "P",
        "12 m CNG bus, one European study from operators' feedback, 2018 prices.",
    ),
    (
        "maintenance_bev_eur_year",
        "hooftman_2018_ebus_tco.txt",
        "2018",
        MAINTENANCE,
        r"€([\d.]+)$",
        ES,
        "EUR per bus per year",
        1,
        "P",
        "12 m battery electric bus, same table.",
    ),
    (
        "maintenance_km_year",
        "hooftman_2018_ebus_tco.txt",
        "2018",
        "Annual distance in the model: 60.000 km",
        r"model: ([\d.]+) km",
        ES,
        "km per bus per year",
        1,
        "P",
        "The yearly distance the study's maintenance costs are for.",
    ),
    (
        "cng_nox_g_km",
        "vtt_cr_00544_19_table1.txt",
        "2019",
        BENCH,
        r"0,13 ([\d,]+) 0,26",
        ES,
        "g NOx per km",
        1,
        "P",
        "Two new Euro VI CNG buses on a test bench, cold and hot starts. EMT's older CNG buses "
        "emit more.",
    ),
    (
        "cng_pm_g_km",
        "vtt_cr_00544_19_table1.txt",
        "2019",
        BENCH,
        r"0,26 ([\d,]+)$",
        ES,
        "g particles per km",
        1,
        "P",
        "Same row.",
    ),
    (
        "cng_life_cycle_g_mj",
        "directive_2015_652_annex1.txt",
        "2015-04-20",
        "Compressed Natural Gas in a spark ignition engine | 69,3 | 69,3",
        r"engine \| ([\d,]+) \|",
        ES,
        "g CO2e per MJ",
        1,
        "V",
        "EU default for compressed natural gas over its whole life cycle: extraction, transport, "
        "leaks and burning.",
    ),
    (
        "methane_gwp100",
        "ipcc_ar6_wg1_table_7_15.txt",
        "2021",
        "CH4-fossil 82.5 +/- 25.8 29.8 +/- 11",
        r"25\.8 ([\d.]+) \+/-",
        EN,
        "kg CO2e per kg methane",
        1,
        "V",
        "Warming of fossil methane over 100 years.",
    ),
    (
        "battery_production_low_kg_kwh",
        "ivl_c444_battery_production.txt",
        "2019",
        BATTERY_MADE,
        r"between (\d+) and",
        EN,
        "kg CO2e per kWh of battery",
        1,
        "P",
        "IVL 2019, low end, as reported by a news site (which misprints the unit as g).",
    ),
    (
        "battery_production_high_kg_kwh",
        "ivl_c444_battery_production.txt",
        "2019",
        BATTERY_MADE,
        r"and (\d+) gCO2",
        EN,
        "kg CO2e per kWh of battery",
        1,
        "P",
        "IVL 2019, high end.",
    ),
    (
        "renewable_share_2025_pct",
        "ree_ise_2025.txt",
        "2026-03-11",
        "las renovable produjeron el 55,5% de toda la electricidad",
        r"el ([\d,]+)% de toda",
        ES,
        "% of electricity generated",
        1,
        "V",
        "Spain, 2025.",
    ),
    (
        "renewable_share_2030_pct",
        "pniec_2023_2030_boe.txt",
        "2024-09-23",
        "81% de energia renovable en la generacion electrica",
        r"(\d+)% de energia renovable",
        EN,
        "% of electricity generated",
        1,
        "V",
        "Spain's official target for 2030 (PNIEC 2023-2030).",
    ),
    (
        "madrid_no2_limit_ug_m3",
        "madrid_calidad_aire_2025.txt",
        "2026",
        "el valor limite anual de 40 ug/m3",
        r"anual de (\d+) ug/m3",
        EN,
        "ug NO2 per m3, yearly mean",
        1,
        "V",
        "The legal yearly limit; no Madrid station was above it in 2025.",
    ),
    (
        "madrid_no2_highest_2025_ug_m3",
        "madrid_calidad_aire_2025.txt",
        "2026",
        "Plaza Eliptica con 32 ug/m3",
        r"con (\d+) ug/m3",
        EN,
        "ug NO2 per m3, yearly mean",
        1,
        "V",
        "The highest station in 2025 (Plaza Elíptica).",
    ),
    (
        "eu_no2_limit_2030_ug_m3",
        "directive_2024_2881_annex1.txt",
        "2024-11-20",
        "18 times per calendar year Calendar year 20 μg/m3",
        r"Calendar year (\d+) μg/m3",
        EN,
        "ug NO2 per m3, yearly mean",
        1,
        "V",
        "The EU limit that applies from 1 January 2030.",
    ),
]


def squeeze(text):
    return re.sub(r"\s+", " ", text)


def figure(text, written):
    if written == WORD:
        return WORDS[text]
    if written == ES:
        return float(text.replace(".", "").replace(",", "."))
    return float(text.replace(",", ""))


def header(text, key):
    found = re.search(rf"^{key}: (.+)$", text, re.M)
    if found is None:
        raise SystemExit(f"a raw copy has no '{key}:' line")
    return found.group(1).strip()


def quoted_rows(root):
    rows = {}
    for item, name, date, quote, pattern, written, unit, times, tag, note in VALUES:
        raw = (root / RAW / name).read_text(encoding="utf-8")
        if squeeze(quote) not in squeeze(raw):
            raise SystemExit(f"quote for {item} is not in {RAW}/{name}: {quote}")
        found = re.search(pattern, squeeze(quote))
        if found is None:
            raise SystemExit(f"no figure for {item} in its quote: {quote}")
        rows[item] = {
            "item": item,
            "value": figure(found.group(1), written) * times,
            "unit": unit,
            "class": tag,
            "source_name": header(raw, "Source"),
            "source_url": header(raw, "URL"),
            "published_date": date,
            "quote": quote,
            "raw_file": f"{RAW}/{name}",
            "notes": note,
        }
    return rows


def derived(rows, item, value, unit, tag, how, note):
    rows[item] = {
        "item": item,
        "value": value,
        "unit": unit,
        "class": tag,
        "source_name": how,
        "source_url": "",
        "published_date": "",
        "quote": "",
        "raw_file": "",
        "notes": note,
    }


def build(root):
    rows = quoted_rows(root)
    value = {k: r["value"] for k, r in rows.items()}

    factors = read_table(root / FACTORS)
    name = factors.columns[0]
    heat = factors[
        factors[name].astype(str).str.startswith("cng_implied_lower_heating_value")
    ]
    if len(heat) != 1:
        raise SystemExit(f"{FACTORS} has no single row for the heating value of CNG")
    kwh_per_kg = float(heat.iloc[0, 1])
    derived(
        rows,
        "cng_kwh_per_kg",
        kwh_per_kg,
        "kWh per kg CNG (lower heating value)",
        "D",
        "emission_factors.csv, row cng_implied_lower_heating_value (MITECO factors)",
        "Turns a gas price per kWh into a price per kg.",
    )
    derived(
        rows,
        "electricity_eur_kwh",
        (value["electricity_eur_kwh_2025_s1"] + value["electricity_eur_kwh_2025_s2"])
        / 2,
        "EUR per kWh",
        "P",
        "mean of electricity_eur_kwh_2025_s1 and electricity_eur_kwh_2025_s2",
        "The 2025 price used, constant 2025 euros, without VAT.",
    )
    gas = (value["gas_eur_kwh_2025_s1"] + value["gas_eur_kwh_2025_s2"]) / 2
    derived(
        rows,
        "gas_eur_kwh",
        gas,
        "EUR per kWh",
        "P",
        "mean of gas_eur_kwh_2025_s1 and gas_eur_kwh_2025_s2",
        "The 2025 price used, constant 2025 euros, without VAT.",
    )
    derived(
        rows,
        "cng_eur_kg",
        gas * kwh_per_kg,
        "EUR per kg CNG",
        "P",
        "gas_eur_kwh x cng_kwh_per_kg",
        "The gas only; compression and filling stations are not in it.",
    )
    for kind in ("cng", "bev"):
        derived(
            rows,
            f"maintenance_{kind}_eur_km",
            value[f"maintenance_{kind}_eur_year"] / value["maintenance_km_year"],
            "EUR per km",
            "P",
            f"maintenance_{kind}_eur_year / maintenance_km_year",
            "One study, 2018 prices, 12 m bus. Results in the United States are mixed, so this "
            "is a proxy and is shown as one.",
        )
    return pd.DataFrame(list(rows.values()), columns=COLUMNS)


def main():
    root = project_root()
    table = build(root)
    write_table(table, root / OUT, index=False)
    print(f"saved {OUT} ({len(table)} rows, {len(VALUES)} read from {RAW})")


if __name__ == "__main__":
    main()
