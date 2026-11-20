"""Proof V-05: an independent recomputation matches the four files, 4 of 4 stage verdicts pass and
0 checks fail.

    python pipeline/checks/check_stages.py

1. Line km       the reference-day trips of the saved EMT timetable feed are summed per line and
                 compared with File_2 daily_km, line by line (tolerance KM_TOLERANCE km a line).
2. Energy and    File_2 km per bus, energy per bus, charging strategy and CO2 avoided, and File_3
   depot power   lines, buses, night energy, both peaks, readiness and conversion year, are worked
                 out again from File_2 with the settings values (tolerance: half a unit of the last
                 decimal the file prints, plus ROUNDING for values built on rounded values).
3. Identities    the cross-file identities of the brief's Rule 3 and the File_4 identities.
4. Stage checks  every stage check script in pipeline/checks/stage/ that needs no internet is run
                 and must end without a failed check (ONLINE below names the ones left out).
5. Verdicts      the four stage verdicts say pass and hold no blocking problem, and the cross-checks
                 NB4 saved (m19_checks.csv) hold no FAIL.

The script only reads. Nothing is imported from the analysis code.
"""

from __future__ import annotations

import csv
import datetime
import io
import json
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need
from pipeline.settings import load_settings

FILES = ROOT / "pipeline" / "analysis" / "files"
RAW = ROOT / "pipeline" / "evidence" / "data_raw"
STAGE = ROOT / "pipeline" / "checks" / "stage"
VERDICTS = ROOT / "pipeline" / "checks" / "verdicts"
NB4_CHECKS = ROOT / "pipeline" / "analysis" / "handoff" / "sim" / "m19_checks.csv"
# Stage checks that open the internet: they are run by a person, with a connection.
ONLINE = {
    "check_A_citations.py",
    "check_A_live2.py",
    "check_B_live.py",
    "check_C_citations.py",
    "check_D_citations.py",
}
KM_TOLERANCE = 0.01
ROUNDING = 0.002
STAGE_TIMEOUT_S = 3600
READINESS_UPGRADE_FACTOR = 1.5
KW_PER_MW = 1000
SETTINGS = load_settings()
BUS = {b["bus_type"]: b for b in SETTINGS["BUS_TYPES"].values()}


def rows_of(name: str) -> list[dict]:
    path = need(FILES / name, name)
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def decimals(text: str) -> int:
    return len(text.split(".")[1]) if "." in text else 0


def same(shown: str, value: float, slack: float = 0.0) -> bool:
    """True when the file's printed value equals the recomputed one at the printed precision."""
    return abs(float(shown) - value) <= 0.5 * 10 ** -decimals(shown) + slack + 1e-9


def compare(name: str, pairs: list[tuple[str, str, float]], slack: float = 0.0) -> None:
    """One check over (label, value in the file, recomputed value)."""
    wrong = [
        f"{label}: file {shown}, recomputed {value:.4f}"
        for label, shown, value in pairs
        if not same(shown, value, slack)
    ]
    check(
        name,
        pairs and not wrong,
        f"{len(pairs) - len(wrong)} of {len(pairs)} match"
        + ("; " + "; ".join(wrong[:5]) if wrong else ""),
    )


def feed_table(feed: zipfile.ZipFile, name: str) -> list[dict]:
    with feed.open(name) as handle:
        return list(csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8-sig")))


def line_km_from_feed() -> dict[str, float]:
    """Scheduled in-service km per public line code on the reference date, from the saved feed."""
    feed = zipfile.ZipFile(
        need(RAW / SETTINGS["RAW_FILES"]["gtfs"][0], "the saved EMT timetable feed")
    )
    date = SETTINGS["GTFS_DATE"]
    weekday = [
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    ][datetime.date(int(date[:4]), int(date[4:6]), int(date[6:])).weekday()]
    active = {
        r["service_id"]
        for r in feed_table(feed, "calendar.txt")
        if r["start_date"] <= date <= r["end_date"] and r[weekday] == "1"
    }
    for r in feed_table(feed, "calendar_dates.txt"):
        if r["date"] == date:
            if r["exception_type"] == "1":
                active.add(r["service_id"])
            else:
                active.discard(r["service_id"])
    code = {
        r["route_id"]: r["route_short_name"] for r in feed_table(feed, "routes.txt")
    }
    trip_line = {
        r["trip_id"]: code[r["route_id"]]
        for r in feed_table(feed, "trips.txt")
        if r["service_id"] in active
    }
    low: dict[str, float] = {}
    high: dict[str, float] = {}
    with feed.open("stop_times.txt") as handle:
        for r in csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8-sig")):
            trip = r["trip_id"]
            if trip in trip_line and r["shape_dist_traveled"] != "":
                d = float(r["shape_dist_traveled"])
                if trip not in low or d < low[trip]:
                    low[trip] = d
                if trip not in high or d > high[trip]:
                    high[trip] = d
    km: dict[str, float] = defaultdict(float)
    for trip, line in trip_line.items():
        km[line] += (high.get(trip, 0.0) - low.get(trip, 0.0)) / 1000
    check(
        "every reference-day trip of the feed has a distance",
        trip_line and len(low) == len(trip_line),
        f"{len(low)} of {len(trip_line)} trips on {date}",
    )
    return dict(km)


def part_line_km(f2: list[dict]) -> None:
    km = line_km_from_feed()
    in_file = {r["line_id"] for r in f2}
    check(
        "File_2 holds exactly the lines with a trip on the reference date",
        in_file == set(km),
        f"{len(in_file)} in File_2, {len(km)} in the feed"
        + (f"; differ: {sorted(in_file ^ set(km))[:8]}" if in_file != set(km) else ""),
    )
    gaps = sorted(
        (abs(float(r["daily_km"]) - km[r["line_id"]]), r["line_id"])
        for r in f2
        if r["line_id"] in km
    )
    worst = gaps[-1] if gaps else (0.0, "-")
    check(
        f"File_2 daily_km equals the feed's km per line within {KM_TOLERANCE} km",
        gaps and worst[0] <= KM_TOLERANCE,
        f"largest gap {worst[0]:.4f} km (line {worst[1]}); total "
        f"{sum(km.values()):,.2f} km in the feed, "
        f"{sum(float(r['daily_km']) for r in f2):,.2f} in File_2",
    )


def part_energy(f2: list[dict]) -> None:
    eff, days = SETTINGS["GRID_EFF"], SETTINGS["SERVICE_DAYS_PER_YEAR"]
    elec, cng = SETTINGS["ELEC_TCO2_PER_MWH"], SETTINGS["CNG_KGCO2_PER_KG"]
    per_bus, energy, avoided, wrong_strategy = [], [], [], []
    for r in f2:
        bus = BUS[r["bus_type"]]
        km_bus = float(r["daily_km"]) / int(r["peak_buses"])
        per_bus.append((r["line_id"], r["km_per_bus_day"], km_bus))
        energy.append(
            (
                r["line_id"],
                r["energy_kwh_bus_day"],
                float(r["km_per_bus_day"]) * bus["kwh_per_km"],
            )
        )
        year_km = float(r["daily_km"]) * days
        tonnes = (
            year_km * bus["cng_kg_per_km"] * cng / 1000
            - year_km * bus["kwh_per_km"] / eff / 1000 * elec
        )
        avoided.append((r["line_id"], r["co2_avoided_t_year"], tonnes))
        within = float(r["km_per_bus_day"]) <= bus["range_km"]
        if within != (r["charging_strategy"] == "Depot"):
            wrong_strategy.append(r["line_id"])
    compare("File_2 km_per_bus_day = daily_km / peak_buses", per_bus)
    compare(
        "File_2 energy_kwh_bus_day = km per bus x the settings kWh per km",
        energy,
        ROUNDING,
    )
    compare(
        "File_2 co2_avoided_t_year = CNG emissions - electricity emissions", avoided
    )
    check(
        "File_2 charging_strategy is Depot if and only if km per bus is within the range",
        f2 and not wrong_strategy,
        f"{len(f2) - len(wrong_strategy)} of {len(f2)} lines"
        + (f"; wrong: {wrong_strategy[:8]}" if wrong_strategy else ""),
    )


def part_depots(f2: list[dict], f3: list[dict]) -> None:
    lines, buses, energy, year = Counter(), Counter(), Counter(), {}
    for r in f2:
        d = r["depot_name"]
        lines[d] += 1
        buses[d] += int(r["peak_buses"])
        energy[d] += int(r["peak_buses"]) * float(r["energy_kwh_bus_day"]) / 1000
        year[d] = max(year.get(d, 0), int(r["electrification_year"]))
    hours, eff, kw = (
        SETTINGS["CHARGE_HOURS"],
        SETTINGS["GRID_EFF"],
        SETTINGS["CHARGER_KW"],
    )
    counts, night, unmanaged, managed, labels, years = [], [], [], [], [], []
    for r in f3:
        d = r["depot_name"]
        counts.append((f"{d} lines", r["n_lines_assigned"], lines[d]))
        counts.append((f"{d} buses", r["buses_assigned"], buses[d]))
        night.append((d, r["night_energy_mwh"], energy[d]))
        unmanaged.append((d, r["peak_mw_unmanaged"], buses[d] * kw / KW_PER_MW))
        managed.append(
            (d, r["peak_mw_managed"], float(r["night_energy_mwh"]) / (hours * eff))
        )
        need_mw, have_mw = (
            float(r["peak_mw_managed"]),
            float(r["connection_mw_estimate"]),
        )
        label = (
            "Ready"
            if need_mw <= have_mw
            else "Upgrade"
            if need_mw <= READINESS_UPGRADE_FACTOR * have_mw
            else "Critical"
        )
        labels.append(
            f"{d}: file {r['readiness_status']}, rule {label}"
            * (label != r["readiness_status"])
        )
        years.append((d, r["conversion_year"], year.get(d, 0)))
    compare("File_3 n_lines_assigned and buses_assigned are the File_2 counts", counts)
    compare(
        "File_3 night_energy_mwh = sum of peak buses x energy per bus", night, ROUNDING
    )
    compare("File_3 peak_mw_unmanaged = buses x the settings charger power", unmanaged)
    compare(
        "File_3 peak_mw_managed = night energy / (window hours x efficiency)", managed
    )
    compare("File_3 conversion_year = latest electrification_year of its lines", years)
    wrong = [text for text in labels if text]
    check(
        "File_3 readiness_status follows the brief's Rule 4",
        f3 and not wrong,
        f"{len(f3) - len(wrong)} of {len(f3)} depots"
        + ("; " + "; ".join(wrong) if wrong else ""),
    )


def part_identities(
    f1: list[dict], f2: list[dict], f3: list[dict], f4: list[dict]
) -> None:
    madrid = [r for r in f1 if r["city"] == SETTINGS["CITY"]]
    if check("File_1 has one Madrid row", len(madrid) == 1, f"{len(madrid)} row(s)"):
        m = madrid[0]
        compare(
            "Madrid File_1 daily_bus_km = sum of File_2 daily_km",
            [("km", m["daily_bus_km"], sum(float(r["daily_km"]) for r in f2))],
            ROUNDING * len(f2),
        )
        check(
            "Madrid File_1 n_bus_lines = number of File_2 rows",
            m["n_bus_lines"] == str(len(f2)),
            f"File_1 {m['n_bus_lines']}, File_2 {len(f2)}",
        )
        date = SETTINGS["GTFS_DATE"]
        wanted = f"{date[:4]}-{date[4:6]}-{date[6:]}"
        check(
            "Madrid File_1 reference_date is the File_2 reference date of the settings",
            m["reference_date"] == wanted,
            f"File_1 {m['reference_date']}, settings {wanted}",
        )
        check(
            "Madrid File_1 fleet_total is the published 31 December 2025 fleet and the File_4 fleet",
            int(m["fleet_total"]) == SETTINGS["PUBLISHED"]["fleet_2025_12_31"]
            and all(r["fleet_total"] == m["fleet_total"] for r in f4),
            f"File_1 {m['fleet_total']}, settings {SETTINGS['PUBLISHED']['fleet_2025_12_31']}, "
            f"File_4 {sorted({r['fleet_total'] for r in f4})}",
        )
        compare(
            "File_1 energy_full_bev_mwh_day = daily km x the settings standard kWh per km",
            [
                (
                    r["city"],
                    r["energy_full_bev_mwh_day"],
                    float(r["daily_bus_km"]) * BUS["Standard"]["kwh_per_km"] / 1000,
                )
                for r in f1
            ],
        )
        compare(
            "File_1 ze_share_pct = ze_fleet / fleet_total x 100",
            [
                (
                    r["city"],
                    r["ze_share_pct"],
                    100 * int(r["ze_fleet"]) / int(r["fleet_total"]),
                )
                for r in f1
            ],
        )
        compare(
            "Madrid File_1 grid_co2_g_kwh is the settings electricity factor",
            [("factor", m["grid_co2_g_kwh"], SETTINGS["ELEC_TCO2_PER_MWH"] * 1000)],
        )
    missing = sorted({r["depot_name"] for r in f2} - {r["depot_name"] for r in f3})
    check(
        "every File_2 depot is a File_3 depot",
        not missing,
        f"missing {missing}" if missing else "all",
    )
    ranked = sorted(f2, key=lambda r: int(r["priority_rank"]))
    late = [
        a["line_id"]
        for a, b in zip(ranked, ranked[1:])
        if int(a["electrification_year"]) > int(b["electrification_year"])
    ]
    check(
        "File_2 priority_rank is consistent with electrification_year",
        f2 and not late,
        f"{len(late)} line(s) with a better rank and a later year"
        + (f": {late[:8]}" if late else ""),
    )
    bad_sum = [
        f"{r['year']} S{r['scenario']}"
        for r in f4
        if int(r["n_bev"]) + int(r["n_h2"]) + int(r["n_cng"]) != int(r["fleet_total"])
    ]
    check(
        "File_4 n_bev + n_h2 + n_cng = fleet_total in every row",
        f4 and not bad_sum,
        f"{bad_sum or 'all rows'}",
    )
    compare(
        "File_4 ze_share_pct = 100 x (n_bev + n_h2) / fleet_total",
        [
            (
                f"{r['year']} S{r['scenario']}",
                r["ze_share_pct"],
                100 * (int(r["n_bev"]) + int(r["n_h2"])) / int(r["fleet_total"]),
            )
            for r in f4
        ],
    )
    target = [r for r in f4 if r["scenario"] == "1" and int(r["year"]) >= 2030]
    check(
        "File_4 S1 has ze_share_pct = 100 and n_cng = 0 from 2030 to 2035",
        len(target) == 6
        and all(
            float(r["ze_share_pct"]) == 100 and int(r["n_cng"]) == 0 for r in target
        ),
        f"{len(target)} row(s)",
    )


def part_stage_checks() -> None:
    scripts = sorted(p for p in STAGE.glob("check_*.py") if p.name not in ONLINE)
    check(
        "the stage check scripts are in pipeline/checks/stage/",
        bool(scripts),
        f"{len(scripts)} to run",
    )
    failed = 0
    for script in scripts:
        try:
            r = subprocess.run(
                [sys.executable, "-I", str(script)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=STAGE_TIMEOUT_S,
            )
            code = r.returncode
            tail = [
                line for line in (r.stdout + r.stderr).splitlines() if line.strip()
            ][-2:]
        except subprocess.TimeoutExpired:
            code, tail = -1, [f"no result after {STAGE_TIMEOUT_S} seconds"]
        failed += code != 0
        check(
            f"stage check {script.name} ends without a failed check",
            code == 0,
            " | ".join(tail)[:300],
        )
    check(
        "0 stage checks fail",
        scripts and failed == 0,
        f"{failed} of {len(scripts)} failed",
    )


def part_verdicts() -> None:
    passed = 0
    for stage in "ABCD":
        path = need(
            VERDICTS / f"GATE_{stage}.verdict.json", f"the stage {stage} verdict"
        )
        try:
            verdict = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            verdict = {"pass": False, "blocking": [f"cannot be read: {error}"]}
        ok = verdict.get("pass") is True and not verdict.get("blocking")
        passed += ok
        check(
            f"stage {stage} verdict says pass and has no blocking problem",
            ok,
            f"pass={verdict.get('pass')}, blocking={len(verdict.get('blocking') or [])}",
        )
    check("4 of 4 stage verdicts pass", passed == 4, f"{passed} of 4")
    with open(
        need(NB4_CHECKS, "the cross-checks NB4 saved"), encoding="utf-8-sig", newline=""
    ) as handle:
        status = Counter(
            (r.get("status") or "").strip() for r in csv.DictReader(handle)
        )
    check(
        "the cross-checks NB4 saved hold no FAIL and nothing skipped",
        status.get("PASS", 0) > 0 and set(status) == {"PASS"},
        ", ".join(f"{n} {s or 'empty'}" for s, n in sorted(status.items())),
    )


def main() -> None:
    f1, f2, f3, f4 = (rows_of(f"File_{n}.csv") for n in (1, 2, 3, 4))
    part_line_km(f2)
    part_energy(f2)
    part_depots(f2, f3)
    part_identities(f1, f2, f3, f4)
    part_stage_checks()
    part_verdicts()
    finish()


if __name__ == "__main__":
    main()
