"""Gate B check: rebuild vehicle duties (GTFS blocks) from the raw feed and recompute the duty-level H1 numbers."""

import zipfile
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2] / "pipeline"
z = zipfile.ZipFile(ROOT / "evidence/data_raw/emt_gtfs/transitemt.zip")
rd = lambda n, **k: pd.read_csv(z.open(n), dtype=str, **k)
DATE = "20261118"
cal, cd, trips = rd("calendar.txt"), rd("calendar_dates.txt"), rd("trips.txt")
act = set(
    cal[
        (cal.start_date <= DATE) & (cal.end_date >= DATE) & (cal.wednesday == "1")
    ].service_id
)
x = cd[cd.date == DATE]
act |= set(x[x.exception_type == "1"].service_id)
act -= set(x[x.exception_type == "2"].service_id)
day = trips[trips.service_id.isin(act)].copy()
st = pd.read_csv(
    z.open("stop_times.txt"),
    usecols=["trip_id", "arrival_time", "shape_dist_traveled"],
    dtype={"trip_id": str, "arrival_time": str},
)
st = st[st.trip_id.isin(set(day.trip_id))]
hms = st.arrival_time.str.split(":", expand=True).astype(int)
st["sec"] = hms[0] * 3600 + hms[1] * 60 + hms[2]
g = st.groupby("trip_id")
day = day.join(
    pd.DataFrame(
        {
            "km": (g.shape_dist_traveled.max() - g.shape_dist_traveled.min()) / 1000,
            "t0": g.sec.min(),
            "t1": g.sec.max(),
        }
    ),
    on="trip_id",
)
print(
    "blocks shared by more than one route:",
    int((day.groupby("block_id").route_id.nunique() > 1).sum()),
)
print("trips without block_id:", int(day.block_id.isna().sum()))
B = (
    day.groupby(["route_id", "block_id"])
    .agg(km=("km", "sum"), n=("trip_id", "size"), t0=("t0", "min"), t1=("t1", "max"))
    .reset_index()
)
print(
    "duties",
    len(B),
    "| km sum",
    round(B.km.sum(), 1),
    "| mean",
    round(B.km.mean(), 1),
    "| max",
    round(B.km.max(), 1),
)
core = pd.read_csv(
    ROOT / "analysis/handoff/lines_core.csv", dtype={"route_id": str, "line_id": str}
).set_index("route_id")
B["line_id"] = B.route_id.map(core.line_id)
B["bus_type"] = B.route_id.map(core.bus_type)
B["range"] = B.bus_type.map({"Standard": 300, "Articulated": 240})
B["over"] = B.km > B.range
print(
    "duties within range of their line's bus:",
    int((~B.over).sum()),
    "of",
    len(B),
    f"({(~B.over).mean():.1%})",
)
lines_all_ok = B.groupby("route_id").over.sum().eq(0)
print(
    "lines with every duty within range:",
    int(lines_all_ok.sum()),
    "of",
    len(lines_all_ok),
)
bad = (
    B[B.over]
    .groupby("line_id")
    .agg(n_over=("over", "size"), max_km=("km", "max"))
    .sort_values("max_km", ascending=False)
)
print("lines with a duty over range:", len(bad))
print(bad.round(1).to_string())
avg_ok = core.charging_strategy.eq("Depot")
pass_avg_fail_duty = sorted(set(core[avg_ok].line_id) & set(bad.index))
print(
    "pass average screen but have duty over range:",
    len(pass_avg_fail_duty),
    pass_avg_fail_duty,
)
# compare with handoff duties.csv
du = pd.read_csv(ROOT / "analysis/handoff/duties.csv", dtype={"line_id": str})
print(
    "handoff duties rows",
    len(du),
    "| km sum",
    round(du.km.sum(), 1),
    "| over 300",
    int((du.km > 300).sum()),
)
mine = B.set_index("block_id").km.sort_index()
theirs = du.set_index("duty_id").km.sort_index()
common = mine.index.intersection(theirs.index)
print(
    "duty ids matched",
    len(common),
    "| max |km diff|",
    round((mine[common] - theirs[common]).abs().max(), 3)
    if len(common)
    else "id scheme differs",
)
# core duty columns
cm = B.groupby("route_id").km.agg(["mean", "max", "size"])
print(
    "core duty_km_max diff max",
    round((core.duty_km_max - cm["max"]).abs().max(), 3),
    "| duty_km_mean diff max",
    round((core.duty_km_mean - cm["mean"]).abs().max(), 3),
    "| n_duties diff",
    int((core.n_duties - cm["size"]).abs().sum()),
)
# span: blocks crossing midnight (after 24:00) and gaps between consecutive trips in a block
day = day.sort_values(["block_id", "t0"])
gap = day.groupby("block_id").t0.shift(-1) - day.t1
print(
    "gap between consecutive trips in a block (s): median",
    gap.median(),
    "| share 5-60 min",
    round(((gap >= 300) & (gap <= 3600)).mean(), 5),
    "| n gaps",
    int(gap.notna().sum()),
)
print("duties ending after 24:00:", int((B.t1 > 86400).sum()))
# empty-run sensitivity: how many duties go over range if each duty adds X km of depot running
for dh in [10, 20, 30]:
    o = (B.km + dh) > B.range
    print(
        f"add {dh} km depot running per duty: duties over range {int(o.sum())} ({o.mean():.1%}), lines affected {B[o].route_id.nunique()}"
    )
