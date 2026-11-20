"""Proof V-07: the benchmark rows recomputed from each city's timetable feed match File_1, and the
lines step and the night-charge test ran on 1 other city.

    python pipeline/checks/check_benchmark.py

Inputs:
    pipeline/analysis/files/File_1.csv              the benchmark rows (one per city)
    the saved timetable feeds                       Madrid: settings RAW_FILES["gtfs"]; the other
                                                    cities: pipeline/evidence/data_raw/peers/<city>/*.zip
                                                    (the zip that has services on the reference date)
Tables looked for in pipeline/analysis/handoff/ (name patterns):
    PERIMETER    peer_run_lines*.csv   one row per city and line, with city, line and route_ids
                 (the route_id values of the city's network perimeter, separated by ; or |).
                 Only the list of route_ids is taken from it; trips and km are worked out here.
    SECOND_CITY  *second_city*.csv, *night_charge*.csv   the lines step and the night-charge test
                 on another city (task T-022): one row per line, with city, line or line_id,
                 daily_km or km, peak_buses, km_per_bus_day, bus_type, and the result of the test
                 in charging_strategy (Depot when the line lasts the day on a night charge).

What it checks:
    1. for every File_1 city, from its feed on the File_1 reference_date and its perimeter:
       n_bus_lines equals the count of lines with at least one trip, and daily_bus_km equals the
       sum of trip km within KM_TOLERANCE_PCT (trip km = length of the trip's shape, measured here)
    2. energy_full_bev_mwh_day = daily_bus_km x the Standard kWh per km (settings) / 1000
    3. the second-city table covers 1 city other than Madrid; its line km match that city's feed
       line by line (within KM_TOLERANCE_PCT); km_per_bus_day = km / peak_buses; and the test
       result is Depot exactly when km_per_bus_day is within the range of the bus type (settings)

The script only reads.
"""

from __future__ import annotations

import csv
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need, need_match
from pipeline.checks.feeds import active_services, day_trips
from pipeline.settings import load_settings

SETTINGS = load_settings()
FILE_1 = ROOT / "pipeline" / "analysis" / "files" / "File_1.csv"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"
RAW = ROOT / "pipeline" / "evidence" / "data_raw"
PEERS = RAW / "peers"
PERIMETER = ("peer_run_lines*.csv",)
SECOND_CITY = ("*second_city*.csv", "*night_charge*.csv")
HOME_CITY = SETTINGS["CITY"]
KM_TOLERANCE_PCT = 1.0
MWH_ROUNDING = 0.0015
KWH_PER_MWH = 1000
BUS = {b["bus_type"]: b for b in SETTINGS["BUS_TYPES"].values()}
DEPOT = "Depot"
RATIO_ROUNDING = 0.05  # km_per_bus_day is printed with 1 decimal


def read_rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def pct_gap(a: float, b: float) -> float:
    return abs(a - b) / b * 100 if b else float("inf")


def feed_of(city: str, date: str) -> Path | None:
    """The saved feed of the city that has services on the date."""
    if city == HOME_CITY:
        return RAW / SETTINGS["RAW_FILES"]["gtfs"][0]
    for path in sorted((PEERS / city.lower()).glob("*.zip")):
        with zipfile.ZipFile(path) as feed:
            if "trips.txt" in feed.namelist() and active_services(feed, date):
                return path
    return None


def perimeters(rows: list[dict]) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for row in rows:
        ids = {x for x in re.split(r"[;|\s]+", row.get("route_ids") or "") if x}
        out.setdefault(row["city"], set()).update(ids)
    return out


def recompute_city(row: dict, perimeter: set[str]):
    city = row["city"]
    date = row["reference_date"].replace("-", "")
    path = feed_of(city, date)
    if not check(
        f"{city}: the saved timetable feed for {row['reference_date']} is present",
        path is not None and path.is_file(),
        path.relative_to(ROOT).as_posix()
        if path
        else f"no zip with services on {date}",
    ):
        return None
    if not check(
        f"{city}: the network perimeter is listed",
        bool(perimeter),
        f"{len(perimeter)} route_ids",
    ):
        return None
    trips = day_trips(path, date, perimeter)
    by_line = trips.groupby("line")["km"].sum()
    lines, km = len(by_line), float(trips["km"].sum())
    check(
        f"{city}: n_bus_lines equals the lines with a trip in the feed",
        str(lines) == row["n_bus_lines"].strip(),
        f"file {row['n_bus_lines']}, feed {lines}",
    )
    shown = float(row["daily_bus_km"])
    check(
        f"{city}: daily_bus_km equals the feed's trip km (within {KM_TOLERANCE_PCT} %)",
        pct_gap(shown, km) <= KM_TOLERANCE_PCT,
        f"file {shown:,.1f}, feed {km:,.1f} ({pct_gap(shown, km):.2f} % apart, {len(trips)} trips)",
    )
    kwh_km = BUS["Standard"]["kwh_per_km"]
    energy = row.get("energy_full_bev_mwh_day", "").strip()
    check(
        f"{city}: energy_full_bev_mwh_day = daily_bus_km x {kwh_km} / 1000",
        energy != ""
        and abs(float(energy) - shown * kwh_km / KWH_PER_MWH) <= MWH_ROUNDING,
        f"file {energy}, recomputed {shown * kwh_km / KWH_PER_MWH:.3f}",
    )
    return by_line


def first(row: dict, *names: str) -> str:
    for name in names:
        if (row.get(name) or "").strip():
            return row[name].strip()
    return ""


def second_city(f1: list[dict], perimeter: dict[str, set[str]]) -> None:
    table = need_match(HANDOFF, SECOND_CITY, "the second-city run table (task T-022)")
    rows = read_rows(table)
    cities = sorted({r.get("city", "").strip() for r in rows} - {HOME_CITY, ""})
    if not check(
        "the lines step and the night-charge test ran on 1 other city",
        len(cities) >= 1,
        ", ".join(cities) or "no city other than Madrid in the table",
    ):
        return
    dates = {r["city"]: r["reference_date"] for r in f1}
    for city in cities:
        mine = [r for r in rows if r.get("city", "").strip() == city]
        date = dates.get(city, "")
        if not check(
            f"{city}: has a File_1 reference date", bool(date), date or "not in File_1"
        ):
            continue
        path = feed_of(city, date.replace("-", ""))
        if path is None:
            check(
                f"{city}: feed present",
                False,
                "no saved feed with services on the date",
            )
            continue
        feed_km = (
            day_trips(path, date.replace("-", ""), perimeter.get(city))
            .groupby("line")["km"]
            .sum()
        )
        wrong_km, wrong_ratio, wrong_test, unread = [], [], [], []
        for r in mine:
            line = first(r, "line_id", "line")
            try:
                km = float(first(r, "daily_km", "km"))
                peak = float(first(r, "peak_buses"))
                per_bus = float(first(r, "km_per_bus_day"))
                limit = BUS[first(r, "bus_type")]["range_km"]
            except (ValueError, KeyError):
                unread.append(line)
                continue
            if (
                line not in feed_km
                or pct_gap(km, float(feed_km[line])) > KM_TOLERANCE_PCT
            ):
                wrong_km.append(f"{line}: {km} vs feed {feed_km.get(line, 'none')}")
            if peak <= 0 or abs(per_bus - km / peak) > RATIO_ROUNDING:
                wrong_ratio.append(line)
            if (first(r, "charging_strategy") == DEPOT) != (per_bus <= limit):
                wrong_test.append(line)
        check(
            f"{city}: every row is readable",
            mine and not unread,
            f"{len(mine)} rows; unreadable: {unread[:5]}",
        )
        check(
            f"{city}: line km match the feed",
            not wrong_km,
            f"{len(mine) - len(wrong_km)} of {len(mine)}; {wrong_km[:3]}",
        )
        check(
            f"{city}: km_per_bus_day = km / peak_buses",
            not wrong_ratio,
            f"wrong on {wrong_ratio[:5]}",
        )
        check(
            f"{city}: night-charge test is Depot exactly when km_per_bus_day is within range",
            not wrong_test,
            f"wrong on {wrong_test[:5]}",
        )


def main() -> None:
    f1 = read_rows(need(FILE_1, "File_1"))
    perimeter = perimeters(
        read_rows(need_match(HANDOFF, PERIMETER, "the benchmark perimeter table"))
    )
    for row in f1:
        recompute_city(row, perimeter.get(row["city"], set()))
    second_city(f1, perimeter)
    finish()


if __name__ == "__main__":
    main()
