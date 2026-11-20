"""Proof V-01: the raw downloads and the evidence tables.

    python pipeline/checks/check_evidence.py

What it checks:
    raw downloads    every row of the two source lists (SOURCES.csv, SOURCES_peers.csv) and, when
                     it exists, of the fetch log names a saved file that exists, is not empty and
                     has the size and the SHA-256 checksum that were saved with it
    evidence tables  every CSV in pipeline/evidence/tables/ has a header and at least one row;
                     the tables with a fixed set of columns (EXPECTED below) have them all;
                     every row has a source (a filled source column) and an evidence tag
                     (V, D, P or A, in a column named class, evidence_tag or tag)

A table that has no source column or no evidence tag column fails: the proof asks for a source
and a tag on every row of every evidence table. The script only reads.
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need
from pipeline.common import file_checksum

RAW = ROOT / "pipeline" / "evidence" / "data_raw"
TABLES = ROOT / "pipeline" / "evidence" / "tables"
SOURCE_LISTS = ["SOURCES.csv", "SOURCES_peers.csv"]
FETCH_LOG = RAW / "fetch_log.csv"
TAGS = {"V", "D", "P", "A"}
TAG_COLUMNS = ["class", "evidence_tag", "tag"]
SOURCE_COLUMNS = [
    "source_url",
    "source",
    "url",
    "source_ref",
    "source_name",
    "raw_file",
]
# The columns each of these tables must have (the ones the notebooks read).
EXPECTED = {
    "depots.csv": "depot_name,status,address,latitude,longitude,geocode_method,buses_2021,lines_2021",
    "grid_nodes.csv": "depot_name,distributor,node_name,voltage_kv,spare_capacity_mw,distance_km,published_date,source_url,notes",
    "depot_line_evidence.csv": "line_id,depot_name,source_url,quote,date,reliability",
    "emission_factors.csv": "factor,value,unit,boundary,year,source_url,quote,class",
    "fleet_published_totals.csv": "as_of_date,total_buses,electric,hydrogen,cng,other,source_name,source_url,quote",
    "announced_plans.csv": "published_date,item,n_buses,technology,bus_size,expected_delivery_year,value_eur,source_url,quote",
    "articulated_lines.csv": "line_id,evidence,source_url,quote,date,reliability",
    "ze_lines_2025.csv": "line_id,technology,source_url,quote,date,reliability",
    "unit_costs.csv": "item,value_eur,unit,what_is_included,year,source_url,quote,class",
    "peers.csv": "city,field,value,as_of,class,source_url,quote,notes",
    "peer_lessons.csv": "city,lesson,what_happened,source_url,transferable_to_madrid_because,limits",
}


def read_rows(path: Path) -> tuple[list[str], list[dict]]:
    """(header, rows as dictionaries) of one CSV table."""
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


OLD_PREFIXES = ("pipeline/data_raw/", "data_raw/")
moved: list[str] = []


def saved_file(local_path: str) -> Path | None:
    """The saved raw copy a source list names, wherever its path starts from.

    The raw downloads moved from pipeline/data_raw/ to pipeline/evidence/data_raw/. A path
    that still names the old folder is looked up in the new one, and counted in `moved`.
    """
    for base in (ROOT, ROOT / "pipeline", RAW):
        candidate = (base / local_path).resolve()
        if candidate.is_file():
            return candidate
    shown = Path(local_path).as_posix()
    for prefix in OLD_PREFIXES:
        if shown.startswith(prefix):
            candidate = (RAW / shown[len(prefix) :]).resolve()
            if candidate.is_file():
                moved.append(local_path)
                return candidate
    return None


def problem_of(row: dict, path_column: str) -> str:
    """What is wrong with one saved raw copy, or '' when nothing is."""
    local_path = (row.get(path_column) or "").strip()
    if not local_path:
        return "no saved file is named"
    path = saved_file(local_path)
    if path is None:
        return f"{local_path}: the file does not exist"
    size = path.stat().st_size
    if size == 0:
        return f"{local_path}: the file is empty"
    stated_size = (row.get("bytes") or "").strip().split(".")[0]
    stated_sum = (row.get("sha256") or "").strip().lower()
    if not stated_sum:
        return f"{local_path}: no checksum was saved"
    if file_checksum(path) == stated_sum and stated_size in ("", str(size)):
        return ""
    if only_line_endings_differ(path, stated_sum):
        return (
            f"{local_path}: differs from the saved copy only by line endings "
            f"({size} bytes here, {stated_size} saved): git rewrote LF as CRLF on checkout"
        )
    if stated_size and stated_size != str(size):
        return f"{local_path}: {size} bytes, the list says {stated_size}"
    return f"{local_path}: the checksum differs from the saved one"


def only_line_endings_differ(path: Path, stated_sum: str) -> bool:
    """True when the file equals the saved copy once CRLF line endings are turned back into LF."""
    crlf, lf = bytes([13, 10]), bytes([10])
    digest = hashlib.sha256(path.read_bytes().replace(crlf, lf)).hexdigest()
    return digest == stated_sum


def check_downloads(path: Path, path_column: str, saved_only: bool = False) -> None:
    header, rows = read_rows(path)
    name = path.name
    if not check(
        f"{name} has the columns {path_column}, bytes and sha256",
        {path_column, "sha256"} <= set(header),
        ", ".join(header),
    ):
        return
    if saved_only:
        rows = [r for r in rows if (r.get(path_column) or "").strip()]
    problems = [p for p in (problem_of(row, path_column) for row in rows) if p]
    check(
        f"{name}: every raw download exists, is not empty and matches its checksum",
        rows and not problems,
        f"{len(rows) - len(problems)} of {len(rows)} match"
        + ("; " + "; ".join(problems[:20]) if problems else ""),
    )


def filled(row: dict, columns: list[str]) -> bool:
    return any((row.get(column) or "").strip() for column in columns)


def tag_of(row: dict, columns: list[str]) -> str:
    for column in columns:
        value = (row.get(column) or "").strip()
        if value:
            return value.split()[0].rstrip(":,;(")
    return ""


def check_table(path: Path) -> None:
    name = path.name
    header, rows = read_rows(path)
    if not check(
        f"{name} has a header and at least one row",
        header and rows,
        f"{len(header)} column(s), {len(rows)} row(s)",
    ):
        return
    if name in EXPECTED:
        missing = [c for c in EXPECTED[name].split(",") if c not in header]
        check(
            f"{name} has its expected columns",
            not missing,
            "all present" if not missing else f"missing {missing}",
        )
    source_columns = [
        c for c in header if c in SOURCE_COLUMNS or c.endswith("_url") or c == "url"
    ]
    without = [i for i, row in enumerate(rows, 2) if not filled(row, source_columns)]
    check(
        f"{name}: every row has a source",
        source_columns and not without,
        "the table has no source column"
        if not source_columns
        else f"{len(rows) - len(without)} of {len(rows)} rows"
        + (f"; none on line(s) {without[:8]}" if without else ""),
    )
    tag_columns = [c for c in header if c in TAG_COLUMNS]
    untagged = [
        i for i, row in enumerate(rows, 2) if tag_of(row, tag_columns) not in TAGS
    ]
    check(
        f"{name}: every row has an evidence tag (V, D, P or A)",
        tag_columns and not untagged,
        "the table has no evidence tag column"
        if not tag_columns
        else f"{len(rows) - len(untagged)} of {len(rows)} rows"
        + (f"; none on line(s) {untagged[:8]}" if untagged else ""),
    )


def main() -> None:
    need(RAW, "the raw downloads folder")
    for name in SOURCE_LISTS:
        check_downloads(need(RAW / name, f"the source list {name}"), "local_path")
    if FETCH_LOG.is_file():
        check_downloads(FETCH_LOG, "saved_as", saved_only=True)
    else:
        print("fetch_log.csv does not exist: no download has gone through fetch yet")
    if moved:
        print(
            f"note: {len(moved)} saved file(s) are listed under the folder as it was named "
            "before the raw downloads moved, and were found in pipeline/evidence/data_raw/"
        )
    need(TABLES, "the evidence tables folder")
    tables = sorted(TABLES.glob("*.csv"))
    check("there are evidence tables", bool(tables), f"{len(tables)} CSV table(s)")
    for name in EXPECTED:
        check(
            f"{name} exists",
            (TABLES / name).is_file(),
            "found" if (TABLES / name).is_file() else "not in the tables folder",
        )
    for path in tables:
        check_table(path)
    finish()


if __name__ == "__main__":
    main()
