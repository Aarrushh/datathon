"""Proof V-06: the two cost checks and the value of gas buses retired early.

    python pipeline/checks/check_cost.py

Tables looked for in pipeline/analysis/handoff/ (name patterns):
    ORDERS   ranking_comparison*.csv, *conversion_order*.csv   one row per tested conversion order,
             with s1_capex_meur (total 2026 to 2035 investment of S1 under that order) and
             conversion_year (the year each depot is converted)
    LEDGER   fleet_ledger*.csv   one row per year and scenario, with cng_retired_early,
             early_value_eur, n_bev, n_h2, n_cng and capex_meur

What it checks, each worked out here from File_4 and those tables:
    1. the plan is the tested order whose total equals the File_4 S1 investment (within
       TOTAL_TOLERANCE_MEUR); 0 tested orders that reach 100 % by 2030 cost less than the plan
    2. cost per tonne = total 2026 to 2035 investment / total 2026 to 2035 CO2 avoided, from File_4;
       the S1 value is below the S0 value
    3. the ledger gives a euro value of the gas buses retired early for every year of both
       scenarios, the value is above zero exactly in the years with an early retirement, and the
       ledger's fleet and investment are the File_4 ones

The script only reads.
"""

from __future__ import annotations

import ast
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need, need_match

FILE_4 = ROOT / "pipeline" / "analysis" / "files" / "File_4.csv"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"
ORDERS = ("ranking_comparison*.csv", "*conversion_order*.csv")
LEDGER = ("fleet_ledger*.csv",)
YEARS = [str(y) for y in range(2026, 2036)]
TARGET_YEAR = 2030
TOTAL_TOLERANCE_MEUR = 0.01
EUR_PER_MEUR = 1_000_000


def read_rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def number(text: str) -> float | None:
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def has_columns(name: str, rows: list[dict], columns: list[str]) -> bool:
    found = list(rows[0]) if rows else []
    missing = [c for c in columns if c not in found]
    return check(
        f"{name} has the columns {', '.join(columns)}",
        bool(rows) and not missing,
        f"missing {missing}; found {found}" if missing else f"{len(rows)} row(s)",
    )


def totals(f4: list[dict], scenario: str) -> tuple[float, float]:
    rows = [r for r in f4 if r["scenario"] == scenario]
    return (
        sum(float(r["capex_meur"]) for r in rows),
        sum(float(r["co2_avoided_t"]) for r in rows),
    )


def reaches_target(row: dict) -> bool | None:
    """True when every depot of the order is converted by the target year; None when unreadable."""
    try:
        years = ast.literal_eval(row["conversion_year"])
        return max(int(y) for y in years.values()) <= TARGET_YEAR
    except (ValueError, SyntaxError, AttributeError, TypeError):
        return None


def part_orders(f4: list[dict]) -> None:
    path = need_match(HANDOFF, ORDERS, "the table of tested conversion orders")
    orders = read_rows(path)
    if not has_columns(
        path.name, orders, ["order", "s1_capex_meur", "conversion_year"]
    ):
        return
    s1_total, _ = totals(f4, "1")
    cost = {i: number(r["s1_capex_meur"]) for i, r in enumerate(orders)}
    reach = {i: reaches_target(r) for i, r in enumerate(orders)}
    readable = all(c is not None for c in cost.values()) and all(
        r is not None for r in reach.values()
    )
    if not check(
        "every tested order has a total cost and the year each depot converts",
        readable,
        f"{len(orders)} order(s)",
    ):
        return
    check(
        "at least 2 conversion orders were tested",
        len(orders) >= 2,
        f"{len(orders)} order(s): "
        + "; ".join(
            f"{r.get('ranking', i)} = {cost[i]:,.3f} M EUR"
            for i, r in enumerate(orders)
        ),
    )
    plan = [i for i in cost if abs(cost[i] - s1_total) <= TOTAL_TOLERANCE_MEUR]
    if not check(
        "one tested order is the plan: its total is the File_4 S1 investment",
        len(plan) >= 1,
        f"File_4 S1 total {s1_total:,.3f} M EUR; orders {[round(c, 3) for c in cost.values()]}",
    ):
        return
    check(
        f"the plan reaches 100 % by {TARGET_YEAR}",
        reach[plan[0]] is True,
        orders[plan[0]]["conversion_year"],
    )
    cheaper = [
        f"{orders[i].get('ranking', i)} ({cost[i]:,.3f} M EUR)"
        for i in cost
        if i not in plan and reach[i] and cost[i] < s1_total - TOTAL_TOLERANCE_MEUR
    ]
    check(
        f"0 tested orders reach 100 % by {TARGET_YEAR} at a lower total cost",
        not cheaper,
        f"{len(cheaper)} cheaper order(s)"
        + (f": {', '.join(cheaper)}" if cheaper else "")
        + f"; plan {s1_total:,.3f} M EUR",
    )


def part_cost_per_tonne(f4: list[dict]) -> None:
    per_tonne = {}
    for scenario in ("0", "1"):
        capex, avoided = totals(f4, scenario)
        ok = check(
            f"S{scenario} has an investment and a CO2 avoided above zero",
            capex > 0 and avoided > 0,
            f"{capex:,.3f} M EUR, {avoided:,.0f} t",
        )
        per_tonne[scenario] = capex * EUR_PER_MEUR / avoided if ok else None
    if None in per_tonne.values():
        return
    check(
        "the S1 cost per tonne is below the S0 cost per tonne",
        per_tonne["1"] < per_tonne["0"],
        f"S1 {per_tonne['1']:,.0f} EUR per tonne, S0 {per_tonne['0']:,.0f} EUR per tonne",
    )


def part_early_retirement(f4: list[dict]) -> None:
    path = need_match(HANDOFF, LEDGER, "the fleet ledger")
    ledger = read_rows(path)
    columns = ["year", "scenario", "cng_retired_early", "early_value_eur"]
    if not has_columns(
        path.name, ledger, columns + ["n_bev", "n_h2", "n_cng", "capex_meur"]
    ):
        return
    in_file = {(r["year"], r["scenario"]): r for r in f4}
    for scenario in ("0", "1"):
        rows = {r["year"]: r for r in ledger if r["scenario"] == scenario}
        if not check(
            f"the ledger has every year 2026 to 2035 for S{scenario}",
            sorted(rows) == YEARS,
            f"{len(rows)} year(s)",
        ):
            continue
        value = {y: number(rows[y]["early_value_eur"]) for y in YEARS}
        early = {y: number(rows[y]["cng_retired_early"]) for y in YEARS}
        filled = all(v is not None and v >= 0 for v in value.values()) and all(
            e is not None and e >= 0 for e in early.values()
        )
        if not check(
            f"S{scenario}: the value of gas buses retired early is a number in every year",
            filled,
            f"{sum(v is not None for v in value.values())} of 10 years filled",
        ):
            continue
        mismatch = [y for y in YEARS if (early[y] > 0) != (value[y] > 0)]
        check(
            f"S{scenario}: the value is above zero exactly in the years with an early retirement",
            not mismatch,
            f"{sum(early.values()):,.0f} buses retired early, worth {sum(value.values()):,.0f} EUR"
            + (f"; years that disagree: {mismatch}" if mismatch else ""),
        )
        differ = [
            y
            for y in YEARS
            if (y, scenario) not in in_file
            or any(
                number(rows[y][c]) is None
                or abs(number(rows[y][c]) - float(in_file[(y, scenario)][c])) > 0.0005
                for c in ("n_bev", "n_h2", "n_cng", "capex_meur")
            )
        ]
        check(
            f"S{scenario}: the ledger's fleet and investment are the File_4 ones",
            not differ,
            "10 of 10 years" if not differ else f"years that differ: {differ}",
        )


def main() -> None:
    f4 = read_rows(need(FILE_4, "File_4.csv"))
    if not has_columns(
        "File_4.csv", f4, ["year", "scenario", "capex_meur", "co2_avoided_t"]
    ):
        finish()
    part_orders(f4)
    part_cost_per_tonne(f4)
    part_early_retirement(f4)
    finish()


if __name__ == "__main__":
    main()
