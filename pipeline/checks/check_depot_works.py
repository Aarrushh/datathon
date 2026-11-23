"""Proof V-10: for every year, at most 2 depots under works, at least 95 % of buses usable, 100 % of
displaced buses placed, 100 % of timetabled trips covered, and a euro cost for the extra empty km.

    python pipeline/checks/check_depot_works.py

Inputs:
    the saved EMT timetable feed (settings RAW_FILES["gtfs"]) on the reference date (GTFS_DATE)
    pipeline/analysis/files/File_3.csv   the depots
Table looked for in pipeline/analysis/handoff/ (name pattern):
    WORKS   depot_works_levels.csv   saved by NB2a (task T-017): one row per scenario, places-lost
            level and year, with the columns
            scenario, places_lost_share (a share from 0 to 1), is_plan (True on the rows of the
            plan, decision D-042), year, depots_under_works (the depot names, separated by ;,
            empty when none), buses_total, buses_usable, buses_displaced, buses_placed,
            trips_total (the trips timetabled), trips_covered, extra_empty_km_year,
            cost_per_empty_km_eur (euro per empty km), extra_empty_km_cost_eur

Which rows are the plan:
    the rows whose is_plan is True. The label is set by the notebook being checked, so it is not
    trusted alone: every plan row must be at the places-lost level of decision D-042
    (PLAN_PLACES_LOST_SHARE, works phased so that a depot loses at most 15 % of its places at a
    time), and each scenario with plan rows must have exactly one plan row for every year 2026
    to 2035.

What it checks, worked out here for every plan row (every scenario and year):
    the depots under works are File_3 depots, and at most MAX_DEPOTS_UNDER_WORKS of them
    buses_usable / buses_total is at least MIN_USABLE_PCT %
    displaced_placed equals displaced_buses (100 % placed)
    trips_timetabled equals the trips the feed runs on the reference date, and trips_covered equals it
    extra_empty_km_cost_eur = extra_empty_km x eur_per_km (within EUR_ROUNDING), and is given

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
YEARS = [str(y) for y in range(2026, 2036)]
MAX_DEPOTS_UNDER_WORKS = 2  # SC-17
MIN_USABLE_PCT = 95.0  # SC-15
PLAN_PLACES_LOST_SHARE = (
    0.15  # D-042: works phased, a depot loses at most 15 % of its places
)
SHARE_ROUNDING = 1e-6
EUR_ROUNDING = 1.0
WORKS = ("depot_works_levels.csv",)
SCENARIO = "scenario"
LEVEL = "places_lost_share"
IS_PLAN = "is_plan"
DISPLACED = "buses_displaced"
PLACED = "buses_placed"
TIMETABLED = "trips_total"
EMPTY_KM = "extra_empty_km_year"
EUR_PER_KM = "cost_per_empty_km_eur"
COLUMNS = [
    SCENARIO,
    LEVEL,
    IS_PLAN,
    "year",
    "depots_under_works",
    "buses_total",
    "buses_usable",
    DISPLACED,
    PLACED,
    TIMETABLED,
    "trips_covered",
    EMPTY_KM,
    EUR_PER_KM,
    "extra_empty_km_cost_eur",
]
TRUE = {"true", "1", "yes"}


def read_rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def num(text: str) -> float | None:
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def check_year(label: str, r: dict, depots: set[str], timetabled: int) -> None:
    """The V-10 targets for one plan row."""
    names = [n.strip() for n in (r["depots_under_works"] or "").split(";") if n.strip()]
    unknown = [n for n in names if n not in depots]
    check(
        f"{label}: at most {MAX_DEPOTS_UNDER_WORKS} depots under works, each a File_3 depot",
        len(names) <= MAX_DEPOTS_UNDER_WORKS and not unknown,
        f"{len(names)}: {', '.join(names) or 'none'}"
        + (f"; not in File_3: {unknown}" if unknown else ""),
    )
    total, usable = num(r["buses_total"]), num(r["buses_usable"])
    share = usable / total * 100 if total and usable is not None else None
    check(
        f"{label}: at least {MIN_USABLE_PCT:.0f} % of buses usable",
        share is not None and share >= MIN_USABLE_PCT,
        f"{r['buses_usable']} of {r['buses_total']}"
        + (f" = {share:.1f} %" if share is not None else ""),
    )
    moved, placed = num(r[DISPLACED]), num(r[PLACED])
    check(
        f"{label}: 100 % of displaced buses placed",
        moved is not None and placed is not None and placed == moved,
        f"{r[PLACED]} of {r[DISPLACED]}",
    )
    planned, covered = num(r[TIMETABLED]), num(r["trips_covered"])
    check(
        f"{label}: 100 % of timetabled trips covered",
        planned == timetabled and covered == timetabled,
        f"{r['trips_covered']} of {r[TIMETABLED]} in the table; the feed runs {timetabled}",
    )
    km, rate, cost = (
        num(r[EMPTY_KM]),
        num(r[EUR_PER_KM]),
        num(r["extra_empty_km_cost_eur"]),
    )
    check(
        f"{label}: a euro cost for the extra empty km, = km x euro per km",
        None not in (km, rate, cost) and abs(km * rate - cost) <= EUR_ROUNDING,
        f"{r[EMPTY_KM]} km x {r[EUR_PER_KM]} = {r['extra_empty_km_cost_eur']} euro",
    )


def main() -> None:
    depots = {r["depot_name"] for r in read_rows(need(FILE_3, "File_3"))}
    feed = need(RAW / SETTINGS["RAW_FILES"]["gtfs"][0], "the saved EMT timetable feed")
    timetabled = len(day_trips(feed, SETTINGS["GTFS_DATE"]))
    rows = read_rows(need_match(HANDOFF, WORKS, "the depot works table (task T-017)"))
    missing = [c for c in COLUMNS if rows and c not in rows[0]]
    if not check(
        "the depot works table has its columns",
        rows and not missing,
        f"missing {missing}",
    ):
        finish()
    plan = [r for r in rows if (r[IS_PLAN] or "").strip().lower() in TRUE]
    check(
        "the table marks plan rows (is_plan)",
        plan,
        f"{len(plan)} of {len(rows)} rows marked is_plan",
    )
    levels = sorted({r[LEVEL] for r in plan})
    off_level = [
        r
        for r in plan
        if num(r[LEVEL]) is None
        or abs(num(r[LEVEL]) - PLAN_PLACES_LOST_SHARE) > SHARE_ROUNDING
    ]
    check(
        f"every plan row is the D-042 level ({PLAN_PLACES_LOST_SHARE:.0%} of places lost)",
        plan and not off_level,
        f"levels of the plan rows: {', '.join(levels) or 'none'}; {len(off_level)} rows off the level",
    )
    by_scenario: dict[str, dict[str, list[dict]]] = {}
    for r in plan:
        by_scenario.setdefault(r[SCENARIO].strip(), {}).setdefault(
            r["year"].strip(), []
        ).append(r)
    for scenario, years in sorted(by_scenario.items()):
        absent = [y for y in YEARS if y not in years]
        repeated = [y for y, found in years.items() if len(found) != 1]
        extra = [y for y in years if y not in YEARS]
        check(
            f"S{scenario}: exactly one plan row for every year 2026 to 2035",
            not absent and not repeated and not extra,
            f"{len(years)} years; missing {absent}; more than one row in {repeated}; "
            f"outside 2026-2035: {extra}",
        )
    for scenario, years in sorted(by_scenario.items()):
        for year in YEARS:
            for r in years.get(year, []):
                check_year(f"S{scenario} {year}", r, depots, timetabled)
    finish()


if __name__ == "__main__":
    main()
