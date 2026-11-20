"""Tests of the plan assumption tests in NB2b (task T-021).

Every assumption of The plan that was open (10 under nb2-roadmap, 16 under research-fleet) must have
at least one test row in the table NB2b saves, and its status in the topic's assumptions file must
give the same verdict as the table. The 1,000 random draws must still be 1,000.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / "pipeline" / "analysis" / "handoff" / "roadmap_assumption_tests.csv"
ASSUMPTIONS = ROOT / "pipeline" / "register" / "assumptions"
NOTEBOOK = ROOT / "pipeline" / "analysis" / "notebooks" / "NB2b_roadmap.ipynb"

WAS_OPEN = {
    "nb2-roadmap": [
        "Critical depots reinforced and usable from",
        "year assignment",
        "hydrogen fleet",
        "S0 2026-2027 size split",
        "electric buses replaced at 15 years",
        "timing of works and grid capex",
        "cost basis",
        "terminal chargers for the six Opportunity lines",
        "MC distributions",
        "delivery capacity for the earliest credible year",
    ],
    "research-fleet": [
        "fleet_total_reconciliation",
        "accounts_fleet_definition",
        "ze_stock_2020-12-31",
        "articulated_lines",
        "fully_ze_lines_2025",
        "s0_deliveries_2026_2027",
        "s0_pace_2028_2035",
        "cng_retirement_age",
        "buses_per_charging_point",
        "hydrogen_upstream_emissions",
        "hydrogen_fleet_constant",
        "s0_no_cng_purchases",
        "depot_electrification_unit_cost",
        "grid_connection_cost_per_mw",
        "prices_not_deflated",
        "la_elipa_opening_year",
    ],
}


def read(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_every_open_assumption_has_a_test_row() -> None:
    rows = read(TESTS)
    tested = {(r["source_file"], r["variable"]) for r in rows}
    missing = [(s, v) for s, vs in WAS_OPEN.items() for v in vs if (s, v) not in tested]
    assert not missing, missing
    assert sum(len(v) for v in WAS_OPEN.values()) == 26


def test_status_matches_the_table() -> None:
    rows = read(TESTS)
    holds: dict[tuple[str, str], bool] = {}
    for r in rows:
        key = (r["source_file"], r["variable"])
        holds[key] = holds.get(key, True) and r["holds"] == "True"
    for src, variables in WAS_OPEN.items():
        status = {r["variable"]: r["status"] for r in read(ASSUMPTIONS / f"{src}.csv")}
        for v in variables:
            want = "tested-holds" if holds[(src, v)] else "tested-fails"
            assert status[v].startswith(want), (src, v, status[v][:60])


def test_draws_are_still_one_thousand() -> None:
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    src = "\n".join(
        "".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"
    )
    assert "N_DRAWS = 1000" in src
    out = "".join(
        "".join(o.get("text", ""))
        for c in nb["cells"]
        if c["cell_type"] == "code"
        for o in c.get("outputs", [])
    )
    assert "1000 draws in" in out
