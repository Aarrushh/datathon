"""Gate B check: re-derive the 31 Dec 2025 fleet and the 2020-2025 zero-emission history from vehicles.csv."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3] / "pipeline"
v = pd.read_csv(need(ROOT / "evidence/data_raw/fleet/vehicles.csv"), dtype=str)
need(ROOT / "analysis/handoff/fleet_baseline.csv")
need(ROOT / "analysis/handoff/fleet_history.csv")
need(ROOT / "evidence/tables/fleet_published_totals.csv")
history = {}
v = v.apply(lambda s: s.str.strip())
v["d0"] = pd.to_datetime(v.dateIni.str[:10])
v["d1"] = pd.to_datetime(v.dateEnd.str[:10].replace("9999-12-31", "2262-01-01"))
SIZE = {"01": "standard", "02": "articulated"}
FUEL = {"GN": "CNG", "EL": "battery-electric", "H": "hydrogen"}


def snap(date, strict=True):
    d = pd.Timestamp(date)
    s = v[(v.d0 <= d) & ((v.d1 > d) if strict else (v.d1 >= d))]
    return s


for strict in (True, False):
    s = snap("2025-12-31", strict)
    print(
        f"\n31 Dec 2025 rule {'dateIni<=d<dateEnd' if strict else 'dateIni<=d<=dateEnd'}: rows {len(s)}, unique vehicleId {s.vehicleId.nunique()}"
    )
    # vehicles with more than one row on the date (two fuels)
    multi = s[s.vehicleId.duplicated(keep=False)]
    print(
        "ids with >1 row on date:",
        multi.vehicleId.nunique(),
        multi.groupby("vehicleId")
        .fuelType.apply(lambda x: "+".join(sorted(x)))
        .value_counts()
        .to_dict(),
    )
    one = s.sort_values("d0").drop_duplicates("vehicleId", keep="last")
    t = one.assign(
        tech=one.fuelType.map(FUEL).fillna("other:" + one.fuelType),
        size=one.typeCapacity.map(SIZE).fillna("other"),
    )
    print(t.groupby(["tech", "size"]).size().to_string())
    print(
        "total",
        len(one),
        "| ZE (EL+H)",
        int(one.fuelType.isin(["EL", "H"]).sum()),
        "| articulated",
        int((one.typeCapacity == "02").sum()),
    )
    print(
        "articulated by fuel:",
        one[one.typeCapacity == "02"].fuelType.value_counts().to_dict(),
    )

print(
    "\nyear-end history (strict rule, one row per id; a CNG+EL id counted once as its latest row):"
)
for y in range(2020, 2026):
    s = snap(f"{y}-12-31")
    ids = s.groupby("vehicleId").fuelType.apply(set)
    ze_any = ids.apply(lambda f: bool(f & {"EL", "H"})).sum()
    ze_pure = ids.apply(lambda f: f <= {"EL", "H"}).sum()
    history[y] = (int(ids.size), int(ze_pure))
    print(
        y,
        "fleet",
        ids.size,
        "| ZE pure",
        int(ze_pure),
        "| ZE incl. hybrids",
        int(ze_any),
        "| CNG-only",
        int(ids.apply(lambda f: f == {"GN"}).sum()),
    )
fb = pd.read_csv(ROOT / "analysis/handoff/fleet_baseline.csv")
fh = pd.read_csv(ROOT / "analysis/handoff/fleet_history.csv")
print(
    "\nhandoff baseline total",
    fb.n_buses.sum(),
    "| ZE",
    fb[fb.zero_emission].n_buses.sum(),
)
print(
    fh[
        ["year", "fleet_total", "n_bev", "n_h2", "n_cng", "n_articulated", "ze_total"]
    ].to_string(index=False)
)
pub = pd.read_csv(ROOT / "evidence/tables/fleet_published_totals.csv")
print("\npublished totals file columns:", list(pub.columns)[:12], "rows", len(pub))
baseline = (
    snap("2025-12-31").sort_values("d0").drop_duplicates("vehicleId", keep="last")
)
check(
    "fleet on the baseline date, recounted from the register = handoff fleet_baseline",
    len(baseline) == int(fb.n_buses.sum()),
    f"{len(baseline)} recounted, {int(fb.n_buses.sum())} in the handoff table",
)
check(
    "zero-emission buses on the baseline date = handoff fleet_baseline",
    int(baseline.fuelType.isin(["EL", "H"]).sum())
    == int(fb[fb.zero_emission].n_buses.sum()),
    f"{int(baseline.fuelType.isin(['EL', 'H']).sum())} recounted, "
    f"{int(fb[fb.zero_emission].n_buses.sum())} in the handoff table",
)
saved = {int(r.year): (int(r.fleet_total), int(r.ze_total)) for r in fh.itertuples()}
check(
    "year-end fleet and zero-emission history = handoff fleet_history, every year",
    len(history) > 0 and history == saved,
    f"{sum(history.get(y) == saved.get(y) for y in history)} of {len(history)} years equal"
    + (
        "; differ: "
        + str(
            {
                y: (history[y], saved.get(y))
                for y in history
                if history[y] != saved.get(y)
            }
        )
        if history != saved
        else ""
    ),
)
finish()
