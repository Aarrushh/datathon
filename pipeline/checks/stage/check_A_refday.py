"""Gate A check: reference day against GTFS calendar, calendar_dates and the supply file;
recompute trips, km, lines for 18 Nov 2026 and peak buses for 30 Sep 2026."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need
from pipeline.settings import load_settings

import os, zipfile, datetime as dt
import pandas as pd

P = str(Path(__file__).resolve().parents[2])
RAW = os.path.join(P, "evidence", "data_raw")
SETTINGS = load_settings()
GTFS_DATE, SUPPLY_DATE = SETTINGS["GTFS_DATE"], SETTINGS["SUPPLY_DATE"]
zp = need(os.path.join(RAW, "emt_gtfs", "transitemt.zip"))
need(os.path.join(RAW, "emt_supply", "2026busoferta.csv"))
need(os.path.join(RAW, "emt_supply", "2026busoferta.zip"))
zf = zipfile.ZipFile(zp)
rd = lambda n: pd.read_csv(zf.open(n), dtype=str)
cal, cd, trips, routes = (
    rd("calendar.txt"),
    rd("calendar_dates.txt"),
    rd("trips.txt"),
    rd("routes.txt"),
)
freq = rd("frequencies.txt")
print("frequencies rows:", len(freq))


def active(date):
    d = dt.datetime.strptime(date, "%Y%m%d").date()
    wd = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"][
        d.weekday()
    ]
    s = set(
        cal[
            (cal.start_date <= date) & (cal.end_date >= date) & (cal[wd] == "1")
        ].service_id
    )
    ex = cd[cd.date == date]
    s |= set(ex[ex.exception_type == "1"].service_id)
    s -= set(ex[ex.exception_type == "2"].service_id)
    return d.strftime("%A"), s, ex


for date in ["20261117", "20261118"]:
    wd, s, ex = active(date)
    print(date, wd, "services", sorted(s), "exceptions", len(ex))
    t = trips[trips.service_id.isin(s)]
    shapes = pd.read_csv(
        zf.open("shapes.txt"), usecols=["shape_id", "shape_dist_traveled"]
    )
    sl = shapes.groupby("shape_id").shape_dist_traveled.max()
    km = t.shape_id.map(sl).sum() / 1000
    print(
        "   trips",
        len(t),
        "routes",
        t.route_id.nunique(),
        "km(shape length)",
        round(km, 1),
        "trips without shape",
        t.shape_id.map(sl).isna().sum(),
    )
    st = pd.read_csv(
        zf.open("stop_times.txt"), usecols=["trip_id", "shape_dist_traveled"]
    )
    tl = st.groupby("trip_id").shape_dist_traveled.agg(lambda x: x.max() - x.min())
    km_span = t.trip_id.map(tl).sum() / 1000
    print("   km(stop_times span)", round(km_span, 1))
    if date == GTFS_DATE:
        check(
            "the reference date has active services and no calendar exception",
            len(s) > 0 and len(ex) == 0,
            f"{wd}, services {sorted(s)}, {len(ex)} exception(s)",
        )
        check(
            "every trip of the reference date has a shape",
            int(t.shape_id.map(sl).isna().sum()) == 0,
            f"{len(t)} trips on {t.route_id.nunique()} lines",
        )
        check(
            "the two distance methods agree within 0.01 % on the reference date",
            km > 0 and abs(km - km_span) / km < 1e-4,
            f"shape length {km:.1f}, stop-times span {km_span:.1f}",
        )

_c = pd.read_csv(
    os.path.join(RAW, "emt_supply", "2026busoferta.csv"), sep=";", usecols=["FechaSer"]
)
print(
    "2026busoferta.csv (datastore copy): min",
    _c.FechaSer.min(),
    "max",
    _c.FechaSer.max(),
)
with zipfile.ZipFile(os.path.join(RAW, "emt_supply", "2026busoferta.zip")) as z2:
    sup = pd.read_csv(z2.open(z2.namelist()[0]), sep=";", dtype={"Linea": str})
print("zip columns", list(sup.columns))
sup = sup.rename(columns={c: c for c in sup.columns})
dates = pd.to_datetime(sup.FechaSer.str[:10])
sup["FechaSer"] = sup.FechaSer.str[:10]
print(
    "supply 2026 zip: min",
    dates.min().date(),
    "max",
    dates.max().date(),
    "distinct days",
    dates.dt.date.nunique(),
)
full = pd.date_range(dates.min(), dates.max())
print("   missing days:", [d.date() for d in full if d not in set(dates)])
missing_days = [d.date() for d in full if d not in set(dates)]
check("the supply file has no missing day", not missing_days, str(missing_days[:10]))
d30 = sup[sup.FechaSer == "2026-09-30"]
supply_day = sup[sup.FechaSer == SUPPLY_DATE]
check(
    "the supply file holds the supply date of the settings",
    len(supply_day) > 0,
    f"{len(supply_day)} row(s) on {SUPPLY_DATE}",
)
check(
    "the supply date falls on the same weekday as the reference date",
    pd.Timestamp(SUPPLY_DATE).day_name() == pd.Timestamp(GTFS_DATE).day_name(),
    f"{pd.Timestamp(SUPPLY_DATE).day_name()} and {pd.Timestamp(GTFS_DATE).day_name()}",
)
print(
    "30 Sep 2026 weekday",
    dt.date(2026, 9, 30).strftime("%A"),
    "TipoDia",
    d30.TipoDiaMo.unique(),
)
pk = d30.groupby("Linea").NumCCReal.max()
print("   lines", len(pk), "sum of line peaks", pk.sum())
r = routes.set_index("route_id").route_short_name
_, s18, _ = active("20261118")
gl = set(trips[trips.service_id.isin(s18)].route_id)
print("   feed routes on 18 Nov without supply on 30 Sep:", sorted(gl - set(pk.index)))
print("   supply lines not in feed on 18 Nov:", sorted(set(pk.index) - gl))
check(
    "every line of the supply date runs on the reference date",
    not (set(pk.index) - gl),
    f"{len(pk)} supply lines, {len(gl)} lines in the timetable, "
    f"{len(gl - set(pk.index))} timetable line(s) without a supply record",
)
finish()
