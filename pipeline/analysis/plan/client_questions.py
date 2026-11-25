"""What a client asks beyond capex (tasks T-044 and T-045, decisions D-063 to D-065).

    python pipeline/analysis/plan/client_questions.py

Reads   pipeline/evidence/tables/client_questions_inputs.csv   sourced prices and factors
        pipeline/analysis/handoff/energy_by_year.csv           km, electricity and CNG of S0 and S1
        pipeline/analysis/handoff/path_2032_by_year.csv        the 2032 path
        pipeline/analysis/handoff/path_2032_summary.csv        S0, the 2032 path and S1 side by side
        pipeline/analysis/handoff/roadmap_bus_life_retest.csv  the bus life used
        pipeline/analysis/files/File_4.csv                     buses by technology per year
Writes  pipeline/analysis/handoff/client_questions.csv
            question, item, path, value, unit, tag, note

Nothing here enters capex or the four files. The answers, for S0, the 2032 path and S1:
    running cost    energy and maintenance, 2026-2035, against the 2025 fleet kept as it is
    air             NOx and particles no longer emitted by CNG buses
    left out        what the tank-to-wheel CO2 figure leaves out: the gas chain, battery making
    cleaner grid    CO2 avoided when Spain's electricity reaches its 2030 renewable target
    battery         the cost of one new battery, and when the warranty ends
    paying          the highest year against what EMT invests today
    2030            what S1 needs that EMT has not done
    risks           the size of the main risks

The 2032 path has no energy table of its own: its km, electricity and CNG are read off the line
through S0's years at the path's number of zero-emission buses, as its CO2 is in path_2032.py.
Limits: one weekday times 365 gives 1.21 times EMT's published km, so every yearly total here is
about 20% high, the same in every path; prices are constant 2025 prices.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from pipeline.common import read_table, write_table
from pipeline.settings.settings import load_settings

HAND = ROOT / "pipeline" / "analysis" / "handoff"
FILES = ROOT / "pipeline" / "analysis" / "files"
EVIDENCE = ROOT / "pipeline" / "evidence" / "tables"
OUT = HAND / "client_questions.csv"

SETTINGS = load_settings()
inputs = read_table(EVIDENCE / "client_questions_inputs.csv")
IN = dict(zip(inputs["item"], inputs["value"].astype(float)))
TAG = dict(zip(inputs["item"], inputs["class"]))
energy = read_table(HAND / "energy_by_year.csv")
path32 = read_table(HAND / "path_2032_by_year.csv")
summary = read_table(HAND / "path_2032_summary.csv")
life_table = read_table(HAND / "roadmap_bus_life_retest.csv")
tests = read_table(HAND / "roadmap_assumption_tests.csv")
# assumption: a new grid connection takes two years. The one study that covers Spain says "multiple
# years" and gives no count (Transport & Environment 2025, saved as te_depot_charging_2025.txt).
GRID_YEARS = 2
sweeps = read_table(HAND / "roadmap_sweeps.csv")
MODEL = read_table(HAND / "depots_model.csv")
DEPOT_ORDER = sweeps.loc[
    (sweeps["sweep"] == "allocation") & (sweeps["value"] == "main"), "order"
].iloc[0]
file4 = read_table(FILES / "File_4.csv")
unit_costs = read_table(EVIDENCE / "unit_costs.csv")

S0, P32, S1, NOW, ALL = "S0", "2032 path", "S1", "2025 fleet kept", "all"
YEARS = sorted(int(y) for y in path32["year"])
BASE_YEAR = YEARS[0] - 1
FLEET = int(file4["fleet_total"].iloc[0])
LIFE = int(life_table.loc[life_table["used"], "life_years"].iloc[0])
ELEC_FACTOR = float(SETTINGS["ELEC_TCO2_PER_MWH"])
CNG_FACTOR = float(SETTINGS["CNG_KGCO2_PER_KG"])
BUS_PRICE = float(SETTINGS["BUS_TYPES"]["std12"]["price_eur"])
MJ_PER_KWH = 3.6
DISCOUNT_RATE = (
    0.04  # assumption: a public-sector rate, used only to show the effect of timing
)
COLUMNS = ["km_total", "km_ze", "cng_t", "electricity_mwh"]


def scenario_years(s):
    """km, electricity and CNG of one File 4 scenario, 2025 first."""
    rows = energy[energy["scenario"] == s].sort_values("year").set_index("year")
    return rows[COLUMNS]


def path_2032_years():
    """The 2032 path, read off the line through S0's years at its zero-emission fleet."""
    s0 = scenario_years(0)
    f4 = file4[file4["scenario"] == 0].set_index("year")
    ze = {int(y): FLEET - int(f4.loc[y, "n_cng"]) for y in YEARS}
    first_cng = int(path32.sort_values("year")["n_cng"].iloc[0]) + int(
        path32.sort_values("year")["ze_added"].iloc[0]
    )
    ze[BASE_YEAR] = FLEET - first_cng
    known = sorted((ze[y], y) for y in s0.index)
    xs = [n for n, _ in known]
    out = {BASE_YEAR: s0.loc[BASE_YEAR]}
    for row in path32.itertuples():
        n = FLEET - int(row.n_cng)
        out[int(row.year)] = pd.Series(
            {
                c: float(np.interp(n, xs, [s0.loc[y, c] for _, y in known]))
                for c in COLUMNS
            }
        )
    return pd.DataFrame(out).T[COLUMNS]


TABLES = {S0: scenario_years(0), P32: path_2032_years(), S1: scenario_years(1)}
BASE = TABLES[S0].loc[BASE_YEAR]
# One weekday times 365 gives more km than EMT publishes for a year. Totals for comparing paths keep the
# brief's rule; a figure for one bus, or one set against EMT's accounts, uses the published km.
KM_REAL = float(SETTINGS["PUBLISHED"]["annual_km_2025"]) / float(BASE["km_total"])
SUMMARY = {
    (S0 if r.path == "S0" else S1 if r.path == "S1" else P32): r
    for r in summary.itertuples()
}


def grid_factor(year):
    """Electricity factor when the renewable share rises in a line to its 2030 target, then holds."""
    r0, r1 = IN["renewable_share_2025_pct"], IN["renewable_share_2030_pct"]
    share = r0 + (r1 - r0) * min(max(year - BASE_YEAR, 0), 2030 - BASE_YEAR) / (
        2030 - BASE_YEAR
    )
    return ELEC_FACTOR * (100 - share) / (100 - r0)


def answers():
    rows = []

    def add(question, item, path, value, unit, tag, note=""):
        rows.append(
            {
                "question": question,
                "item": item,
                "path": path,
                "value": float(value),
                "unit": unit,
                "tag": tag,
                "note": note,
            }
        )

    e_mwh = IN["electricity_eur_kwh"] * 1000
    cng_kg = IN["cng_eur_kg"]
    m_cng, m_bev = IN["maintenance_cng_eur_km"], IN["maintenance_bev_eur_km"]

    # ---- the prices used, repeated here so that every number shown is in an analysis table
    q = "running cost"
    add(
        q,
        "electricity_eur_mwh",
        ALL,
        e_mwh,
        "EUR per MWh",
        "P",
        "Eurostat, Spain, band IE, 2025, no VAT",
    )
    add(q, "electricity_cent_kwh", ALL, e_mwh / 10, "cent per kWh", "P")
    add(
        q,
        "gas_eur_mwh",
        ALL,
        IN["gas_eur_kwh"] * 1000,
        "EUR per MWh",
        "P",
        "Eurostat, Spain, band I4, 2025, no VAT",
    )
    add(q, "cng_eur_kg", ALL, cng_kg, "EUR per kg", "P", "gas price x 13.46 kWh per kg")
    add(
        q,
        "cng_kwh_per_kg",
        ALL,
        IN["cng_kwh_per_kg"],
        "kWh per kg",
        "D",
        "MITECO factors",
    )
    add(q, "cng_cent_kg", ALL, cng_kg * 100, "cent per kg", "P")
    add(
        q,
        "maintenance_cng_eur_km",
        ALL,
        m_cng,
        "EUR per km",
        "P",
        "one European study, 2018 prices",
    )
    add(
        q,
        "maintenance_bev_eur_km",
        ALL,
        m_bev,
        "EUR per km",
        "P",
        "one European study, 2018 prices",
    )
    add(q, "maintenance_cng_cent_km", ALL, m_cng * 100, "cent per km", "P")
    add(q, "maintenance_bev_cent_km", ALL, m_bev * 100, "cent per km", "P")
    add(
        q,
        "maintenance_cng_eur_year",
        ALL,
        IN["maintenance_cng_eur_year"],
        "EUR per bus per year",
        "P",
    )
    add(
        q,
        "maintenance_bev_eur_year",
        ALL,
        IN["maintenance_bev_eur_year"],
        "EUR per bus per year",
        "P",
    )
    add(
        q,
        "maintenance_km_year",
        ALL,
        IN["maintenance_km_year"],
        "km per bus per year",
        "P",
    )
    add(
        q,
        "emt_gas_bill_2024_meur",
        ALL,
        IN["emt_gas_bill_2024_eur"] / 1e6,
        "M EUR",
        "V",
        "EMT accounts 2024",
    )
    add(
        q,
        "emt_gas_bill_2023_meur",
        ALL,
        IN["emt_gas_bill_2023_eur"] / 1e6,
        "M EUR",
        "V",
        "EMT accounts 2024",
    )

    def year_cost(r):
        fuel = r["electricity_mwh"] * e_mwh + r["cng_t"] * 1000 * cng_kg
        upkeep = (r["km_total"] - r["km_ze"]) * m_cng + r["km_ze"] * m_bev
        return fuel, upkeep

    base_fuel, base_upkeep = year_cost(BASE)
    add(
        q,
        "energy_meur_year",
        NOW,
        base_fuel / 1e6,
        "M EUR a year",
        "D",
        "the 2025 fleet for one year",
    )
    add(
        q,
        "gas_bill_meur_year",
        NOW,
        BASE["cng_t"] * 1000 * cng_kg / 1e6,
        "M EUR a year",
        "D",
        "modelled gas bill of the 2025 fleet, to compare with EMT's bill",
    )
    add(q, "maintenance_meur_year", NOW, base_upkeep / 1e6, "M EUR a year", "D")
    add(
        q,
        "running_meur_year",
        NOW,
        (base_fuel + base_upkeep) / 1e6,
        "M EUR a year",
        "D",
    )
    n = len(YEARS)
    add(
        q,
        "running_meur",
        NOW,
        n * (base_fuel + base_upkeep) / 1e6,
        "M EUR 2026-2035",
        "D",
    )
    full = TABLES[S1].loc[YEARS[-1]]
    full_fuel, full_upkeep = year_cost(full)
    add(
        q,
        "energy_meur_year",
        "all electric",
        full_fuel / 1e6,
        "M EUR a year",
        "D",
        "one year with no CNG bus",
    )
    add(
        q,
        "maintenance_meur_year",
        "all electric",
        full_upkeep / 1e6,
        "M EUR a year",
        "D",
    )
    add(
        q,
        "running_meur_year",
        "all electric",
        (full_fuel + full_upkeep) / 1e6,
        "M EUR a year",
        "D",
    )
    add(
        q,
        "energy_saving_meur_year",
        "all electric",
        (base_fuel - full_fuel) / 1e6,
        "M EUR a year",
        "D",
    )
    add(
        q,
        "maintenance_saving_meur_year",
        "all electric",
        (base_upkeep - full_upkeep) / 1e6,
        "M EUR a year",
        "D",
    )
    saving_year = base_fuel + base_upkeep - full_fuel - full_upkeep
    add(
        q,
        "running_saving_meur_year",
        "all electric",
        saving_year / 1e6,
        "M EUR a year",
        "D",
        "every year once the fleet is all electric",
    )

    saved = {}
    for name, table in TABLES.items():
        fuel = upkeep = 0.0
        for y in YEARS:
            f, u = year_cost(table.loc[y])
            fuel += f
            upkeep += u
            if name == P32:
                add(
                    q,
                    "running_saving_meur_published_km",
                    str(y),
                    KM_REAL * (base_fuel + base_upkeep - f - u) / 1e6,
                    "M EUR",
                    "D",
                    "saved in this year against the 2025 fleet kept, EMT's published km",
                )
        saved[name] = n * (base_fuel + base_upkeep) - fuel - upkeep
        add(q, "energy_meur", name, fuel / 1e6, "M EUR 2026-2035", "D")
        add(q, "maintenance_meur", name, upkeep / 1e6, "M EUR 2026-2035", "D")
        add(q, "running_meur", name, (fuel + upkeep) / 1e6, "M EUR 2026-2035", "D")
        add(
            q,
            "energy_saving_meur",
            name,
            (n * base_fuel - fuel) / 1e6,
            "M EUR 2026-2035",
            "D",
            "against the 2025 fleet kept",
        )
        add(
            q,
            "maintenance_saving_meur",
            name,
            (n * base_upkeep - upkeep) / 1e6,
            "M EUR 2026-2035",
            "D",
            "against the 2025 fleet kept",
        )
        add(
            q,
            "running_saving_meur",
            name,
            saved[name] / 1e6,
            "M EUR 2026-2035",
            "D",
            "against the 2025 fleet kept",
        )
        capex = float(SUMMARY[name].capex_meur)
        add(
            q,
            "running_saving_pct_of_capex",
            name,
            100 * saved[name] / 1e6 / capex,
            "% of capex",
            "D",
        )
        add(
            q,
            "capex_less_saving_meur",
            name,
            capex - saved[name] / 1e6,
            "M EUR 2026-2035",
            "D",
            "capex less the running cost saved in the decade",
        )
        avoided = float(SUMMARY[name].co2_avoided_t)
        add(
            q,
            "eur_per_t_after_saving",
            name,
            (capex * 1e6 - saved[name]) / avoided,
            "EUR per t CO2",
            "D",
            "capex less running cost saved, per tonne avoided",
        )
    add(
        q,
        "running_saving_meur_more_than_s0",
        P32,
        (saved[P32] - saved[S0]) / 1e6,
        "M EUR 2026-2035",
        "D",
    )
    add(
        q,
        "running_saving_meur_more_than_2032",
        S1,
        (saved[S1] - saved[P32]) / 1e6,
        "M EUR 2026-2035",
        "D",
    )
    cng_bus = float(
        unit_costs.loc[
            unit_costs["item"].str.startswith("New CNG bus, standard 12 m (EMT award"),
            "value_eur",
        ].iloc[0]
    )
    n_new = int(path32["ze_added"].sum())
    per_bus = (
        saving_year * KM_REAL / n_new
    )  # at the km EMT publishes, not the weekday times 365
    add(
        q,
        "cng_bus_price_eur",
        ALL,
        cng_bus,
        "EUR per bus",
        "V",
        "EMT award of 2021, not updated for prices since",
    )
    add(
        q,
        "electric_premium_eur",
        ALL,
        BUS_PRICE - cng_bus,
        "EUR per bus",
        "D",
        "the brief's 12 m electric bus price less the CNG bus price",
    )
    add(
        q,
        "electric_premium_keur",
        ALL,
        (BUS_PRICE - cng_bus) / 1000,
        "thousand EUR per bus",
        "D",
    )
    add(
        q,
        "running_saving_eur_bus_year",
        ALL,
        per_bus,
        "EUR per bus per year",
        "D",
        "the yearly saving shared over the CNG buses replaced",
    )
    add(
        q,
        "running_saving_keur_bus_year",
        ALL,
        per_bus / 1000,
        "thousand EUR per bus per year",
        "D",
    )
    add(
        q,
        "premium_payback_years",
        ALL,
        (BUS_PRICE - cng_bus) / per_bus,
        "years",
        "D",
        "the extra price of an electric bus divided by what it saves a year",
    )
    add(
        q,
        "running_saving_bus_life_keur",
        ALL,
        per_bus * LIFE / 1000,
        "thousand EUR per bus",
        "D",
        "saved over the bus life",
    )
    add(
        q,
        "premium_covered_pct",
        ALL,
        100 * per_bus * LIFE / (BUS_PRICE - cng_bus),
        "% of the extra price",
        "D",
        "share of the extra price paid back by running costs in the bus life",
    )
    add(
        q,
        "premium_not_covered_meur",
        ALL,
        n_new * (BUS_PRICE - cng_bus - per_bus * LIFE) / 1e6,
        "M EUR",
        "D",
        "the part not paid back, for all CNG buses replaced",
    )
    add(
        q,
        "premium_not_covered_keur",
        ALL,
        (BUS_PRICE - cng_bus - per_bus * LIFE) / 1000,
        "thousand EUR per bus",
        "D",
        "the part of the extra price that running costs do not pay back in the bus life",
    )

    # ---- at the km EMT publishes; the extra cost of going electric; the effect of timing
    add(
        q,
        "km_published_pct_of_modelled",
        ALL,
        100 * KM_REAL,
        "% of the modelled km",
        "D",
        "EMT's published km for 2025 against one weekday times 365",
    )
    add(
        q,
        "gas_bill_meur_year_published_km",
        NOW,
        BASE["cng_t"] * 1000 * cng_kg * KM_REAL / 1e6,
        "M EUR a year",
        "D",
        "modelled gas bill of the 2025 fleet at the published km",
    )
    add(
        q,
        "running_saving_meur_year_published_km",
        "all electric",
        saving_year * KM_REAL / 1e6,
        "M EUR a year",
        "D",
    )
    for name in TABLES:
        add(
            q,
            "running_saving_meur_published_km",
            name,
            saved[name] * KM_REAL / 1e6,
            "M EUR 2026-2035",
            "D",
            "the saving at the km EMT publishes",
        )
    p32 = SUMMARY[P32]
    depot_side = float(p32.charger_meur) + float(p32.works_meur) + float(p32.grid_meur)
    extra = n_new * (BUS_PRICE - cng_bus) / 1e6 + depot_side
    add(
        q,
        "depot_side_meur",
        ALL,
        depot_side,
        "M EUR",
        "D",
        "chargers, depot works and grid",
    )
    add(
        q,
        "electric_extra_meur",
        ALL,
        extra,
        "M EUR",
        "D",
        "what going electric adds to renewing with CNG buses: the extra bus price and the depot side",
    )
    for name in TABLES:
        avoided = float(SUMMARY[name].co2_avoided_t)
        add(
            q,
            "electric_extra_eur_per_t",
            name,
            extra * 1e6 / avoided,
            "EUR per t CO2",
            "D",
            "the extra cost of going electric per tonne avoided",
        )
        add(
            q,
            "electric_extra_eur_per_t_after_saving",
            name,
            (extra * 1e6 - saved[name]) / avoided,
            "EUR per t CO2",
            "D",
            "the same, less the running cost saved in the decade",
        )
    add(
        q,
        "discount_rate_pct",
        ALL,
        100 * DISCOUNT_RATE,
        "% a year",
        "A",
        "used only to show the effect of timing",
    )
    by_year = {
        S0: {
            int(r.year): float(r.capex_meur)
            for r in file4[file4["scenario"] == 0].itertuples()
        },
        S1: {
            int(r.year): float(r.capex_meur)
            for r in file4[file4["scenario"] == 1].itertuples()
        },
        P32: {int(r.year): float(r.capex_meur) for r in path32.itertuples()},
    }
    for name, years in by_year.items():
        worth = sum(
            c / (1 + DISCOUNT_RATE) ** (y - BASE_YEAR) for y, c in years.items()
        )
        add(
            q,
            "capex_discounted_meur",
            name,
            worth,
            "M EUR, value in 2025",
            "A",
            "capex of each year discounted to 2025",
        )

    add(
        "air",
        "eu_no2_limit_2030",
        ALL,
        IN["eu_no2_limit_2030_ug_m3"],
        "ug per m3",
        "V",
        "applies from 1 January 2030",
    )
    # ---- air
    q = "air"
    add(
        q,
        "cng_nox_g_km",
        ALL,
        IN["cng_nox_g_km"],
        "g per km",
        "P",
        "two new Euro VI CNG buses on a test bench",
    )
    add(q, "cng_pm_g_km", ALL, IN["cng_pm_g_km"], "g per km", "P")
    add(q, "cng_pm_mg_km", ALL, IN["cng_pm_g_km"] * 1000, "mg per km", "P")
    base_cng_km = BASE["km_total"] - BASE["km_ze"]
    add(q, "cng_mkm_year", NOW, base_cng_km / 1e6, "M km a year", "D")
    add(
        q,
        "nox_t_year",
        NOW,
        base_cng_km * IN["cng_nox_g_km"] / 1e6,
        "t NOx a year",
        "D",
        "all CNG buses of the 2025 fleet",
    )
    add(
        q,
        "pm_t_year",
        NOW,
        base_cng_km * IN["cng_pm_g_km"] / 1e6,
        "t particles a year",
        "D",
    )
    for name, table in TABLES.items():
        km = sum(
            base_cng_km - (table.loc[y, "km_total"] - table.loc[y, "km_ze"])
            for y in YEARS
        )
        add(
            q,
            "nox_avoided_t",
            name,
            km * IN["cng_nox_g_km"] / 1e6,
            "t NOx 2026-2035",
            "D",
        )
        add(
            q,
            "pm_avoided_t",
            name,
            km * IN["cng_pm_g_km"] / 1e6,
            "t particles 2026-2035",
            "D",
        )
    add(q, "madrid_no2_limit", ALL, IN["madrid_no2_limit_ug_m3"], "ug per m3", "V")
    add(
        q,
        "madrid_no2_highest_2025",
        ALL,
        IN["madrid_no2_highest_2025_ug_m3"],
        "ug per m3",
        "V",
        "Plaza Elíptica",
    )
    add(
        q,
        "passengers_2025_million",
        ALL,
        IN["emt_passengers_2025"] / 1e6,
        "M trips",
        "V",
    )

    # ---- what the CO2 figure leaves out
    q = "left out"
    tailpipe = CNG_FACTOR * 1000 / (IN["cng_kwh_per_kg"] * MJ_PER_KWH)
    chain = IN["cng_life_cycle_g_mj"] / tailpipe - 1
    add(
        q,
        "cng_tailpipe_g_mj",
        ALL,
        tailpipe,
        "g CO2e per MJ",
        "D",
        "the factor used in the four files",
    )
    add(
        q,
        "cng_life_cycle_g_mj",
        ALL,
        IN["cng_life_cycle_g_mj"],
        "g CO2e per MJ",
        "V",
        "EU default, Directive 2015/652",
    )
    add(
        q,
        "gas_chain_pct",
        ALL,
        100 * chain,
        "% on top of tailpipe",
        "D",
        "extraction, transport and leaks of the gas",
    )
    add(q, "methane_gwp100", ALL, IN["methane_gwp100"], "kg CO2e per kg", "V")
    battery_kwh = IN["battery_kwh_standard_bus"]
    add(q, "battery_kwh", ALL, battery_kwh, "kWh", "P")
    add(
        q,
        "battery_production_low_kg_kwh",
        ALL,
        IN["battery_production_low_kg_kwh"],
        "kg CO2e per kWh",
        "P",
    )
    add(
        q,
        "battery_production_high_kg_kwh",
        ALL,
        IN["battery_production_high_kg_kwh"],
        "kg CO2e per kWh",
        "P",
    )
    add(
        q,
        "battery_production_low_t_bus",
        ALL,
        battery_kwh * IN["battery_production_low_kg_kwh"] / 1000,
        "t CO2e per bus",
        "D",
    )
    add(
        q,
        "battery_production_high_t_bus",
        ALL,
        battery_kwh * IN["battery_production_high_kg_kwh"] / 1000,
        "t CO2e per bus",
        "D",
    )
    for name, table in TABLES.items():
        cng_saved = sum(BASE["cng_t"] - table.loc[y, "cng_t"] for y in YEARS)
        extra = cng_saved * CNG_FACTOR * chain
        n_new = int(
            path32["ze_added"].sum()
        )  # every CNG bus is replaced by 2035 on every path
        low = n_new * battery_kwh * IN["battery_production_low_kg_kwh"] / 1000
        high = n_new * battery_kwh * IN["battery_production_high_kg_kwh"] / 1000
        avoided = float(SUMMARY[name].co2_avoided_t)
        add(
            q,
            "gas_chain_extra_avoided_kt",
            name,
            extra / 1000,
            "kt CO2e 2026-2035",
            "D",
            "avoided on top of the reported figure",
        )
        add(
            q,
            "battery_production_low_kt",
            name,
            low / 1000,
            "kt CO2e",
            "D",
            "making the batteries of the buses that replace CNG",
        )
        add(q, "battery_production_high_kt", name, high / 1000, "kt CO2e", "D")
        add(
            q,
            "avoided_with_both_low_kt",
            name,
            (avoided + extra - high) / 1000,
            "kt CO2e 2026-2035",
            "D",
            "reported + gas chain - batteries (high)",
        )
        add(
            q,
            "avoided_with_both_high_kt",
            name,
            (avoided + extra - low) / 1000,
            "kt CO2e 2026-2035",
            "D",
            "reported + gas chain - batteries (low)",
        )
    add(q, "cng_buses_replaced", ALL, int(path32["ze_added"].sum()), "buses", "D")

    # ---- cleaner grid
    q = "cleaner grid"
    add(q, "renewable_share_2025_pct", ALL, IN["renewable_share_2025_pct"], "%", "V")
    add(q, "renewable_share_2030_pct", ALL, IN["renewable_share_2030_pct"], "%", "V")
    add(q, "grid_factor_2025_g_kwh", ALL, ELEC_FACTOR * 1000, "g CO2e per kWh", "V")
    add(
        q,
        "grid_factor_2030_g_kwh",
        ALL,
        grid_factor(2030) * 1000,
        "g CO2e per kWh",
        "A",
        "falls with the non-renewable share",
    )
    for name, table in TABLES.items():
        gain = sum(
            (table.loc[y, "electricity_mwh"] - BASE["electricity_mwh"])
            * (ELEC_FACTOR - grid_factor(y))
            for y in YEARS
        )
        avoided = float(SUMMARY[name].co2_avoided_t)
        add(q, "avoided_kt", name, (avoided + gain) / 1000, "kt CO2e 2026-2035", "A")
        add(q, "avoided_gain_pct", name, 100 * gain / avoided, "% more avoided", "A")

    # ---- battery
    q = "battery"
    pack = battery_kwh * IN["battery_eur_kwh_2018"]
    add(q, "warranty_years", ALL, IN["battery_warranty_years"], "years", "P")
    add(q, "bus_life_years", ALL, LIFE, "years", "D")
    add(
        q,
        "years_after_warranty",
        ALL,
        LIFE - IN["battery_warranty_years"],
        "years",
        "D",
    )
    add(
        q,
        "battery_eur_kwh",
        ALL,
        IN["battery_eur_kwh_2018"],
        "EUR per kWh",
        "P",
        "2018 price, a high bound",
    )
    add(q, "pack_eur", ALL, pack, "EUR per bus", "D")
    add(q, "pack_keur", ALL, pack / 1000, "thousand EUR per bus", "D")
    add(
        q,
        "pack_pct_of_bus_price",
        ALL,
        100 * pack / BUS_PRICE,
        "% of the bus price",
        "D",
    )
    n_new = int(path32["ze_added"].sum())
    add(
        q,
        "all_packs_meur",
        ALL,
        n_new * pack / 1e6,
        "M EUR",
        "D",
        "one new battery for every bus that replaces a CNG bus: a high bound",
    )
    first_big = int(
        path32.loc[path32["ze_added"] == path32["ze_added"].max(), "year"].iloc[0]
    )
    add(
        q,
        "first_warranty_end_year",
        P32,
        first_big + IN["battery_warranty_years"],
        "year",
        "D",
        "warranty end of the first full-pace year's buses",
    )

    # ---- paying for it
    q = "paying"
    p = SUMMARY[P32]
    inv25, inv24 = (
        IN["emt_investment_2025_eur"] / 1e6,
        IN["emt_investment_2024_eur"] / 1e6,
    )
    add(q, "emt_investment_2025_meur", ALL, inv25, "M EUR", "V")
    add(q, "emt_investment_2024_meur", ALL, inv24, "M EUR", "V")
    for name in TABLES:
        s = SUMMARY[name]
        add(
            q,
            "capex_meur_a_year",
            name,
            float(s.capex_meur) / n,
            "M EUR a year",
            "D",
            "average of 2026-2035",
        )
        add(
            q,
            "highest_year_times_2025",
            name,
            float(s.highest_year_meur) / inv25,
            "times",
            "D",
        )
        add(
            q,
            "highest_year_times_2024",
            name,
            float(s.highest_year_meur) / inv24,
            "times",
            "D",
        )
    add(q, "eib_loan_meur", ALL, IN["eib_loan_2024_eur"] / 1e6, "M EUR", "V")
    add(q, "cef_grant_meur", ALL, IN["cef_grant_2024_eur"] / 1e6, "M EUR", "V")
    known = (IN["eib_loan_2024_eur"] + IN["cef_grant_2024_eur"]) / 1e6
    add(
        q,
        "eu_funding_known_meur",
        ALL,
        known,
        "M EUR",
        "D",
        "the loan and the grant together",
    )
    add(
        q,
        "eu_funding_known_pct_of_capex",
        P32,
        100 * known / float(p.capex_meur),
        "% of capex",
        "D",
    )
    add(q, "emt_own_target_year", ALL, IN["emt_own_target_year"], "year", "P")
    add(
        q,
        "emt_own_cost_estimate_meur",
        ALL,
        IN["emt_own_cost_estimate_eur"] / 1e6,
        "M EUR",
        "P",
    )
    add(
        q,
        "emt_own_cost_estimate_bn",
        ALL,
        IN["emt_own_cost_estimate_eur"] / 1e9,
        "bn EUR",
        "P",
    )

    old_bev = FLEET - n_new - int(file4["n_h2"].iloc[0])
    add(
        q,
        "electric_buses_2025",
        ALL,
        old_bev,
        "buses",
        "V",
        "battery buses already in the fleet",
    )
    add(
        q,
        "existing_packs_meur",
        ALL,
        old_bev * pack / 1e6,
        "M EUR",
        "D",
        "one new battery for each battery bus already in the fleet: a high bound, not costed in the plan",
    )
    most = path32.loc[path32["buses_bought"].idxmax()]
    add(
        q,
        "buses_bought_most",
        P32,
        int(most.buses_bought),
        "buses in one year",
        "D",
        "with the renewal of old electric buses",
    )
    add(q, "buses_bought_most_year", P32, int(most.year), "year", "D")
    add(
        q,
        "renewals_in_that_year",
        P32,
        int(most.buses_bought) - int(most.ze_added),
        "buses",
        "D",
    )

    # ---- what 2030 would need
    s0_rows = file4[file4["scenario"] == 0].sort_values("year")
    steps = (-s0_rows["n_cng"].diff()).tolist()
    steps[0] = n_new - sum(steps[1:])
    add(
        "2030",
        "s0_pace_adjusted_mean",
        S0,
        sum(steps) / len(steps),
        "buses a year",
        "D",
        "S0's zero-emission buses added per year, 2026-2035",
    )
    add("2030", "s0_pace_adjusted_min", S0, min(steps), "buses a year", "D")
    add("2030", "s0_pace_adjusted_max", S0, max(steps), "buses a year", "D")
    q = "2030"
    delivery = tests.loc[
        tests["variable"] == "delivery capacity for the earliest credible year"
    ].iloc[0]
    by_rate = ast.literal_eval(delivery["value_tested"])
    best = max(by_rate)
    s1 = SUMMARY[S1]
    add(q, "best_year_buses", ALL, best, "buses a year", "V")
    add(q, "s1_buses_a_year", S1, int(s1.buses_a_year_at_most), "buses a year", "D")
    add(
        q,
        "s1_buses_above_best",
        S1,
        int(s1.buses_a_year_at_most) - best,
        "buses a year",
        "D",
    )
    add(
        q,
        "s1_pct_above_best",
        S1,
        100 * (int(s1.buses_a_year_at_most) / best - 1),
        "%",
        "D",
    )
    add(
        q,
        "s1_highest_year_more_meur",
        S1,
        float(s1.highest_year_meur) - float(p.highest_year_meur),
        "M EUR",
        "D",
    )
    add(
        q,
        "s1_early_value_more_meur",
        S1,
        float(s1.early_value_meur) - float(p.early_value_meur),
        "M EUR",
        "D",
    )
    add(
        q,
        "s1_co2_more_kt",
        S1,
        (float(s1.co2_avoided_t) - float(p.co2_avoided_t)) / 1000,
        "kt CO2",
        "D",
    )

    # ---- risks
    q = "risks"
    add(
        q,
        "bus_price_10pct_meur",
        P32,
        0.10 * float(p.bus_meur),
        "M EUR",
        "D",
        "a 10% change in the bus price",
    )
    add(
        q,
        "bus_share_of_capex_pct",
        P32,
        100 * float(p.bus_meur) / float(p.capex_meur),
        "% of capex",
        "D",
    )
    for rate, year in sorted(by_rate.items()):
        add(q, f"last_cng_year_at_{rate}_a_year", ALL, year, "year", "D")
    add(
        q,
        "gas_bill_swing_meur",
        ALL,
        (IN["emt_gas_bill_2023_eur"] - IN["emt_gas_bill_2024_eur"]) / 1e6,
        "M EUR",
        "V",
        "EMT's gas bill fell this much in one year",
    )
    return pd.DataFrame(rows)


def covered_without_charging(duties, spares):
    """Trips that still run on the day after a night with no charging.

    Each bus keeps what its own duty left in the battery; a bus can take any duty of its bus type
    that fits in what it has left. Spare buses are full. Smallest need first, on the bus with the
    least charge that still fits: this gives the most duties that can run.
    """
    run_trips = run_duties = 0
    for kind, rows in duties.groupby("bus_type"):
        left = sorted(1 - rows["km_with_depot_runs"] / rows["range_km"])
        if kind == "Standard":
            left = sorted(left + [1.0] * spares)
        need = sorted(
            zip(rows["km_with_depot_runs"] / rows["range_km"], rows["n_trips"])
        )
        i = 0
        for share, trips in need:
            while i < len(left) and left[i] < share:
                i += 1
            if i == len(left):
                break
            i += 1
            run_duties += 1
            run_trips += int(trips)
    return run_duties, run_trips


def edge_cases(table):
    """The edge cases of decision D-064, from the answers so far and the tables of the notebooks."""
    got = {(r.item, r.path): float(r.value) for r in table.itertuples()}
    rows = []

    def add(question, item, path, value, unit, tag, note=""):
        rows.append(
            {
                "question": question,
                "item": item,
                "path": path,
                "value": float(value),
                "unit": unit,
                "tag": tag,
                "note": note,
            }
        )

    duties = read_table(HAND / "duties_recut.csv")
    by_year = read_table(HAND / "duty_recut_by_year.csv")
    works = read_table(HAND / "depot_works_summary.csv")
    file3 = read_table(FILES / "File_3.csv")
    p = SUMMARY[P32]
    capex = float(p.capex_meur)

    # ---- how to pay, year by year, for the 2032 path
    # What the same buses would cost as gas buses is paid as they are bought. The rest is borrowed as it
    # is spent. Each year the running cost saved (at EMT's published km) and one fixed sum from the city
    # and the Consorcio pay the debt down; the fixed sum is the one that clears it when the loan ends.
    q = "financing"
    extra = got[("electric_extra_meur", ALL)]
    anyway = capex - extra
    years = len(YEARS)
    rate = DISCOUNT_RATE
    term = int(IN["eib_tenor_years"])
    p_years = path32.sort_values("year").set_index("year")
    bought = p_years["buses_bought"].astype(float)
    extra_year = {
        int(y): float(p_years.loc[y, "capex_meur"]) - anyway * bought[y] / bought.sum()
        for y in YEARS
    }
    full_saving = got[("running_saving_meur_year_published_km", "all electric")]
    peak_year = int(SUMMARY[P32].highest_year)
    last = peak_year + term - 1
    span = list(range(YEARS[0], last + 1))
    saving = {
        y: got.get(("running_saving_meur_published_km", str(y)), full_saving)
        for y in span
    }

    def debt_path(city, spent=None):
        spent = extra_year if spent is None else spent
        debt, out = 0.0, {}
        for y in span:
            debt = debt * (1 + rate) + spent.get(y, 0.0) - saving[y] - city
            out[y] = debt
        return out

    end0, end1 = debt_path(0.0)[last], debt_path(1.0)[last]
    city = end0 / (end0 - end1)
    debt = debt_path(city)
    top = max(debt, key=debt.get)
    add(
        q,
        "renewal_anyway_meur",
        P32,
        anyway,
        "M EUR",
        "D",
        "the same buses bought as gas buses",
    )
    add(q, "renewal_anyway_meur_a_year", P32, anyway / years, "M EUR a year", "D")
    add(q, "renewal_anyway_pct_of_capex", P32, 100 * anyway / capex, "% of capex", "D")
    add(
        q,
        "borrowed_extra_meur",
        P32,
        extra,
        "M EUR",
        "D",
        "the extra cost of going electric, borrowed as it is spent",
    )
    add(q, "borrowed_extra_pct_of_capex", P32, 100 * extra / capex, "% of capex", "D")
    add(
        q,
        "loan_rate_pct",
        ALL,
        100 * rate,
        "% a year",
        "A",
        "assumed, as the discount rate",
    )
    add(
        q,
        "loan_years",
        ALL,
        term,
        "years",
        "V",
        "the length of the EIB's 2024 loan to EMT",
    )
    add(
        q,
        "loan_end_year",
        P32,
        last,
        "year",
        "A",
        "the highest year plus the length of the loan",
    )
    add(q, "debt_peak_meur", P32, debt[top], "M EUR", "P", "the most that is owed")
    add(q, "debt_peak_year", P32, top, "year", "P")
    add(q, "debt_peak_pct_of_capex", P32, 100 * debt[top] / capex, "% of capex", "P")
    add(
        q,
        "saving_meur_a_year",
        P32,
        full_saving,
        "M EUR a year",
        "P",
        "the running cost saved once all electric, EMT's published km",
    )
    add(
        q,
        "city_meur_a_year",
        P32,
        city,
        "M EUR a year",
        "P",
        "the fixed yearly sum that clears the debt when the loan ends",
    )
    add(q, "city_years", P32, len(span), "years", "P")
    add(
        q,
        "city_cent_per_trip",
        P32,
        100 * city * 1e6 / IN["emt_passengers_2025"],
        "cent per bus trip",
        "P",
        "on 2025's trips",
    )
    add(
        q,
        "city_times_2025_contribution",
        P32,
        city * 1e6 / IN["city_contribution_2025_eur"],
        "times",
        "P",
        "against what the City Council paid EMT in 2025",
    )
    for y in YEARS:
        add(
            q,
            "extra_meur",
            str(y),
            extra_year[y],
            "M EUR",
            "D",
            "capex above the same buses as gas buses",
        )
        add(
            q, "debt_meur", str(y), debt[y], "M EUR", "P", "owed at the end of the year"
        )
    add(
        q,
        "eib_max_share_pct",
        ALL,
        IN["eib_max_share_pct"],
        "% of project cost",
        TAG["eib_max_share_pct"],
    )
    add(q, "eib_max_meur", P32, IN["eib_max_share_pct"] / 100 * capex, "M EUR", "D")
    add(
        q,
        "region_green_bond_coupon_pct",
        ALL,
        IN["region_green_bond_coupon_pct"],
        "% a year",
        "P",
        "what the Madrid region paid in 2026, for scale",
    )
    add(
        q,
        "city_contribution_2025_meur",
        ALL,
        IN["city_contribution_2025_eur"] / 1e6,
        "M EUR",
        "P",
        "what the City Council paid EMT in 2025",
    )
    add(
        q,
        "crtm_payment_2025_meur",
        ALL,
        IN["crtm_payment_2025_eur"] / 1e6,
        "M EUR",
        "P",
        "what the Consorcio paid EMT in 2025",
    )
    add(
        q,
        "emt_investment_2027_budget_meur",
        ALL,
        IN["emt_investment_2027_budget_eur"] / 1e6,
        "M EUR",
        "P",
        "EMT's draft budget for 2027",
    )
    add(
        q,
        "emt_buses_2027_budget",
        ALL,
        IN["emt_buses_2027_budget"],
        "electric buses",
        "P",
    )
    add(q, "path_buses_2027", P32, float(bought[2027]), "buses", "D")
    add(
        q,
        "path_capex_2027_meur",
        P32,
        float(p_years.loc[2027, "capex_meur"]),
        "M EUR",
        "D",
    )
    add(
        q,
        "lease_framework_meur",
        ALL,
        IN["lease_framework_eur"] / 1e6,
        "M EUR",
        "P",
        "a Spanish operator's lease framework, 2026",
    )
    add(
        q,
        "afif_awarded_2025_meur",
        ALL,
        IN["afif_awarded_2025_eur"] / 1e6,
        "M EUR",
        "V",
        "EU charging grants, all of Europe; the call is closed",
    )
    add(
        q,
        "social_climate_fleets_meur",
        ALL,
        IN["social_climate_fleets_eur"] / 1e6,
        "M EUR",
        "V",
        "all of Spain, 2026-2032, draft",
    )
    add(
        q,
        "prtr_buses_grant_meur",
        ALL,
        IN["prtr_buses_grant_eur"] / 1e6,
        "M EUR",
        "V",
        "closed in 2025",
    )
    add(q, "prtr_buses", ALL, IN["prtr_buses"], "electric buses", "V")
    add(
        q,
        "prtr_grant_keur_per_bus",
        ALL,
        IN["prtr_buses_grant_eur"] / IN["prtr_buses"] / 1e3,
        "thousand EUR per bus",
        "D",
    )

    # ---- what EMT gets for the gas buses that leave (D-065)
    q = "resale"
    price = IN["resale_eur_per_bus"]
    cng = {BASE_YEAR: got[("cng_buses_replaced", ALL)]}
    cng.update({int(r.year): float(r.n_cng) for r in path32.itertuples()})
    leaving = {y: cng[y - 1] - cng[y] for y in YEARS}
    co2 = float(SUMMARY[P32].co2_avoided_t)
    add(
        q,
        "resale_lot_eur",
        ALL,
        IN["resale_lot_eur"],
        "EUR",
        "P",
        "two broken CNG vehicles sold for parts, 2024",
    )
    add(q, "resale_lot_buses", ALL, IN["resale_lot_buses"], "vehicles", "P")
    add(q, "resale_eur_per_bus", ALL, price, "EUR per bus", "P", "a floor")
    add(
        q,
        "donated_buses_2023",
        ALL,
        IN["donated_buses_2023"],
        "buses",
        "V",
        "given away, fully written off",
    )
    add(q, "gas_buses_leaving", P32, sum(leaving.values()), "buses", "D")
    add(
        q,
        "eur_per_t",
        P32,
        float(SUMMARY[P32].eur_per_t),
        "EUR per t CO2",
        "D",
        "capex per tonne, before any resale",
    )
    for name, times in (("floor", 1), ("ten times the floor", 10)):
        income = {y: times * price * leaving[y] / 1e6 for y in YEARS}
        total = sum(income.values())
        spent = {y: extra_year[y] - income[y] for y in YEARS}
        e0, e1 = debt_path(0.0, spent)[last], debt_path(1.0, spent)[last]
        add(
            q,
            "price_eur_per_bus",
            name,
            times * price,
            "EUR per bus",
            "P" if times == 1 else "A",
        )
        add(q, "resale_meur", name, total, "M EUR", "P" if times == 1 else "A")
        add(q, "resale_pct_of_capex", name, 100 * total / capex, "% of capex", "P")
        add(
            q,
            "resale_pct_of_early_value",
            name,
            100 * total / float(SUMMARY[P32].early_value_meur),
            "% of the gas buses written off early",
            "P",
        )
        add(q, "capex_less_resale_meur", name, capex - total, "M EUR", "P")
        add(
            q,
            "eur_per_t_less_resale",
            name,
            (capex - total) * 1e6 / co2,
            "EUR per t CO2",
            "P",
        )
        add(
            q, "city_meur_a_year_with_resale", name, e0 / (e0 - e1), "M EUR a year", "P"
        )

    # ---- a hot day, a cold day, an aged battery: the duties against a shorter range
    q = "weather and age"
    n = len(duties)
    km, rng = duties["km_with_depot_runs"], duties["range_km"]
    spares = int(
        by_year.sort_values(["scenario", "year"])["buses_not_in_a_duty"].iloc[-1]
    )
    hot, cold = IN["hot_day_range_loss_pct"], IN["cold_day_uplift_pct"]
    soh = IN["battery_soh_warranty_pct"]
    cases = {
        "hot day": 1 - hot / 100,
        "cold day": 1 / (1 + cold / 100),
        "aged battery": soh / 100,
        "hot day, aged battery": soh / 100 * (1 - hot / 100),
    }
    add(
        q,
        "duties",
        ALL,
        n,
        "duties",
        "D",
        "every bus-day of the all-electric fleet after the re-cut",
    )
    add(
        q,
        "hot_day_range_loss_pct",
        ALL,
        hot,
        "% of the range",
        TAG["hot_day_range_loss_pct"],
    )
    add(
        q, "cold_day_uplift_pct", ALL, cold, "% more energy", TAG["cold_day_uplift_pct"]
    )
    add(
        q,
        "battery_soh_warranty_pct",
        ALL,
        soh,
        "% of capacity",
        TAG["battery_soh_warranty_pct"],
    )
    add(
        q,
        "spare_buses",
        ALL,
        spares,
        "buses",
        "D",
        "buses in no duty on the reference day",
    )
    add(q, "spare_buses_pct", ALL, 100 * spares / n, "% of duties", "D")
    for name, f in cases.items():
        short = km > rng * f
        add(q, "range_pct", name, 100 * f, "% of the range", "D")
        add(
            q,
            "range_km_standard",
            name,
            float(SETTINGS["BUS_TYPES"]["std12"]["range_km"]) * f,
            "km",
            "D",
        )
        add(q, "duties_short", name, int(short.sum()), "duties", "P")
        add(q, "duties_short_pct", name, 100 * short.mean(), "% of duties", "P")
        add(q, "duties_ok_pct", name, 100 - 100 * short.mean(), "% of duties", "P")
        add(
            q,
            "topup_km_average",
            name,
            float((km - rng * f)[short].mean()) if short.any() else 0.0,
            "km",
            "P",
            "what a short duty lacks, on average",
        )
        lack_kwh = (
            float((km - rng * f)[short].mean()) if short.any() else 0.0
        ) * float(SETTINGS["BUS_TYPES"]["std12"]["kwh_per_km"])
        add(
            q,
            "topup_minutes_average",
            name,
            60 * lack_kwh / float(SETTINGS["CHARGER_KW"]),
            "minutes on a depot charger",
            "P",
            "at a standard bus's energy per km",
        )

    # ---- a night without grid
    q = "night without grid"
    run_duties, run_trips = covered_without_charging(duties, spares)
    trips = int(duties["n_trips"].sum())
    add(q, "duties_run", "all electric", run_duties, "duties", "D")
    add(
        q,
        "trips_run_pct",
        "all electric",
        100 * run_trips / trips,
        "% of trips",
        "D",
        "the day after a night with no charging",
    )
    add(
        q,
        "trips_lost_pct",
        "all electric",
        100 - 100 * run_trips / trips,
        "% of trips",
        "D",
    )
    add(
        q,
        "night_energy_mwh",
        "all electric",
        float(file3["night_energy_mwh"].sum()),
        "MWh a night",
        "D",
    )
    add(
        q,
        "blackout_2025_hours",
        ALL,
        IN["blackout_2025_hours"],
        "hours",
        TAG["blackout_2025_hours"],
        "the longest anywhere in Spain",
    )
    add(
        q,
        "blackout_restored_hour",
        ALL,
        IN["blackout_restored_hour"],
        "hour of the next morning",
        "V",
    )
    add(
        q,
        "emt_passengers_blackout_day_m",
        ALL,
        IN["emt_passengers_blackout_day"] / 1e6,
        "million bus trips",
        "P",
        "a record, on the day of the blackout",
    )
    add(
        q,
        "charge_hours",
        ALL,
        float(SETTINGS["CHARGE_HOURS"]),
        "hours",
        "V",
        "the brief's night window",
    )
    lost_share = 1 - run_trips / trips
    for row in path32.sort_values("year").itertuples():
        electric = float(row.ze_share_pct) / 100
        add(
            q,
            "trips_run_pct",
            f"{int(row.year)}",
            100 * (1 - electric * lost_share),
            "% of trips",
            "D",
            "gas buses run as usual",
        )

    # ---- the grid connection, depot by depot, and the order of the 2032 path
    q = "depots"
    order = [s.strip() for s in str(DEPOT_ORDER).split(">")]
    share = {int(r.year): float(r.ze_share_pct) for r in path32.itertuples()}
    total = float(file3["buses_assigned"].sum())
    done = 0.0
    for rank, name in enumerate(order, 1):
        d = file3[file3["depot_name"].str.startswith(name[:5])].iloc[0]
        done += float(d.buses_assigned)
        year = max(
            min(y for y, s in share.items() if s >= 100 * done / total - 0.5),
            int(d.conversion_year),
        )
        planned = float(
            MODEL.loc[
                MODEL["depot_name"] == d.depot_name, "connection_mw_announced_2030"
            ].iloc[0]
        )
        gap = max(float(d.peak_mw_managed) - planned, 0.0)
        add(q, "order", d.depot_name, rank, "place in the order", "D")
        add(
            q,
            "all_electric_year",
            d.depot_name,
            year,
            "year",
            "D",
            "first year the 2032 path has enough electric buses for this depot and those before it, and not before its year in File 3",
        )
        add(q, "need_mw", d.depot_name, float(d.peak_mw_managed), "MW", "D")
        add(q, "has_mw", d.depot_name, float(d.connection_mw_estimate), "MW", "D")
        add(
            q,
            "planned_mw",
            d.depot_name,
            planned,
            "MW",
            "D",
            "with what EMT has already announced",
        )
        add(q, "gap_mw", d.depot_name, gap, "MW", "D")
        add(q, "buses", d.depot_name, float(d.buses_assigned), "buses", "D")
        under = works[
            (works["scenario"] == 1)
            & works["depots_under_works"].fillna("").str.contains(d.depot_name[:5])
        ]
        if len(under):
            add(
                q,
                "works_first_year",
                d.depot_name,
                int(under["year"].min()),
                "year",
                "D",
            )
            add(
                q,
                "works_last_year",
                d.depot_name,
                int(under["year"].max()),
                "year",
                "D",
            )
        if gap > 0:
            apply = year - GRID_YEARS
            add(
                q,
                "apply_by_year",
                d.depot_name,
                apply,
                "year",
                "A",
                "the year the depot is all electric, less the connection time",
            )
            add(
                q,
                "slack_years",
                d.depot_name,
                apply - YEARS[0],
                "years",
                "A",
                "after the first year of the plan",
            )
    add(
        q,
        "grid_connection_years",
        ALL,
        GRID_YEARS,
        "years",
        "A",
        "assumed: 'multiple years' in the one study that covers Spain, read as two",
    )
    add(
        q,
        "grid_proposal_days",
        ALL,
        IN["grid_proposal_days"],
        "days",
        "V",
        "the distributor's deadline to answer, by law",
    )
    add(
        q,
        "places_lost_all_placed_pct",
        ALL,
        100 * float(works["max_places_lost_share_all_placed"].max()),
        "% of a depot's places",
        "D",
        "the most a depot can lose with every bus still placed",
    )

    # ---- the running-cost saving at other energy prices
    q = "prices"
    el = got[("energy_meur_year", "all electric")]
    gas = got[("energy_meur_year", NOW)]
    maint = got[("maintenance_saving_meur_year", "all electric")]
    add(
        q,
        "electricity_breakeven_pct",
        ALL,
        100 * (gas / el - 1),
        "% rise",
        "P",
        "the rise in the electricity price at which energy stops being cheaper",
    )
    add(
        q,
        "electricity_breakeven_eur_mwh",
        ALL,
        got[("electricity_eur_mwh", ALL)] * gas / el,
        "EUR per MWh",
        "P",
    )
    add(
        q,
        "electricity_all_saving_gone_pct",
        ALL,
        100 * (gas + maint) / el - 100,
        "% rise",
        "P",
        "the rise at which the whole running-cost saving is gone",
    )
    for change in (-20, 20):
        add(
            q,
            f"saving_meur_year_electricity_{change:+d}pct",
            "all electric",
            gas - el * (1 + change / 100) + maint,
            "M EUR a year",
            "P",
        )
        add(
            q,
            f"saving_meur_year_gas_{change:+d}pct",
            "all electric",
            gas * (1 + change / 100) - el + maint,
            "M EUR a year",
            "P",
        )
    return pd.DataFrame(rows)


RATES = (
    0.02,
    DISCOUNT_RATE,
    0.06,
)  # assumption: the rate used, and one lower and one higher


def fuller_case(table):
    """Decision D-066: the CO2 ledger from gas not burnt to the net figure, the value of cleaner air,
    and one discounted cost per path."""
    got = {(r.item, r.path): float(r.value) for r in table.itertuples()}
    rows = []

    def add(question, item, path, value, unit, tag, note=""):
        rows.append(
            {
                "question": question,
                "item": item,
                "path": path,
                "value": float(value),
                "unit": unit,
                "tag": tag,
                "note": note,
            }
        )

    e_mwh = IN["electricity_eur_kwh"] * 1000
    cng_kg = IN["cng_eur_kg"]
    m_cng, m_bev = IN["maintenance_cng_eur_km"], IN["maintenance_bev_eur_km"]
    capex_year = {
        S0: {
            int(r.year): float(r.capex_meur)
            for r in file4[file4["scenario"] == 0].itertuples()
        },
        S1: {
            int(r.year): float(r.capex_meur)
            for r in file4[file4["scenario"] == 1].itertuples()
        },
        P32: {int(r.year): float(r.capex_meur) for r in path32.itertuples()},
    }
    electric_added = {
        P32: {int(r.year): float(r.ze_added) for r in path32.itertuples()}
    }
    for name, s in ((S0, 0), (S1, 1)):
        left = file4[file4["scenario"] == s].set_index("year")["n_cng"].astype(float)
        electric_added[name] = {
            y: left[y - 1] - left[y] if y - 1 in left.index else 0.0 for y in YEARS
        }

    for name, years in TABLES.items():
        capex = float(SUMMARY[name].capex_meur)
        reported = float(SUMMARY[name].co2_avoided_t) / 1000

        # ---- the CO2 ledger: gas not burnt, the electricity used instead, the gas chain, the batteries
        q = "net co2"
        gas = sum(BASE["cng_t"] - years.loc[y, "cng_t"] for y in YEARS) * CNG_FACTOR
        power = sum(
            (years.loc[y, "electricity_mwh"] - BASE["electricity_mwh"]) * ELEC_FACTOR
            for y in YEARS
        )
        if name != P32 and abs((gas - power) / 1000 - reported) > 0.01 * reported:
            raise SystemExit(
                f"{name}: gas not burnt less electricity is {(gas - power) / 1000:.1f} kt, "
                f"the reported figure is {reported:.1f} kt"
            )
        add(
            q,
            "gas_not_burnt_kt",
            name,
            gas / 1000,
            "kt CO2 2026-2035",
            "D",
            "tailpipe of the gas no longer burnt",
        )
        add(
            q,
            "electricity_used_kt",
            name,
            power / 1000,
            "kt CO2 2026-2035",
            "D",
            "making the extra electricity, at today's grid factor",
        )
        add(
            q,
            "electricity_pct_of_gas",
            name,
            100 * power / gas,
            "% of the gas not burnt",
            "D",
        )
        add(q, "reported_avoided_kt", name, reported, "kt CO2 2026-2035", "D")
        low = got[("avoided_with_both_low_kt", name)]
        high = got[("avoided_with_both_high_kt", name)]
        net_low, net_high = min(low, high), max(low, high)
        add(
            q,
            "net_avoided_low_kt",
            name,
            net_low,
            "kt CO2e 2026-2035",
            "P",
            "reported, plus the gas chain, less making the batteries (high estimate)",
        )
        add(
            q,
            "net_avoided_high_kt",
            name,
            net_high,
            "kt CO2e 2026-2035",
            "P",
            "the same with the low estimate for the batteries",
        )
        add(
            q,
            "net_gain_low_pct",
            name,
            100 * (net_low / reported - 1),
            "% more than reported",
            "P",
        )
        add(
            q,
            "net_gain_high_pct",
            name,
            100 * (net_high / reported - 1),
            "% more than reported",
            "P",
        )
        add(
            q,
            "eur_per_t_reported",
            name,
            1000 * capex / reported,
            "EUR per t CO2",
            "D",
            "capex over the reported figure",
        )
        add(
            q,
            "eur_per_t_net_high",
            name,
            1000 * capex / net_low,
            "EUR per t CO2e",
            "P",
            "capex over the lower net figure",
        )
        add(
            q,
            "eur_per_t_net_low",
            name,
            1000 * capex / net_high,
            "EUR per t CO2e",
            "P",
            "capex over the higher net figure",
        )

        # ---- cleaner air, valued with the published damage cost of each pollutant
        q = "air value"
        nox, pm = got[("nox_avoided_t", name)], got[("pm_avoided_t", name)]
        value = {}
        for end in ("low", "high"):
            value[end] = (
                nox * IN[f"damage_nox_{end}_eur_kg"]
                + pm * IN[f"damage_pm_{end}_eur_kg"]
            ) / 1000
            add(
                q,
                f"air_value_{end}_meur",
                name,
                value[end],
                "M EUR 2026-2035",
                "P",
                "NOx and particles no longer emitted, times the damage cost per kg",
            )
            add(
                q,
                f"air_value_{end}_pct_of_capex",
                name,
                100 * value[end] / capex,
                "% of capex",
                "P",
            )
        add(
            q,
            "eur_per_t_net_less_air_low",
            name,
            1000 * (capex - value["high"]) / net_high,
            "EUR per t CO2e",
            "P",
            "the lowest case: higher net figure, higher air value",
        )
        add(
            q,
            "eur_per_t_net_less_air_high",
            name,
            1000 * (capex - value["low"]) / net_low,
            "EUR per t CO2e",
            "P",
            "the highest case: lower net figure, lower air value",
        )

        # ---- one cost per path: capex, energy and upkeep of 2026-2035, each year brought back to 2025
        q = "lifetime cost"
        running = {}
        for y in YEARS:
            r = years.loc[y]
            running[y] = (
                r["electricity_mwh"] * e_mwh
                + r["cng_t"] * 1000 * cng_kg
                + (r["km_total"] - r["km_ze"]) * m_cng
                + r["km_ze"] * m_bev
            ) / 1e6
        add(
            q,
            "cost_decade_meur",
            name,
            capex + sum(running.values()),
            "M EUR 2026-2035",
            "P",
            "capex, energy and upkeep, not discounted",
        )
        for rate in RATES:
            worth = sum(
                (capex_year[name][y] + running[y]) / (1 + rate) ** (y - BASE_YEAR)
                for y in YEARS
            )
            add(
                q,
                f"cost_discounted_{round(100 * rate)}pct_meur",
                name,
                worth,
                "M EUR, value in 2025",
                "A",
                "capex, energy and upkeep of each year discounted to 2025",
            )
        # the first replacement battery of each new electric bus falls due when its warranty ends
        wait = int(IN["battery_warranty_years"])
        packs = sum(
            n
            * got[("pack_eur", ALL)]
            / 1e6
            / (1 + DISCOUNT_RATE) ** (y + wait - BASE_YEAR)
            for y, n in electric_added[name].items()
        )
        add(
            q,
            "packs_discounted_meur",
            name,
            packs,
            "M EUR, value in 2025",
            "A",
            "one new battery per new electric bus when its warranty ends, all after 2035",
        )
    for rate in RATES:
        key = f"cost_discounted_{round(100 * rate)}pct_meur"
        worth = {r["path"]: r["value"] for r in rows if r["item"] == key}
        for name in (P32, S1):
            add(
                "lifetime cost",
                f"cost_above_s0_{round(100 * rate)}pct_meur",
                name,
                worth[name] - worth[S0],
                "M EUR, value in 2025",
                "A",
                "this path less S0, same years and rate",
            )
    for rate in RATES:
        add(
            "lifetime cost",
            f"rate_{round(100 * rate)}_pct",
            ALL,
            100 * rate,
            "% a year",
            "A",
        )
        key = f"cost_discounted_{round(100 * rate)}pct_meur"
        worth = [r["value"] for r in rows if r["item"] == key]
        add(
            "lifetime cost",
            f"cost_spread_{round(100 * rate)}pct_pct",
            ALL,
            100 * (max(worth) / min(worth) - 1),
            "% between the cheapest and the dearest path",
            "A",
        )
    for end in ("low", "high"):
        add(
            "air value",
            f"damage_nox_{end}_eur_kg",
            ALL,
            IN[f"damage_nox_{end}_eur_kg"],
            "EUR per kg NOx",
            TAG[f"damage_nox_{end}_eur_kg"],
        )
        add(
            "air value",
            f"damage_pm_{end}_eur_kg",
            ALL,
            IN[f"damage_pm_{end}_eur_kg"],
            "EUR per kg particles",
            TAG[f"damage_pm_{end}_eur_kg"],
        )
    return pd.DataFrame(rows)


def main():
    table = answers()
    table = pd.concat([table, edge_cases(table)], ignore_index=True)
    table = pd.concat([table, fuller_case(table)], ignore_index=True)
    doubles = table[table.duplicated(["item", "path"], keep=False)]
    if len(doubles):
        raise SystemExit(
            f"an answer is there twice: {doubles[['item', 'path']].values.tolist()}"
        )
    write_table(table, OUT, index=False)
    print(f"saved {OUT.name} ({len(table)} rows)")


if __name__ == "__main__":
    main()
