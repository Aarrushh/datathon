"""Proof V-10: for every year, at most 2 depots under works, at least 95 % of buses usable, 100 % of
displaced buses placed, 100 % of timetabled trips covered, and a euro cost for the extra empty km.

    python pipeline/checks/check_depot_works.py

Inputs:
    the saved EMT timetable feed (settings RAW_FILES["gtfs"]) on the reference date (GTFS_DATE)
    pipeline/analysis/files/File_3.csv   the depots
Table looked for in pipeline/analysis/handoff/ (name pattern):
    WORKS   depot_works_levels.csv   saved by NB2a (task T-017): the depot works test for every
            scenario, level of places lost and year. The plan is judged on the rows whose column
            is_plan is True (decision D-042: the main scenario at the plan level of phased works),
            one row per year 2026 to 2035, with the columns (NB2a's names)
            year, depots_under_works (the depot names, separated by ;, empty when none),
            buses_total, buses_usable, buses_displaced, buses_placed,
            trips_total, trips_covered, extra_empty_km_year, cost_per_empty_km_eur,
            extra_empty_km_cost_eur

What it checks, worked out here for every year:
    the depots under works are File_3 depots, and at most MAX_DEPOTS_UNDER_WORKS of them
    buses_usable / buses_total is at least MIN_USABLE_PCT %
    buses_placed equals buses_displaced (100 % placed)
    trips_total equals the trips the feed runs on the reference date, and trips_covered equals it
    extra_empty_km_cost_eur = extra_empty_km_year x cost_per_empty_km_eur (within EUR_ROUNDING), and is given

The script only reads.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need, need_match
from pipeline.checks.feeds import day_trips
from pipeline.settings import load_settings

SETTINGS = load_settings()
RAW = ROOT / "pipeline" / "evidence" / "data_raw"
FILE_3 = ROOT / "pipeline" / "analysis" / "files" / "File_3.csv"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"
WORKS = ("depot_works_levels.csv",)
PLAN_COLUMN = "is_plan"
YEARS = [str(y) for y in range(2026, 2036)]
MAX_DEPOTS_UNDER_WORKS = 2  # SC-17
MIN_USABLE_PCT = 95.0  # SC-15
EUR_ROUNDING = 1.0
COLUMNS = [
    "year",
    "depots_under_works",
    "buses_total",
    "buses_usable",
    "buses_displaced",
    "buses_placed",
    "trips_total",
    "trips_covered",
    "extra_empty_km_year",
    "cost_per_empty_km_eur",
    "extra_empty_km_cost_eur",
    PLAN_COLUMN,
]


def read_rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def num(text: str) -> float | None:
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def main() -> None:
    depots = {r["depot_name"] for r in read_rows(need(FILE_3, "File_3"))}
    feed = need(RAW / SETTINGS["RAW_FILES"]["gtfs"][0], "the saved EMT timetable feed")
    timetabled = len(day_trips(feed, SETTINGS["GTFS_DATE"]))
    table = read_rows(need_match(HANDOFF, WORKS, "the depot works table (task T-017)"))
    missing = [c for c in COLUMNS if table and c not in table[0]]
    if not check(
        "the depot works table has its columns",
        table and not missing,
        f"missing {missing}",
    ):
        finish()
    rows = [r for r in table if r[PLAN_COLUMN].strip() == "True"]
    by_year = {r["year"].strip(): r for r in rows}
    absent = [y for y in YEARS if y not in by_year]
    check(
        "one row for every year 2026 to 2035",
        not absent and len(rows) == len(YEARS),
        f"missing {absent}; {len(rows)} rows",
    )
    for year in YEARS:
        r = by_year.get(year)
        if r is None:
            continue
        names = [
            n.strip() for n in (r["depots_under_works"] or "").split(";") if n.strip()
        ]
        unknown = [n for n in names if n not in depots]
        check(
            f"{year}: at most {MAX_DEPOTS_UNDER_WORKS} depots under works, each a File_3 depot",
            len(names) <= MAX_DEPOTS_UNDER_WORKS and not unknown,
            f"{len(names)}: {', '.join(names) or 'none'}"
            + (f"; not in File_3: {unknown}" if unknown else ""),
        )
        total, usable = num(r["buses_total"]), num(r["buses_usable"])
        share = usable / total * 100 if total and usable is not None else None
        check(
            f"{year}: at least {MIN_USABLE_PCT:.0f} % of buses usable",
            share is not None and share >= MIN_USABLE_PCT,
            f"{r['buses_usable']} of {r['buses_total']}"
            + (f" = {share:.1f} %" if share is not None else ""),
        )
        moved, placed = num(r["buses_displaced"]), num(r["buses_placed"])
        check(
            f"{year}: 100 % of displaced buses placed",
            moved is not None and placed is not None and placed == moved,
            f"{r['buses_placed']} of {r['buses_displaced']}",
        )
        planned, covered = num(r["trips_total"]), num(r["trips_covered"])
        check(
            f"{year}: 100 % of timetabled trips covered",
            planned == timetabled and covered == timetabled,
            f"{r['trips_covered']} of {r['trips_total']} in the table; the feed runs {timetabled}",
        )
        km, rate, cost = (
            num(r["extra_empty_km_year"]),
            num(r["cost_per_empty_km_eur"]),
            num(r["extra_empty_km_cost_eur"]),
        )
        check(
            f"{year}: a euro cost for the extra empty km, = km x euro per km",
            None not in (km, rate, cost) and abs(km * rate - cost) <= EUR_ROUNDING,
            f"{r['extra_empty_km_year']} km x {r['cost_per_empty_km_eur']} = {r['extra_empty_km_cost_eur']} euro",
        )
    finish()


if __name__ == "__main__":
    main()
