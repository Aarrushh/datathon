"""Gate A check: reference day against GTFS calendar, calendar_dates and the supply file;
recompute trips, km, lines for 18 Nov 2026 and peak buses for 30 Sep 2026."""

import os, zipfile, datetime as dt
import pandas as pd

P = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(P, "evidence", "data_raw")
zp = os.path.join(RAW, "emt_gtfs", "transitemt.zip")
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
    print("   km(stop_times span)", round(t.trip_id.map(tl).sum() / 1000, 1))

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
d30 = sup[sup.FechaSer == "2026-09-30"]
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
