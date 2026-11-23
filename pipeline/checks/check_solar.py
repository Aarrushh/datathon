"""Proof V-11: the solar study table exists and gives, for each depot, the daytime solar energy, the
night charging need and the share covered, each with a source or an evidence tag.

    python pipeline/checks/check_solar.py

Inputs:
    pipeline/analysis/files/File_3.csv   the depots and their night_energy_mwh
Table looked for in pipeline/analysis/handoff/ (name pattern):
    SOLAR   solar_study.csv   saved by NB2a (task T-018): one row per depot, with the columns
            depot_name
            daytime_solar_energy_mwh   the daytime solar energy (MWh a day)
            night_charging_need_mwh    the night charging need (MWh a night)
            share_covered              the share covered, from 0 to 1 (read here as a percentage)
            and, for each of the three values, its evidence tag (V, D, P or A) in the column
            <name>_class and its source in the column <name>_source (VALUES below), or the row's
            source or evidence_tag column

What it checks, worked out here:
    every File_3 depot has exactly one row
    night_charging_need_mwh is the depot's File_3 night_energy_mwh, as battery energy, or that
    divided by the grid efficiency (settings GRID_EFF), as grid energy (within MWH_ROUNDING)
    100 x share_covered = 100 x daytime_solar_energy_mwh x storage efficiency /
    night_charging_need_mwh, capped at 100 or not (within PCT_ROUNDING). The share covered is the
    solar energy that reaches the night window through storage (decision D-043, Q-153 option 2);
    the storage efficiency is read from the settings (SOLAR_STORAGE_EFF), never from the table
    being checked
    every value has a source or an evidence tag (V, D, P or A)

The script only reads.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need, need_match
from pipeline.settings import load_settings

SETTINGS = load_settings()
FILE_3 = ROOT / "pipeline" / "analysis" / "files" / "File_3.csv"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"
SOLAR = ("solar_study.csv",)
SOLAR_DAY = "daytime_solar_energy_mwh"
NIGHT_NEED = "night_charging_need_mwh"
SHARE = "share_covered"
# value column: (its source column, its evidence tag column)
VALUES = {
    SOLAR_DAY: ("daytime_solar_energy_source", "daytime_solar_energy_class"),
    NIGHT_NEED: ("night_charging_need_source", "night_charging_need_class"),
    SHARE: ("share_covered_source", "share_covered_class"),
}
STORAGE_EFF = SETTINGS["SOLAR_STORAGE_EFF"]
TAGS = {"V", "D", "P", "A"}
MWH_ROUNDING = 0.01
PCT_ROUNDING = 0.1
FULL_PCT = 100.0


def read_rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def num(text: str) -> float | None:
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def backed(row: dict, value: str) -> bool:
    """True when the value has a source or an evidence tag V, D, P or A."""
    source_column, tag_column = VALUES[value]
    sources = [row.get(source_column), row.get("source")]
    tags = [row.get(tag_column), row.get("evidence_tag")]
    return any((s or "").strip() for s in sources) or any(
        (t or "").strip() in TAGS for t in tags
    )


def main() -> None:
    f3 = {r["depot_name"]: r for r in read_rows(need(FILE_3, "File_3"))}
    rows = read_rows(need_match(HANDOFF, SOLAR, "the solar study table (task T-018)"))
    missing = [c for c in ["depot_name", *VALUES] if rows and c not in rows[0]]
    if not check(
        "the solar table has its columns", rows and not missing, f"missing {missing}"
    ):
        finish()
    names = [r["depot_name"].strip() for r in rows]
    check(
        "one row for every File_3 depot",
        sorted(names) == sorted(f3),
        f"{len(set(names) & set(f3))} of {len(f3)} depots; extra {sorted(set(names) - set(f3))}",
    )
    for r in rows:
        depot = r["depot_name"].strip()
        solar, needed, share = (num(r[v]) for v in VALUES)
        share = None if share is None else FULL_PCT * share
        battery = num(f3.get(depot, {}).get("night_energy_mwh"))
        options = [] if battery is None else [battery, battery / SETTINGS["GRID_EFF"]]
        check(
            f"{depot}: the night charging need is the File_3 night energy",
            needed is not None
            and any(abs(needed - o) <= MWH_ROUNDING for o in options),
            f"table {r[NIGHT_NEED]}, File_3 {battery}",
        )
        ratio = (
            None
            if solar is None or not needed
            else FULL_PCT * solar * STORAGE_EFF / needed
        )
        check(
            f"{depot}: share covered = solar energy x storage efficiency / night need",
            share is not None
            and ratio is not None
            and min(abs(share - ratio), abs(share - min(ratio, FULL_PCT)))
            <= PCT_ROUNDING,
            f"table {share if share is None else round(share, 2)} %, recomputed "
            f"{ratio if ratio is None else round(ratio, 2)} % "
            f"(storage efficiency {STORAGE_EFF} from the settings)",
        )
        bare = [v for v in VALUES if not backed(r, v)]
        check(
            f"{depot}: every value has a source or an evidence tag",
            not bare,
            f"no source or tag: {bare}",
        )
    finish()


if __name__ == "__main__":
    main()
