"""Tests of the bus life in the roadmap notebook NB2b (task T-020).

The bus life used to be typed in as 15 years (assumption AS-119, which failed its test). It is now
derived from the leaving ages of CNG buses in EMT's vehicle register. These tests recompute that
value from the evidence table and compare it with what the notebook saved, and they read the saved
tables for the two cost checks and the value of gas buses retired early.
"""

from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "pipeline" / "analysis" / "notebooks" / "NB2b_roadmap.ipynb"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"
FILES = ROOT / "pipeline" / "analysis" / "files"
LEAVING_AGES = (
    ROOT / "pipeline" / "evidence" / "tables" / "fleet_cng_retirement_age.csv"
)
ASSUMPTIONS = ROOT / "pipeline" / "register" / "assumptions" / "nb2-roadmap.csv"
CHOSEN_ORDER = "depot"


def table(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def whole_years(value: float) -> int:
    return int(math.floor(value + 0.5))


def life_from_register() -> tuple[int, int, int]:
    """The bus life, and the lowest and highest life the register supports, recomputed here."""
    rows = table(LEAVING_AGES)
    buses = sum(int(r["count"]) for r in rows)
    mean = sum(int(r["count"]) * float(r["median"]) for r in rows) / buses
    medians = [float(r["median"]) for r in rows]
    return whole_years(mean), whole_years(min(medians)), whole_years(max(medians))


def code_cells() -> list[str]:
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    return ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]


def retest() -> list[dict[str, str]]:
    return table(HANDOFF / "roadmap_bus_life_retest.csv")


def test_the_bus_life_is_not_typed_as_a_number():
    source = "\n".join(code_cells())
    assert re.search(r"^SERVICE_LIFE\s*=", source, re.M), (
        "NB2b no longer sets SERVICE_LIFE"
    )
    assert not re.search(r"^SERVICE_LIFE\s*=\s*\d", source, re.M)
    assert "fleet_cng_retirement_age.csv" in source


def test_the_life_used_is_the_one_the_register_gives():
    life, low, high = life_from_register()
    used = [r for r in retest() if r["used"] == "True"]
    assert len(used) == 1
    assert int(used[0]["life_years"]) == life
    assert low <= life <= high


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
    rows = {r["variable"]: r for r in table(ASSUMPTIONS)}
    row = rows["service life of CNG and BEV buses"]
    assert row["class"] == "D"
    assert row["value_or_range"].startswith(f"{life} years")
    assert f"{low} to {high}" in row["value_or_range"]
    assert row["evidence_url"].startswith("https://")
    assert "roadmap_bus_life_retest.csv" in row["status"]
