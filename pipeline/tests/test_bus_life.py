"""Tests of the bus life in the roadmap notebook NB2b (task T-020).

The bus life used to be typed in as 15 years (assumption AS-119, which failed its test). It is now
derived from the CNG buses that left EMT's vehicle register. These tests recompute that value from
the saved raw copy of the register itself, at full precision and without the notebook's code, and
compare it with what the notebook saved. They do not use the evidence table of leaving ages for
the value, because that table is rounded to 0.1 year and the exact median age (about 12.5 years)
lies too close to a half year for a rounded figure to settle it. They also read the saved tables
for the two cost checks and the value of gas buses retired early.
"""

from __future__ import annotations

import csv
import json
import math
import re
import statistics
from datetime import datetime
from pathlib import Path

import pandas as pd

from pipeline.settings import load_settings

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "pipeline" / "analysis" / "notebooks" / "NB2b_roadmap.ipynb"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"
FILES = ROOT / "pipeline" / "analysis" / "files"
REGISTER = (
    ROOT
    / "pipeline"
    / "evidence"
    / "data_raw"
    / load_settings()["RAW_FILES"]["fleet"][0]
)
LEAVING_AGES = (
    ROOT / "pipeline" / "evidence" / "tables" / "fleet_cng_retirement_age.csv"
)
ASSUMPTIONS = ROOT / "pipeline" / "register" / "assumptions" / "nb2-roadmap.csv"
CHOSEN_ORDER = "depot"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
STILL_IN_FLEET = "9999"
FIRST_LEAVING_YEAR = 2022
ROUNDING_OF_EVIDENCE_TABLE = 0.05


def table(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        lines = [
            line for line in handle if line.strip()
        ]  # the register copy starts with an empty line
        return list(csv.DictReader(lines))


def fuel_as_the_evidence_table_counts_it() -> dict[str, str]:
    """The fuel of each bus as the evidence script of the leaving-age table sets it (its last record by start date)."""
    rows = pd.DataFrame(table(REGISTER)).apply(lambda col: col.str.strip())
    rows["ini"] = pd.to_datetime(rows.dateIni, errors="coerce")
    return rows.sort_values("ini").groupby("vehicleId").fuelType.last().to_dict()


def cng_buses_that_left(two_fuel: str = "evidence") -> list[dict[str, float]]:
    """One entry per CNG bus that left the register from 2022 on: exact age, leaving year, years in fleet.

    A few buses list both GN and EL on their latest start date. two_fuel says how they are counted:
    "evidence" as the evidence table counts them, "cng" all as CNG, "not_cng" none as CNG.
    """
    first: dict[str, datetime] = {}
    last_start: dict[str, datetime] = {}
    fuel: dict[str, set[str]] = {}
    end: dict[str, datetime] = {}
    still_in: set[str] = set()
    for row in table(REGISTER):
        bus = (row["vehicleId"] or "").strip()
        start_text, end_text = (
            (row["dateIni"] or "").strip(),
            (row["dateEnd"] or "").strip(),
        )
        if not bus or not start_text:
            continue
        start = datetime.strptime(start_text, DATE_FORMAT)
        if bus not in first or start < first[bus]:
            first[bus] = start
        if bus not in last_start or start > last_start[bus]:
            last_start[bus] = start
            fuel[bus] = set()
        if start == last_start[bus]:
            fuel[bus].add(row["fuelType"].strip())
        if not end_text:
            continue
        if end_text.startswith(STILL_IN_FLEET):
            still_in.add(bus)
            continue
        stop = datetime.strptime(end_text, DATE_FORMAT)
        if bus not in end or stop > end[bus]:
            end[bus] = stop
    evidence_fuel = (
        fuel_as_the_evidence_table_counts_it() if two_fuel == "evidence" else {}
    )
    buses = []
    for bus, stop in end.items():
        if two_fuel == "evidence":
            is_cng = evidence_fuel[bus] == "GN"
        elif two_fuel == "cng":
            is_cng = "GN" in fuel[bus]
        else:
            is_cng = fuel[bus] == {"GN"}
        if bus in still_in or not is_cng or stop.year < FIRST_LEAVING_YEAR:
            continue
        buses.append(
            {
                "age": (stop - first[bus]).days / 365.25,
                "year_out": stop.year,
                "years_in_fleet": stop.year - first[bus].year,
            }
        )
    return buses


def half_gone(years: list[int]) -> int:
    """The lowest whole number of years by which at least half of the buses had left."""
    ordered = sorted(years)
    return int(ordered[math.ceil(len(ordered) / 2) - 1])


def life_from_register(two_fuel: str = "evidence") -> tuple[int, int, int]:
    """The bus life, and the lowest and highest life the register supports, recomputed here."""
    buses = cng_buses_that_left(two_fuel)
    by_year: dict[int, list[int]] = {}
    for bus in buses:
        by_year.setdefault(int(bus["year_out"]), []).append(int(bus["years_in_fleet"]))
    yearly = [half_gone(v) for v in by_year.values()]
    return (
        half_gone([int(b["years_in_fleet"]) for b in buses]),
        min(yearly),
        max(yearly),
    )


def exact_ages() -> dict[str, float]:
    """The exact leaving age of the same buses, three ways, at full precision."""
    buses = cng_buses_that_left()
    by_year: dict[int, list[float]] = {}
    for bus in buses:
        by_year.setdefault(int(bus["year_out"]), []).append(bus["age"])
    weighted = sum(len(v) * statistics.median(v) for v in by_year.values()) / len(buses)
    return {
        "median": statistics.median(b["age"] for b in buses),
        "mean": statistics.fmean(b["age"] for b in buses),
        "yearly_weighted": weighted,
    }


def lives_next_to_the_exact_median() -> set[int]:
    median = exact_ages()["median"]
    return {math.floor(median), math.ceil(median)}


def code_cells() -> list[str]:
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    return ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]


def retest() -> list[dict[str, str]]:
    return table(HANDOFF / "roadmap_bus_life_retest.csv")


def assumption_row() -> dict[str, str]:
    rows = {r["variable"]: r for r in table(ASSUMPTIONS)}
    return rows["service life of CNG and BEV buses"]


def test_the_bus_life_is_not_typed_as_a_number():
    source = "\n".join(code_cells())
    assert re.search(r"^SERVICE_LIFE\s*=", source, re.M), (
        "NB2b no longer sets SERVICE_LIFE"
    )
    assert not re.search(r"^SERVICE_LIFE\s*=\s*\d", source, re.M)
    assert 'SETTINGS["RAW_FILES"]["fleet"]' in source


def test_the_bus_life_is_not_taken_from_the_rounded_evidence_table():
    source = "\n".join(code_cells())
    setting = re.search(r"^SERVICE_LIFE\s*=.*$", source, re.M).group(0)
    assert "ret_age" not in setting
    for line in source.splitlines():
        if re.match(r"\s*(LIFE_LOW|LIFE_PAIR|AGE_MEDIAN|AGE_YEARLY)\b.*=", line):
            assert "ret_age" not in line, line


def test_the_evidence_table_holds_the_same_buses_as_the_register():
    buses = cng_buses_that_left()
    for row in table(LEAVING_AGES):
        ages = [b["age"] for b in buses if b["year_out"] == int(row["year_out"])]
        assert len(ages) == int(row["count"]), row["year_out"]
        assert (
            abs(statistics.median(ages) - float(row["median"]))
            <= ROUNDING_OF_EVIDENCE_TABLE + 1e-9
        )
    assert len(buses) == sum(int(r["count"]) for r in table(LEAVING_AGES))


def test_the_life_used_is_the_one_the_register_gives():
    life, low, high = life_from_register()
    used = [r for r in retest() if r["used"] == "True"]
    assert len(used) == 1
    assert int(used[0]["life_years"]) == life
    assert low <= life <= high
    assert life in lives_next_to_the_exact_median()


def test_the_exact_ages_quoted_in_the_assumptions_file_reproduce_at_full_precision():
    text = assumption_row()["value_or_range"]
    for name, value in exact_ages().items():
        assert f"{value:.3f}" in text, (name, value)


def test_both_lives_next_to_the_exact_median_are_tested_and_marked():
    pair = lives_next_to_the_exact_median()
    rows = {int(r["life_years"]): r for r in retest()}
    assert pair <= set(rows)
    for life, row in rows.items():
        assert (row["next_to_exact_median"] == "True") == (life in pair)


def test_the_retest_covers_every_life_the_register_supports_and_the_earlier_points():
    _, low, high = life_from_register()
    rows = {int(r["life_years"]): r for r in retest()}
    assert set(range(low, high + 1)) <= set(rows)
    assert {12, 15, 18} <= set(rows)
    for life, row in rows.items():
        assert (row["in_register_range"] == "True") == (low <= life <= high)


def test_the_two_cost_checks_hold_at_every_life_the_register_supports():
    inside = [r for r in retest() if r["in_register_range"] == "True"]
    assert inside
    for row in inside:
        assert int(row["orders_cheaper"]) == 0, row["life_years"]
        assert float(row["s1_capex_meur"]) <= float(
            row["lowest_other_order_capex_meur"]
        )
        assert float(row["s1_eur_per_t"]) < float(row["s0_eur_per_t"]), row[
            "life_years"
        ]


def test_no_tested_order_reaches_100_percent_by_2030_at_a_lower_cost():
    rows = table(HANDOFF / "ranking_comparison.csv")
    chosen = [r for r in rows if r["ranking"] == CHOSEN_ORDER]
    assert len(chosen) == 1
    others = [
        r
        for r in rows
        if r["ranking"] != CHOSEN_ORDER and float(r["ze_share_2030_pct"]) >= 100
    ]
    assert others, (
        "no other tested order reaches 100 % by 2030, so nothing was compared"
    )
    cheaper = [
        r
        for r in others
        if float(r["s1_capex_meur"]) < float(chosen[0]["s1_capex_meur"])
    ]
    assert cheaper == []


def test_s1_costs_less_per_tonne_than_s0_in_file_4():
    capex, avoided = {"0": 0.0, "1": 0.0}, {"0": 0.0, "1": 0.0}
    for row in table(FILES / "File_4.csv"):
        capex[row["scenario"]] += float(row["capex_meur"])
        avoided[row["scenario"]] += float(row["co2_avoided_t"])
    assert capex["1"] / avoided["1"] < capex["0"] / avoided["0"]


def test_file_4_is_the_retest_row_of_the_life_used():
    used = [r for r in retest() if r["used"] == "True"][0]
    capex = {"0": 0.0, "1": 0.0}
    for row in table(FILES / "File_4.csv"):
        capex[row["scenario"]] += float(row["capex_meur"])
    assert abs(capex["0"] - float(used["s0_capex_meur"])) < 0.01
    assert abs(capex["1"] - float(used["s1_capex_meur"])) < 0.01


def test_the_value_of_gas_buses_retired_early_is_there_for_both_scenarios():
    life, _, _ = life_from_register()
    rows = table(HANDOFF / "fleet_ledger_capex.csv")
    used = [r for r in retest() if r["used"] == "True"][0]
    for scenario in ("0", "1"):
        mine = [r for r in rows if r["scenario"] == scenario]
        assert len(mine) == 10
        assert all(r["early_value_eur"] != "" for r in mine)
        value = sum(float(r["early_value_eur"]) for r in mine)
        buses = sum(int(r["cng_retired_early"]) for r in mine)
        assert value > 0 and buses > 0
        assert abs(value / 1e6 - float(used[f"early_value_s{scenario}_meur"])) < 1e-6
        assert buses == int(used[f"early_cng_s{scenario}"])
        # no bus is counted as early at or after the bus life
        assert all(
            float(r["mean_age_retired"]) < life
            for r in mine
            if int(r["cng_retired"])
            and int(r["cng_retired"]) == int(r["cng_retired_early"])
        )


def test_the_assumptions_file_carries_the_new_value_and_the_retest():
    life, low, high = life_from_register()
    other = (lives_next_to_the_exact_median() - {life}).pop()
    row = assumption_row()
    assert row["class"] == "D"
    assert row["value_or_range"].startswith(f"{life} years")
    assert f"{low} to {high}" in row["value_or_range"]
    assert f"{other} years" in row["value_or_range"]
    assert row["evidence_url"].startswith("https://")
    assert "roadmap_bus_life_retest.csv" in row["status"]


def test_the_life_does_not_depend_on_how_the_two_fuel_buses_are_counted():
    """The life is a whole-year count, so the few buses listed under two fuels must not move it."""
    assert (
        life_from_register("cng")
        == life_from_register("evidence")
        == life_from_register("not_cng")
    )
