"""Gate D: independent recompute of the Helsinki perimeter and line km on 2026-11-18.
Reads the frozen HSL feed (data only, nothing executed from it)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import zipfile, io
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
Z = ROOT / "evidence/data_raw/peers/helsinki/hsl.zip"
DATE = "20261118"
WD = "wednesday"
need(Z, "the saved Helsinki timetable feed")
zf = zipfile.ZipFile(Z)
names = zf.namelist()
print("files:", names)


def rd(n, **kw):
    with zf.open(n) as f:
        return pd.read_csv(f, dtype=str, **kw)


agency = rd("agency.txt")
print("agencies:", agency[["agency_id", "agency_name"]].values.tolist()[:10])
routes = rd("routes.txt")
routes["route_type"] = routes.route_type.astype(int)
print(
    "route_type counts (all routes):",
    routes.route_type.value_counts().sort_index().to_dict(),
)
cal = rd("calendar.txt") if "calendar.txt" in names else pd.DataFrame()
cd = rd("calendar_dates.txt") if "calendar_dates.txt" in names else pd.DataFrame()
act = set()
if len(cal):
    m = (cal.start_date <= DATE) & (cal.end_date >= DATE) & (cal[WD] == "1")
    act = set(cal.loc[m, "service_id"])
if len(cd):
    d = cd[cd.date == DATE]
    act |= set(d.loc[d.exception_type == "1", "service_id"])
    act -= set(d.loc[d.exception_type == "2", "service_id"])
trips = rd("trips.txt")
trips = trips[trips.service_id.isin(act)].merge(
    routes[["route_id", "route_short_name", "route_type"]], on="route_id"
)
print(
    "active trips by route_type:",
    trips.route_type.value_counts().sort_index().to_dict(),
)
bus = trips[
    (trips.route_type >= 700) & (trips.route_type < 800) | (trips.route_type == 3)
]
print(
    "bus trips:",
    len(bus),
    "distinct route_short_name:",
    bus.route_short_name.nunique(),
    "frequencies.txt present:",
    "frequencies.txt" in names,
)
ids = set(bus.trip_id)
parts = []
with zf.open("stop_times.txt") as f:
    for ch in pd.read_csv(
        f,
        dtype={"trip_id": str},
        usecols=["trip_id", "shape_dist_traveled"],
        chunksize=3_000_000,
    ):
        ch = ch[ch.trip_id.isin(ids)]
        parts.append(ch.groupby("trip_id").shape_dist_traveled.agg(["min", "max"]))
st = pd.concat(parts).groupby(level=0).agg({"min": "min", "max": "max"})
st["km"] = st["max"] - st["min"]
bus = bus.merge(st[["km"]], left_on="trip_id", right_index=True, how="left")
print(
    "trips without km:",
    bus.km.isna().sum(),
    " dup trip_id:",
    bus.trip_id.duplicated().sum(),
)
mine = (
    bus.groupby("route_short_name")
    .agg(trips=("trip_id", "size"), km=("km", "sum"))
    .reset_index()
)
print(f"MY TOTAL: lines {len(mine)} trips {mine.trips.sum()} km {mine.km.sum():,.2f}")
theirs = pd.read_csv(
    need(ROOT / "analysis/handoff/peer_run_helsinki.csv"), dtype={0: str}
)
print("their columns:", list(theirs.columns))
lc = theirs.columns[0]
cmp_ = mine.merge(
    theirs,
    left_on="route_short_name",
    right_on=lc,
    how="outer",
    suffixes=("_me", "_nb3"),
    indicator=True,
)
print(cmp_._merge.value_counts().to_dict())
kmcol = [c for c in theirs.columns if "km" in c][0]
trc = [c for c in theirs.columns if "trip" in c][0]
cmp_["dkm"] = cmp_["km_me"] - cmp_["km_nb3"]
cmp_["dtrips"] = cmp_["trips_me"] - cmp_["trips_nb3"]
print("max abs trip gap per line:", cmp_.dtrips.abs().max())
print("max abs km gap per line:", cmp_.dkm.abs().max())
sample = cmp_.sample(10, random_state=4)
print(sample.to_string())
report_path = need(ROOT / "checks/verdicts/reports") / "check_D_helsinki_lines.csv"
cmp_.to_csv(report_path, index=False)
both = cmp_._merge.value_counts().to_dict()
check(
    "the recount and NB3 hold the same Helsinki lines",
    both.get("left_only", 0) == 0 and both.get("right_only", 0) == 0 and len(cmp_) > 0,
    str(both),
)
check(
    "trips per Helsinki line match NB3",
    cmp_.dtrips.abs().max() == 0,
    f"largest gap {cmp_.dtrips.abs().max()} trip(s)",
)
check(
    "km per Helsinki line match NB3 within 0.01 km",
    cmp_.dkm.abs().max() < 0.01,
    f"largest gap {cmp_.dkm.abs().max():.4f} km",
)
finish()
