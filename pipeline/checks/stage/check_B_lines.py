"""Gate B check: recompute line coverage, daily_km, peak_buses, formulas and Rule 2 from raw files.
Independent code (does not import the builder). Reads only pipeline/evidence/data_raw and pipeline/analysis/handoff."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import io, json, zipfile
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3] / "pipeline"
RAW, HO = ROOT / "evidence/data_raw", ROOT / "analysis" / "handoff"
DATE, SUPPLY = "20261118", "2026-09-30"
z = zipfile.ZipFile(need(RAW / "emt_gtfs/transitemt.zip"))
need(RAW / "emt_supply/2026busoferta.zip")
need(HO / "lines_core.csv")
need(HO / "params.json")
rd = lambda n, **k: pd.read_csv(z.open(n), dtype=str, **k)
cal, cd, trips, routes = (
    rd("calendar.txt"),
    rd("calendar_dates.txt"),
    rd("trips.txt"),
    rd("routes.txt"),
)
# --- active services on the reference date (own implementation) ---
wd = pd.Timestamp(DATE).day_name().lower()
act = set(
    cal[(cal.start_date <= DATE) & (cal.end_date >= DATE) & (cal[wd] == "1")].service_id
)
x = cd[cd.date == DATE]
act |= set(x[x.exception_type == "1"].service_id)
act -= set(x[x.exception_type == "2"].service_id)
print("active services on", DATE, sorted(act))
day = trips[trips.service_id.isin(act)].copy()
print(
    "reference-day trips",
    len(day),
    "| routes with >=1 trip",
    day.route_id.nunique(),
    "| routes in routes.txt",
    len(routes),
)

core = pd.read_csv(HO / "lines_core.csv", dtype={"route_id": str, "line_id": str})
print(
    "lines_core rows",
    len(core),
    "unique route_id",
    core.route_id.nunique(),
    "unique line_id",
    core.line_id.nunique(),
)
feed_routes = set(day.route_id)
print("in feed not in core:", sorted(feed_routes - set(core.route_id)))
print("in core not in feed:", sorted(set(core.route_id) - feed_routes))
# line_id equals route_short_name
rs = routes.set_index("route_id").route_short_name
mism = core[core.line_id != core.route_id.map(rs)]
print(
    "line_id != route_short_name:",
    len(mism),
    mism[["route_id", "line_id"]].head().values.tolist(),
)

# --- km per trip, method A: shapes.txt max shape_dist_traveled (m); method B: stop_times max-min ---
sh = rd("shapes.txt", usecols=["shape_id", "shape_dist_traveled"])
shape_km = pd.to_numeric(sh.shape_dist_traveled).groupby(sh.shape_id).max() / 1000
day["km_shape"] = day.shape_id.map(shape_km)
st = pd.read_csv(
    z.open("stop_times.txt"),
    usecols=["trip_id", "shape_dist_traveled"],
    dtype={"trip_id": str},
)
st = st[st.trip_id.isin(set(day.trip_id))]
g = st.groupby("trip_id").shape_dist_traveled
day["km_st"] = day.trip_id.map((g.max() - g.min()) / 1000)
print(
    "trips without stop_times km",
    int(day.km_st.isna().sum()),
    "| without shape km",
    int(day.km_shape.isna().sum()),
)
print(
    "trip-level |km_st - km_shape| > 0.1 km:",
    int(((day.km_st - day.km_shape).abs() > 0.1).sum()),
)
by = day.groupby("route_id").agg(
    trips=("trip_id", "size"),
    km_st=("km_st", "sum"),
    km_shape=("km_shape", "sum"),
    blocks=("block_id", "nunique"),
)
# frequencies sanity: are departures already enumerated?
fq = rd("frequencies.txt")
print(
    "frequencies rows",
    len(fq),
    "| trip_ids in frequencies also in trips.txt:",
    fq.trip_id.isin(trips.trip_id).mean().round(3),
)

# --- supply peak ---
zs = zipfile.ZipFile(RAW / "emt_supply/2026busoferta.zip")
sup = pd.read_csv(zs.open(zs.namelist()[0]), sep=";", dtype=str)
sup["n"] = pd.to_numeric(sup.NumCCReal, errors="coerce")
print(
    "supply dates",
    sup.FechaSer.min(),
    "->",
    sup.FechaSer.max(),
    "| has",
    DATE[:4] + "-11-18",
    (sup.FechaSer == "2026-11-18").any(),
)
s = sup[sup.FechaSer == SUPPLY]
print(
    "supply rows on",
    SUPPLY,
    len(s),
    "| day types",
    s.TipoDiaMo.unique().tolist(),
    "| dup keys",
    int(s.duplicated(["Linea", "CodFranja"]).sum()),
)
pk = s.groupby("Linea").n.max()
pk_sum = s.groupby("Linea").n.sum()
print(
    "supply lines on date",
    len(pk),
    "| supply lines not in feed:",
    sorted(set(pk.index) - feed_routes)[:20],
)

C = (
    core.set_index("route_id")
    .join(by)
    .join(pk.rename("peak_sup"))
    .join(pk_sum.rename("sum_sup"))
)
C["d_km_st"] = C.daily_km - C.km_st
C["d_km_shape"] = C.daily_km - C.km_shape
C["d_peak"] = C.peak_buses - C.peak_sup
print("\n=== network totals ===")
print(
    "daily_km core",
    round(C.daily_km.sum(), 1),
    "| mine stop_times",
    round(C.km_st.sum(), 1),
    "| mine shapes",
    round(C.km_shape.sum(), 1),
)
print(
    "max |daily_km - mine_st|",
    round(C.d_km_st.abs().max(), 3),
    "| lines > 0.1 km off:",
    int((C.d_km_st.abs() > 0.1).sum()),
)
print(
    "max |daily_km - mine_shape|",
    round(C.d_km_shape.abs().max(), 3),
    "| lines >1% off:",
    int((C.d_km_shape.abs() / C.km_shape > 0.01).sum()),
)
print(
    "peak_buses core sum",
    int(C.peak_buses.sum()),
    "| supply max sum (232 lines)",
    int(C.peak_sup.sum()),
)
print(
    "lines with supply where peak != max:",
    int((C.peak_sup.notna() & (C.d_peak != 0)).sum()),
)
print(
    "lines with supply where peak == sum of bands (and sum != max):",
    int(
        (
            C.peak_sup.notna() & (C.peak_buses == C.sum_sup) & (C.sum_sup != C.peak_sup)
        ).sum()
    ),
)
nos = C[C.peak_sup.isna()]
print(
    "lines with no supply record:",
    nos.line_id.tolist(),
    "| peak",
    nos.peak_buses.tolist(),
    "| peak_source",
    nos.peak_source.tolist(),
)
print("peak_source tags:", C.peak_source.str[:2].value_counts().to_dict())
print("trips count == n trips feed (all lines)?", "n/a in core")
print(
    "n_duties == distinct blocks per route:",
    int((C.n_duties != C.blocks).sum()),
    "mismatches",
)

# --- ten lines ---
lt = C.line_type
pick = {
    "night": C[lt == "night"].index[0],
    "airport": C[lt == "airport"].index[0],
    "university": C[lt == "university"].index[0],
    "longest_daily_km": C.daily_km.idxmax(),
    "shortest_daily_km": C.daily_km.idxmin(),
    "line_27": C.index[C.line_id == "27"][0],
    "line_34": C.index[C.line_id == "34"][0],
    "line_C1": C.index[C.line_id == "C1"][0],
    "no_supply_SE730": C.index[C.line_id == "SE730"][0],
    "max_km_per_bus": C.km_per_bus_day.idxmax(),
}
cols = [
    "line_id",
    "line_type",
    "daily_km",
    "km_st",
    "km_shape",
    "peak_buses",
    "peak_sup",
    "sum_sup",
    "km_per_bus_day",
    "bus_type",
    "charging_strategy",
]
T = C.loc[list(pick.values()), cols].copy()
T.insert(0, "why", list(pick.keys()))
print("\n=== ten lines ===\n", T.round(2).to_string())
T.to_csv(ROOT / "checks/verdicts/reports/check_B_ten_lines.csv")

# --- formulas ---
P = json.loads((HO / "params.json").read_text(encoding="utf-8"))
EF, CF = P["RESOLVED"]["ELEC_TCO2_PER_MWH"], P["RESOLVED"]["CNG_KGCO2_PER_KG"]
kwh = C.bus_type.map({"Standard": 1.30, "Articulated": 1.85})
cng = C.bus_type.map({"Standard": 0.45, "Articulated": 0.65})
rng = C.bus_type.map({"Standard": 300, "Articulated": 240})
kpb = C.daily_km / C.peak_buses
e = kpb * kwh
co2 = C.daily_km * 365 * (cng * CF / 1000 - kwh / 0.90 * EF / 1000)
print("\n=== formulas ===")
print("bus_type values", C.bus_type.value_counts(dropna=False).to_dict())
print("max |km_per_bus_day diff|", round((C.km_per_bus_day - kpb).abs().max(), 4))
print("max |energy diff|", round((C.energy_kwh_bus_day - e).abs().max(), 4))
print(
    "max |co2 diff| t",
    round((C.co2_avoided_t_year - co2).abs().max(), 4),
    "| sum core",
    round(C.co2_avoided_t_year.sum(), 1),
    "| mine",
    round(co2.sum(), 1),
)
cng_t = (C.daily_km * 365 * cng * CF / 1000).sum()
el_t = (C.daily_km * 365 * kwh / 0.9 * EF / 1000).sum()
print("network CNG t", round(cng_t), "| elec t", round(el_t))
dep = kpb <= rng
print(
    "Rule 2: Depot iff kpb<=range: violations",
    int(((C.charging_strategy == "Depot") != dep).sum()),
    "| strategies",
    C.charging_strategy.value_counts().to_dict(),
)
print(
    "lines over range:",
    C.loc[~dep, ["line_id", "bus_type", "km_per_bus_day", "charging_strategy"]]
    .round(1)
    .values.tolist(),
)
print(
    "peak_buses integer:",
    bool((C.peak_buses == C.peak_buses.round()).all()),
    "| min",
    C.peak_buses.min(),
)
# --- articulated ---
art = C[C.bus_type == "Articulated"]
print(
    "\n=== bus size ===\narticulated lines",
    art.line_id.tolist(),
    "peak sum",
    int(art.peak_buses.sum()),
    "| evidence",
    art.bus_type_evidence.str[:60].tolist(),
)
print(
    "bus_type_evidence class prefix counts:",
    C.bus_type_evidence.str.extract(r"^\s*([VDPA])\b")[0]
    .value_counts(dropna=False)
    .to_dict(),
)
# --- empty values in File 2 columns ---
f2 = [
    "line_id",
    "daily_km",
    "peak_buses",
    "km_per_bus_day",
    "bus_type",
    "energy_kwh_bus_day",
    "charging_strategy",
    "co2_avoided_t_year",
]
print(
    "\nempty values in File-2 columns:",
    {
        c: int(core[c].isna().sum() + (core[c].astype(str).str.strip() == "").sum())
        for c in f2
    },
)
print(
    "ze_at_baseline counts:", core.ze_at_baseline.value_counts(dropna=False).to_dict()
)
print("line_type counts:", core.line_type.value_counts().to_dict())
C.to_csv(ROOT / "checks/verdicts/reports/check_B_lines_recompute.csv")
empty_cells = {
    c: int(core[c].isna().sum() + (core[c].astype(str).str.strip() == "").sum())
    for c in f2
}
check(
    "lines_core holds exactly the lines that run on the reference date",
    not (feed_routes - set(core.route_id)) and not (set(core.route_id) - feed_routes),
    f"{len(feed_routes)} in the feed, {len(core)} in lines_core",
)
check(
    "line_id = the public line code of the feed", len(mism) == 0, f"{len(mism)} differ"
)
check(
    "daily_km = km recomputed from the feed (within 0.1 km per line)",
    int((C.d_km_st.abs() > 0.1).sum()) == 0 and bool(C.km_st.notna().all()),
    f"largest gap {float(C.d_km_st.abs().max()):.3f} km",
)
check(
    "peak_buses = the highest supply figure of the supply date, where a supply record exists",
    int((C.peak_sup.notna() & (C.d_peak != 0)).sum()) == 0,
    f"{int(C.peak_sup.notna().sum())} lines with a supply record",
)
check(
    "n_duties = distinct duties of the line in the feed",
    int((C.n_duties != C.blocks).sum()) == 0,
    f"{int((C.n_duties != C.blocks).sum())} differ",
)
check(
    "km_per_bus_day and energy_kwh_bus_day follow the brief's formulas (within 0.01)",
    float((C.km_per_bus_day - kpb).abs().max()) < 0.01
    and float((C.energy_kwh_bus_day - e).abs().max()) < 0.01,
    f"largest gaps {float((C.km_per_bus_day - kpb).abs().max()):.4f} and "
    f"{float((C.energy_kwh_bus_day - e).abs().max()):.4f}",
)
check(
    "co2_avoided_t_year follows the brief's formula (within 0.01 t per line)",
    float((C.co2_avoided_t_year - co2).abs().max()) < 0.01,
    f"largest gap {float((C.co2_avoided_t_year - co2).abs().max()):.4f} t",
)
check(
    "Rule 2: charging_strategy is Depot exactly when the line is within the bus's reach",
    int(((C.charging_strategy == "Depot") != dep).sum()) == 0,
    f"{int(((C.charging_strategy == 'Depot') != dep).sum())} line(s) break the rule",
)
check(
    "peak_buses is a whole number of at least 1 on every line",
    bool((C.peak_buses == C.peak_buses.round()).all()) and C.peak_buses.min() >= 1,
    f"lowest {C.peak_buses.min()}",
)
check(
    "no empty value in the File_2 columns of lines_core",
    sum(empty_cells.values()) == 0,
    str(empty_cells),
)
finish()
