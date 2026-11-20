"""Proof V-04: File_1 to File_4 have the exact names, columns, value types, format and row counts.

    python pipeline/checks/check_files.py

What the brief sets (pipeline/run/docs/brief.txt, section 5.2) and this script checks:
    names      exactly File_1.csv to File_4.csv, and no other File_*.csv beside them
    format     UTF-8, comma separated, decimal point, one header row
    columns    the exact field names, in the brief's order
    types      Integer, Float, Date, Categorical or String, field by field
    rows       File_1: Madrid plus at least three eligible capitals, one row per city
               File_2: one row per line, line_id unique, as many rows as Madrid n_bus_lines
               File_3: one row per modelled depot, five or six, every File_2 depot present
               File_4: exactly 20 rows, 2026 to 2035 for scenarios 0 and 1

The script only reads the four files. It stops with an error when a file is missing or empty.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need

FILES = ROOT / "pipeline" / "analysis" / "files"
CITIES = ["Madrid", "London", "Paris", "Berlin", "Brussels", "Helsinki", "Copenhagen"]
DEPOTS = [
    "Carabanchel",
    "Fuencarral",
    "La Elipa",
    "Entrevías",
    "Sanchinarro",
    "Las Tablas",
]
FIRST_YEAR, LAST_YEAR = 2026, 2035
# (field, type, allowed values or None, may be empty)
SCHEMA = {
    "File_1.csv": [
        ("city", "categorical", CITIES, False),
        ("operator", "string", None, False),
        ("reference_date", "date", None, False),
        ("n_bus_lines", "integer", None, False),
        ("daily_bus_km", "float", None, False),
        ("fleet_total", "integer", None, False),
        ("ze_fleet", "integer", None, False),
        ("ze_share_pct", "float1", None, False),
        ("fleet_data_year", "integer", None, False),
        ("ze_target_year", "integer", None, True),
        ("charging_model", "categorical", ["Depot", "Opportunity", "Mixed"], False),
        ("energy_full_bev_mwh_day", "float", None, False),
        ("grid_co2_g_kwh", "float", None, False),
        ("source_urls", "string", None, False),
    ],
    "File_2.csv": [
        ("line_id", "string", None, False),
        ("daily_km", "float", None, False),
        ("peak_buses", "integer", None, False),
        ("km_per_bus_day", "float", None, False),
        ("bus_type", "categorical", ["Standard", "Articulated"], False),
        ("energy_kwh_bus_day", "float", None, False),
        (
            "charging_strategy",
            "categorical",
            ["Depot", "Opportunity", "Not_feasible"],
            False,
        ),
        ("depot_name", "categorical", DEPOTS, False),
        ("priority_rank", "integer", None, False),
        ("electrification_year", "integer", None, False),
        ("co2_avoided_t_year", "float", None, False),
    ],
    "File_3.csv": [
        ("depot_name", "categorical", DEPOTS, False),
        ("latitude", "float", None, False),
        ("longitude", "float", None, False),
        ("n_lines_assigned", "integer", None, False),
        ("buses_assigned", "integer", None, False),
        ("night_energy_mwh", "float", None, False),
        ("peak_mw_unmanaged", "float", None, False),
        ("peak_mw_managed", "float", None, False),
        ("connection_mw_estimate", "float", None, False),
        ("connection_evidence", "categorical", ["Evidenced", "Estimated"], False),
        ("readiness_status", "categorical", ["Ready", "Upgrade", "Critical"], False),
        ("conversion_year", "integer", None, False),
    ],
    "File_4.csv": [
        ("year", "integer", None, False),
        ("scenario", "integer", None, False),
        ("fleet_total", "integer", None, False),
        ("n_bev", "integer", None, False),
        ("n_h2", "integer", None, False),
        ("n_cng", "integer", None, False),
        ("ze_share_pct", "float1", None, False),
        ("electricity_mwh", "float", None, False),
        ("cng_t", "float", None, False),
        ("co2_t", "float", None, False),
        ("co2_avoided_t", "float", None, False),
        ("capex_meur", "float", None, False),
    ],
}
INTEGER = re.compile(r"-?\d+")
FLOAT = re.compile(r"-?\d+(\.\d+)?")
FLOAT1 = re.compile(r"-?\d+(\.\d)?")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
SHAPE = {
    "integer": INTEGER,
    "float": FLOAT,
    "float1": FLOAT1,
    "date": DATE,
}
SAID = {
    "integer": "a whole number",
    "float": "a number with a decimal point",
    "float1": "a number with at most one decimal",
    "date": "a date written YYYY-MM-DD",
}


def read_rows(path: Path) -> tuple[list[str], list[list[str]]] | None:
    """(header, data rows) of a comma-separated UTF-8 file, or None when it is not UTF-8."""
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return None
    rows = [row for row in csv.reader(text.lstrip("﻿").splitlines()) if row]
    return (rows[0], rows[1:]) if rows else ([], [])


def bad_cells(rows: list[dict], field: str, kind: str, allowed, may_be_empty: bool):
    """The values of one field that do not have the type the brief sets."""
    bad = []
    for number, row in enumerate(rows, 2):
        value = row[field]
        if value == "":
            if not may_be_empty:
                bad.append(f"line {number}: empty")
        elif value != value.strip():
            bad.append(f"line {number}: {value!r} has spaces around it")
        elif kind == "categorical":
            if value not in allowed:
                bad.append(f"line {number}: {value!r}")
        elif kind != "string" and not SHAPE[kind].fullmatch(value):
            bad.append(f"line {number}: {value!r}")
    return bad


def check_file(name: str) -> list[dict] | None:
    """Check one file's format, columns and types. Returns its rows, or None when unreadable."""
    path = need(FILES / name, name)
    read = read_rows(path)
    if not check(
        f"{name} is UTF-8",
        read is not None,
        "decoded" if read is not None else "the bytes are not valid UTF-8",
    ):
        return None
    header, data = read
    fields = [field for field, _, _, _ in SCHEMA[name]]
    columns_ok = check(
        f"{name} has the brief's columns in the brief's order",
        header == fields,
        "exact match"
        if header == fields
        else f"found {header}, the brief sets {fields}",
    )
    width_ok = check(
        f"{name} has {len(header)} cells in every row (comma separated, decimal point)",
        all(len(row) == len(header) for row in data),
        f"{sum(len(row) != len(header) for row in data)} row(s) with another number of cells",
    )
    if not (columns_ok and width_ok):
        return None
    rows = [dict(zip(header, row)) for row in data]
    for field, kind, allowed, may_be_empty in SCHEMA[name]:
        bad = bad_cells(rows, field, kind, allowed, may_be_empty)
        expected = (
            "one of " + ", ".join(allowed)
            if kind == "categorical"
            else SAID.get(kind, "text")
        )
        check(
            f"{name} {field} is {expected}",
            not bad,
            "; ".join(bad[:5]) + (" ..." if bad[5:] else "")
            if bad
            else f"{len(rows)} value(s)",
        )
    return rows


def unique(rows: list[dict], field: str) -> bool:
    values = [row[field] for row in rows]
    return len(values) == len(set(values))


def main() -> None:
    need(FILES, "the folder of the four files")
    present = sorted(p.name for p in FILES.glob("File_*"))
    check(
        "the folder holds exactly File_1.csv to File_4.csv",
        present == sorted(SCHEMA),
        ", ".join(present),
    )
    tables = {name: check_file(name) for name in SCHEMA}
    f1, f2, f3, f4 = (tables[name] for name in sorted(SCHEMA))

    if f1 is not None:
        cities = [row["city"] for row in f1]
        check("File_1 has one row per city", unique(f1, "city"), ", ".join(cities))
        check(
            "File_1 has Madrid plus at least three other eligible capitals",
            "Madrid" in cities and len(set(cities) - {"Madrid"}) >= 3,
            f"{len(cities)} row(s): {', '.join(cities)}",
        )
        empty_urls = [row["city"] for row in f1 if not row["source_urls"].strip()]
        check(
            "File_1 source_urls is filled in every row",
            not empty_urls,
            "every row" if not empty_urls else f"empty for {', '.join(empty_urls)}",
        )
    if f2 is not None:
        check(
            "File_2 has one row per line (line_id unique)",
            unique(f2, "line_id") and len(f2) > 0,
            f"{len(f2)} row(s), {len({row['line_id'] for row in f2})} line(s)",
        )
        ranks = sorted(
            int(row["priority_rank"])
            for row in f2
            if INTEGER.fullmatch(row["priority_rank"])
        )
        check(
            "File_2 priority_rank is unique, 1 to the number of lines",
            ranks == list(range(1, len(f2) + 1)),
            f"{len(ranks)} rank(s), lowest {ranks[0] if ranks else '-'}, "
            f"highest {ranks[-1] if ranks else '-'}",
        )
    if f1 is not None and f2 is not None:
        madrid = [row for row in f1 if row["city"] == "Madrid"]
        stated = madrid[0]["n_bus_lines"] if madrid else "no Madrid row"
        check(
            "File_2 has as many rows as Madrid n_bus_lines in File_1",
            stated == str(len(f2)),
            f"File_1 says {stated}, File_2 has {len(f2)}",
        )
    if f3 is not None:
        names = [row["depot_name"] for row in f3]
        check(
            "File_3 has one row per depot, five or six",
            unique(f3, "depot_name") and len(f3) in (5, 6),
            f"{len(f3)} row(s): {', '.join(names)}",
        )
        check(
            "File_3 holds the five established depots",
            set(DEPOTS[:5]) <= set(names),
            "all five"
            if set(DEPOTS[:5]) <= set(names)
            else f"missing {sorted(set(DEPOTS[:5]) - set(names))}",
        )
    if f2 is not None and f3 is not None:
        missing = sorted(
            {row["depot_name"] for row in f2} - {row["depot_name"] for row in f3}
        )
        check(
            "every File_2 depot_name is a File_3 depot",
            not missing,
            "all present" if not missing else f"not in File_3: {missing}",
        )
    if f4 is not None:
        wanted = sorted(
            (str(year), str(scenario))
            for year in range(FIRST_YEAR, LAST_YEAR + 1)
            for scenario in (0, 1)
        )
        found = sorted((row["year"], row["scenario"]) for row in f4)
        check(
            f"File_4 has exactly 20 rows: {FIRST_YEAR} to {LAST_YEAR} for scenarios 0 and 1",
            found == wanted,
            f"{len(f4)} row(s)",
        )
    finish()


if __name__ == "__main__":
    main()
