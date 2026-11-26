"""The cost of the recommended 2032 path, with the ledger rule and unit costs of NB2b (decision D-057).

    python pipeline/analysis/plan/path_2032.py

The path (NB2b section 15): EMT's orders for the first two years, then its best delivery year
every year, until no CNG bus is left.

Proof first: the same ledger run on today's pace must give S0 of fleet_ledger_capex.csv year by
year (buses bought, CNG buses retired early and their value). If it does not, nothing is saved.

Read: fleet_ledger_capex.csv, File_4.csv, fleet_history.csv, roadmap_bus_life_retest.csv,
roadmap_assumption_tests.csv (handoff and files), fleet_age_profile_2025.csv and unit_costs.csv
(evidence).
Saved in pipeline/analysis/handoff/ :
    path_2032_by_year.csv   the path, one row per year
    path_2032_summary.csv   S0, the 2032 path and S1 side by side

Two limits, to state wherever these values are shown:
    the path's CO2 is interpolated on the zero-emission fleet along S0's line order;
    its depot works, grid reinforcement and committed works are timed as in S1;
    its chargers cost S1's charger total per bus added, spread evenly over the buses (D-072).
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from pipeline.common import read_table, write_table

HAND = ROOT / "pipeline" / "analysis" / "handoff"
FILES = ROOT / "pipeline" / "analysis" / "files"
EVIDENCE = ROOT / "pipeline" / "evidence" / "tables"

ledger_table = read_table(HAND / "fleet_ledger_capex.csv")
file4 = read_table(FILES / "File_4.csv")
cohorts = read_table(EVIDENCE / "fleet_age_profile_2025.csv")
history = read_table(HAND / "fleet_history.csv").sort_values("year")
life_table = read_table(HAND / "roadmap_bus_life_retest.csv")
tests = read_table(HAND / "roadmap_assumption_tests.csv")
unit_costs = read_table(EVIDENCE / "unit_costs.csv")

LEDGER = {(int(r.scenario), int(r.year)): r for r in ledger_table.itertuples()}
F4 = {(int(r.scenario), int(r.year)): r for r in file4.itertuples()}
YEARS = sorted({year for _, year in LEDGER})
ORDER_YEARS = YEARS[:2]  # the years whose deliveries are already ordered
LIFE = int(life_table.loc[life_table["used"], "life_years"].iloc[0])
HYDROGEN = int(cohorts["hydrogen"].sum())
FLEET = int(cohorts[["cng", "electric", "hydrogen"]].to_numpy().sum())
ZE_START = int(cohorts["electric"].sum()) + HYDROGEN
CO2_START = float(
    F4[0, YEARS[0]].co2_t + F4[0, YEARS[0]].co2_avoided_t
)  # the 2025 fleet, frozen
delivery = tests.loc[
    tests["variable"] == "delivery capacity for the earliest credible year"
].iloc[0]
BEST_RATE = max(ast.literal_eval(delivery["value_tested"]))  # EMT's best delivery year

# unit costs, read back from the ledger itself
CHARGER_EUR = (
    sum(LEDGER[1, y].charger_eur for y in YEARS)
    / sum(LEDGER[1, y].chargers - LEDGER[1, y].positions_covered for y in YEARS)
)  # per charger position paid for (D-072: positions the committed works pay for are not charged again)
CHARGER_PER_ADDED = (
    sum(LEDGER[1, y].charger_eur for y in YEARS)
    / sum(LEDGER[1, y].ze_added for y in YEARS)
)  # charger cost per zero-emission bus added, as in S1 (one position per active bus, D-072)
aged = LEDGER[
    0, YEARS[1]
]  # the gas buses S0 retires early here are one year short of their life
CNG_BUS_EUR = aged.early_value_eur * LIFE / aged.cng_retired_early
WORKS_EUR = float(
    unit_costs.loc[
        unit_costs["item"].str.startswith("Depot civil works per charging position"),
        "value_eur",
    ].iloc[0]
)  # per charging position, the evidence value the ledger uses
GRID_EUR_PER_MW = sum(LEDGER[1, y].grid_eur for y in YEARS) / sum(
    LEDGER[1, y].grid_mw for y in YEARS
)
BUS_AVG_EUR = sum(LEDGER[0, y].bus_eur for y in YEARS) / sum(
    LEDGER[0, y].bev_bought for y in YEARS
)


def ledger(pace):
    """The fleet year by year at `pace` zero-emission buses added a year: oldest CNG buses leave first."""
    cng = dict(zip(cohorts["entry_year"].astype(int), cohorts["cng"].astype(int)))
    bev = dict(zip(cohorts["entry_year"].astype(int), cohorts["electric"].astype(int)))
    rows = []
    for year in YEARS:
        due = sum(n for entry, n in cng.items() if entry <= year - LIFE)
        wanted = (
            pace[year] if year in ORDER_YEARS else max(pace[year], due)
        )  # renewal floor after the orders
        added = min(sum(cng.values()), wanted)
        left, early, early_value = added, 0, 0.0
        for entry in sorted(cng):
            taken = min(cng[entry], left)
            if taken:
                age = year - entry
                if age < LIFE:
                    early += taken
                    early_value += taken * CNG_BUS_EUR * (LIFE - age) / LIFE
                cng[entry] -= taken
                left -= taken
        renewed = sum(n for entry, n in bev.items() if entry <= year - LIFE)
        for entry in [e for e in bev if e <= year - LIFE]:
            bev[entry] = 0
        bev[year] = bev.get(year, 0) + added + renewed
        rows.append(
            {
                "year": year,
                "ze_added": added,
                "bought": added + renewed,
                "early": early,
                "early_value": early_value,
                "n_ze": sum(bev.values()) + HYDROGEN,
                "n_cng": sum(cng.values()),
            }
        )
    return rows


def todays_pace():
    """S0: the orders, then the mean yearly gain of the last five years, rounded cumulatively."""
    span = history.iloc[-1]["year"] - history.iloc[0]["year"]
    rate = (history.iloc[-1]["ze_total"] - history.iloc[0]["ze_total"]) / span
    pace = {year: int(LEDGER[0, year].ze_added) for year in ORDER_YEARS}
    for k, year in enumerate(YEARS):
        if year not in ORDER_YEARS:
            pace[year] = round(rate * (k + 1)) - round(rate * k)
    return pace


def prove():
    for row in ledger(todays_pace()):
        ref = LEDGER[0, row["year"]]
        same = (
            row["bought"] == ref.bev_bought
            and row["early"] == ref.cng_retired_early
            and abs(row["early_value"] - ref.early_value_eur) < 1
        )
        if not same:
            sys.exit(
                f"the ledger does not reproduce S0 in {row['year']}: nothing is saved"
            )
    for part in ("charger_eur", "works_eur", "grid_eur", "committed_eur"):
        totals = [sum(getattr(LEDGER[s, y], part) for y in YEARS) for s in (0, 1)]
        if abs(totals[0] - totals[1]) >= 1:
            sys.exit(f"{part} differs between S0 and S1: nothing is saved")
    print(
        "proof: the ledger gives S0 of fleet_ledger_capex.csv in every year; depot costs total the same in S0 and S1"
    )


def co2_at(n_ze):
    """Fleet CO2 at `n_ze` zero-emission buses, on the line through S0's years."""
    points = sorted(
        [(ZE_START, CO2_START)]
        + [(F4[0, y].n_bev + HYDROGEN, F4[0, y].co2_t) for y in YEARS]
    )
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= n_ze <= x1:
            return y0 + (y1 - y0) * (n_ze - x0) / (x1 - x0)
    return points[-1][1]


def path_by_year():
    pace = {
        year: int(LEDGER[0, year].ze_added) if year in ORDER_YEARS else BEST_RATE
        for year in YEARS
    }
    rows = []
    for row in ledger(pace):
        year = row["year"]
        buses = row["bought"] * BUS_AVG_EUR
        chargers = row["ze_added"] * CHARGER_PER_ADDED
        works, grid, committed = (
            LEDGER[1, year].works_eur,
            LEDGER[1, year].grid_eur,
            LEDGER[1, year].committed_eur,
        )  # timed as in S1
        co2 = co2_at(row["n_ze"])
        rows.append(
            {
                "year": year,
                "buses_bought": row["bought"],
                "ze_added": row["ze_added"],
                "n_cng": row["n_cng"],
                "ze_share_pct": 100 * row["n_ze"] / FLEET,
                "bus_meur": buses / 1e6,
                "charger_meur": chargers / 1e6,
                "works_meur": works / 1e6,
                "grid_meur": grid / 1e6,
                "committed_meur": committed / 1e6,
                "capex_meur": (buses + chargers + works + grid + committed) / 1e6,
                "co2_t": co2,
                "co2_avoided_t": CO2_START - co2,
                "cng_retired_early": row["early"],
                "early_value_meur": row["early_value"] / 1e6,
            }
        )
    return pd.DataFrame(rows)


def summary(path):
    def scenario(s, name):
        rows = [LEDGER[s, y] for y in YEARS]
        capex = [r.capex_meur for r in rows]
        avoided = sum(F4[s, y].co2_avoided_t for y in YEARS)
        return {
            "path": name,
            "first_year_100_pct": next(
                y for y in YEARS if F4[s, y].ze_share_pct >= 100
            ),
            "buses_a_year_at_most": max(int(r.ze_added) for r in rows),
            "capex_meur": sum(capex),
            "bus_meur": sum(r.bus_eur for r in rows) / 1e6,
            "charger_meur": sum(r.charger_eur for r in rows) / 1e6,
            "works_meur": sum(r.works_eur for r in rows) / 1e6,
            "grid_meur": sum(r.grid_eur for r in rows) / 1e6,
            "committed_meur": sum(r.committed_eur for r in rows) / 1e6,
            "highest_year_meur": max(capex),
            "highest_year": YEARS[capex.index(max(capex))],
            "co2_avoided_t": avoided,
            "eur_per_t": sum(capex) * 1e6 / avoided,
            "cng_retired_early": sum(int(r.cng_retired_early) for r in rows),
            "early_value_meur": sum(r.early_value_eur for r in rows) / 1e6,
        }

    top = path.loc[path["capex_meur"].idxmax()]
    ours = {
        "path": f"2032 path ({BEST_RATE} a year)",
        "first_year_100_pct": int(path.loc[path["n_cng"] == 0, "year"].iloc[0]),
        "buses_a_year_at_most": int(path["ze_added"].max()),
        "capex_meur": path["capex_meur"].sum(),
        "bus_meur": path["bus_meur"].sum(),
        "charger_meur": path["charger_meur"].sum(),
        "works_meur": path["works_meur"].sum(),
        "grid_meur": path["grid_meur"].sum(),
        "committed_meur": path["committed_meur"].sum(),
        "highest_year_meur": top["capex_meur"],
        "highest_year": int(top["year"]),
        "co2_avoided_t": path["co2_avoided_t"].sum(),
        "eur_per_t": path["capex_meur"].sum() * 1e6 / path["co2_avoided_t"].sum(),
        "cng_retired_early": int(path["cng_retired_early"].sum()),
        "early_value_meur": path["early_value_meur"].sum(),
    }
    both = pd.DataFrame([scenario(0, "S0"), ours, scenario(1, "S1")])
    # the unit costs behind the parts, the same on every path
    both["bus_eur_average"] = BUS_AVG_EUR
    both["charger_eur_per_position"] = CHARGER_EUR
    both["works_eur_per_position"] = WORKS_EUR
    both["grid_eur_per_mw"] = GRID_EUR_PER_MW
    return both


def main():
    prove()
    path = path_by_year()
    both = summary(path)
    write_table(path, HAND / "path_2032_by_year.csv", index=False)
    write_table(both, HAND / "path_2032_summary.csv", index=False)
    print(
        f"saved path_2032_by_year.csv ({len(path)} rows) and path_2032_summary.csv ({len(both)} rows)"
    )
    print(both.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
