"""Proof V-11: the solar study table exists and gives, for each depot, the daytime solar energy, the
night charging need and the share covered, each with a source or an evidence tag.

    python pipeline/checks/check_solar.py

Inputs:
    pipeline/analysis/files/File_3.csv   the depots and their night_energy_mwh
Table looked for in pipeline/analysis/handoff/:
    SOLAR   solar_study.csv   saved by NB2a (task T-018): one row per depot, with the columns
            (NB2a's names) depot_name, daytime_solar_energy_mwh (the solar energy of one day),
            night_charging_need_mwh (the night need), share_covered (the share covered, 0 to 1,
            read here as a percentage)
            and, for each of the three values, either its own <value>_source or <value>_tag
            column, or the row's source or evidence_tag column; <value> is daytime_solar_energy,
            night_charging_need and share_covered

What it checks, worked out here:
    every File_3 depot has exactly one row
    night_charging_need_mwh is the depot's File_3 night_energy_mwh, as battery energy, or that divided by
    the grid efficiency (settings GRID_EFF), as grid energy (within MWH_ROUNDING)
    share covered (%) = 100 x daytime_solar_energy_mwh / night_charging_need_mwh, capped at 100 or not
    (within PCT_ROUNDING)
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
SOLAR_DAY, NIGHT_NEED, SHARE = (
    "daytime_solar_energy_mwh",
    "night_charging_need_mwh",
    "share_covered",
)
VALUES = [SOLAR_DAY, NIGHT_NEED, SHARE]
# the name of each value's own source or tag column, before _source or _tag
SOURCE_OF = {
    SOLAR_DAY: "daytime_solar_energy",
    NIGHT_NEED: "night_charging_need",
    SHARE: "share_covered",
}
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
    sources = [row.get(f"{SOURCE_OF[value]}_source"), row.get("source")]
    tags = [row.get(f"{SOURCE_OF[value]}_tag"), row.get("evidence_tag")]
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
        share = (
            None if share is None else FULL_PCT * share
        )  # the table gives a share, 0 to 1
        battery = num(f3.get(depot, {}).get("night_energy_mwh"))
        options = [] if battery is None else [battery, battery / SETTINGS["GRID_EFF"]]
        check(
            f"{depot}: the night charging need is the File_3 night energy",
            needed is not None
            and any(abs(needed - o) <= MWH_ROUNDING for o in options),
            f"table {r[NIGHT_NEED]}, File_3 {battery}",
        )
        ratio = None if solar is None or not needed else FULL_PCT * solar / needed
        check(
            f"{depot}: share covered = solar energy / night need",
            share is not None
            and ratio is not None
            and min(abs(share - ratio), abs(share - min(ratio, FULL_PCT)))
            <= PCT_ROUNDING,
            f"table {share if share is None else round(share, 1)} %, recomputed {ratio if ratio is None else round(ratio, 1)} %",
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
