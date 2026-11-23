"""Proof V-09: after the re-cut, the day replay shows 0 duties short of battery in S1 for every year
from 2026 to 2035, and every timetabled trip is still run by exactly one bus.

    python pipeline/checks/check_duty_recut.py

Inputs:
    the saved EMT timetable feed (settings RAW_FILES["gtfs"]) on the reference date (GTFS_DATE)
Tables looked for (name patterns):
    TRIPS     pipeline/analysis/handoff/  duty_trips_recut*.csv, then *recut*trips*.csv, then
              duty_trips*.csv: the re-cut trips (duty_trips_recut.csv) when that table exists,
              the timetable duties only when it does not
              one row per trip in a duty after the re-cut (task T-015): duty_id, trip_id, km
    REPLAY    pipeline/analysis/handoff/sim/  duty_battery*.csv
              the day replay, one row per scenario, year and duty: scenario, year, duty_id,
              bus_type, km (in service), depot_run_km (to and from the depot), flag

What it checks, worked out here:
    1. every trip run on the reference date in the feed is in exactly one duty, and the duties hold
       no trip the feed does not run that day
    2. each duty's in-service km in the replay equals the sum of its trips' km (within KM_TOLERANCE)
    3. a duty is short of battery when km + depot_run_km is above the range of its bus type
       (settings BUS_TYPES range_km, the brief's fixed range); recounted here for every year
       2026 to 2035 of S1, the count is 0 in every year, and the replay's flag says the same

The script only reads.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need, need_match
from pipeline.checks.feeds import day_trips
from pipeline.settings import load_settings

SETTINGS = load_settings()
RAW = ROOT / "pipeline" / "evidence" / "data_raw"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"
TRIPS = ("duty_trips_recut*.csv", "*recut*trips*.csv", "duty_trips*.csv")
REPLAY = ("duty_battery*.csv",)
YEARS = list(range(2026, 2036))
S1 = {"1", "S1"}
SHORT_FLAG = "short"
KM_TOLERANCE = 0.05
RANGE_KM = {b["bus_type"]: b["range_km"] for b in SETTINGS["BUS_TYPES"].values()}


def main() -> None:
    feed = need(RAW / SETTINGS["RAW_FILES"]["gtfs"][0], "the saved EMT timetable feed")
    timetable = day_trips(feed, SETTINGS["GTFS_DATE"])
    trips = pd.read_csv(
        need_match(HANDOFF, TRIPS, "the duties after the re-cut"),
        dtype={"trip_id": str, "duty_id": str},
    )
    replay = pd.read_csv(
        need_match(HANDOFF / "sim", REPLAY, "the day replay"),
        dtype={"duty_id": str, "scenario": str},
    )

    counts = trips["trip_id"].value_counts()
    twice = counts[counts > 1]
    wanted = set(timetable["trip_id"])
    held = set(trips["trip_id"])
    check(
        "every timetabled trip is run by exactly one bus",
        not twice.size and wanted <= held,
        f"{len(wanted & held)} of {len(wanted)} trips in a duty; {len(wanted - held)} in none; "
        f"{twice.size} in more than one",
    )
    check(
        "the duties hold no trip the timetable does not run",
        held <= wanted,
        f"{len(held - wanted)} extra trips",
    )

    s1 = replay[replay["scenario"].astype(str).isin(S1)].copy()
    missing = [y for y in YEARS if y not in set(s1["year"])]
    check(
        "the replay has S1 for every year 2026 to 2035",
        not missing,
        f"missing years: {missing}" if missing else "10 years",
    )
    duty_km = trips.groupby("duty_id")["km"].sum()
    last = s1[s1["year"] == max(YEARS)]
    gap = (
        last.set_index("duty_id")["km"] - duty_km.reindex(last["duty_id"]).values
    ).abs()
    check(
        f"each duty's km in the replay equals the sum of its trips (within {KM_TOLERANCE} km)",
        len(last) and gap.notna().all() and (gap <= KM_TOLERANCE).all(),
        f"{int((gap <= KM_TOLERANCE).sum())} of {len(last)} duties in {max(YEARS)}",
    )

    limit = s1["bus_type"].map(RANGE_KM)
    check(
        "every replayed duty has a known bus type",
        limit.notna().all(),
        f"{int(limit.isna().sum())} unknown",
    )
    s1["short_here"] = (s1["km"] + s1["depot_run_km"]) > limit
    s1["short_flag"] = s1["flag"].astype(str).str.lower() == SHORT_FLAG
    for year in YEARS:
        one = s1[s1["year"] == year]
        short = int(one["short_here"].sum())
        check(
            f"S1 {year}: 0 duties short of battery",
            len(one) and short == 0,
            f"{short} of {len(one)} duties short",
        )
    disagree = int((s1["short_here"] != s1["short_flag"]).sum())
    check(
        "the replay's flag agrees with the recount",
        disagree == 0,
        f"{disagree} duties disagree",
    )
    finish()


if __name__ == "__main__":
    main()
