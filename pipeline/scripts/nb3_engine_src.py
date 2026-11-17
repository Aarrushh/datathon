# M17 timetable engine: one function for every city. Everything city-specific comes from the
# settings block `cfg`; nothing below names a city.
import zipfile, time
from pathlib import Path
import numpy as np, pandas as pd


def hav_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))


def to_sec(s):
    p = s.str.split(":", expand=True)
    if p.shape[1] < 3:
        return pd.Series(np.nan, index=s.index)
    p = p.iloc[:, :3].apply(pd.to_numeric, errors="coerce")
    return p[0] * 3600 + p[1] * 60 + p[2]


def services_on(cal, cd, date):
    """service_ids running on date (YYYYMMDD): calendar.txt weekday rule, then calendar_dates.txt add (1) / remove (2)."""
    wd = pd.Timestamp(date).day_name().lower()
    act = set()
    if cal is not None and len(cal):
        act = set(
            cal.loc[
                (cal.start_date <= date) & (cal.end_date >= date) & (cal[wd] == "1"),
                "service_id",
            ]
        )
    if cd is not None and len(cd):
        x = cd[cd.date == date]
        act |= set(x.loc[x.exception_type == "1", "service_id"])
        act -= set(x.loc[x.exception_type == "2", "service_id"])
    return act


class Feed:
    """Reads GTFS tables from the zip as text, keeping only the columns asked for."""

    def __init__(self, path):
        self.z = zipfile.ZipFile(path)
        self.names = {Path(n).name: n for n in self.z.namelist()}

    def has(self, name):
        return name in self.names

    def header(self, name):
        with self.z.open(self.names[name]) as f:
            h = f.readline().decode("utf-8-sig").strip()
        return [c.strip().strip('"') for c in h.split(",")]

    def read(self, name, cols=None, chunksize=None):
        if name not in self.names:
            return None
        keep = None if cols is None else [c for c in cols if c in self.header(name)]
        return pd.read_csv(
            self.z.open(self.names[name]),
            dtype=str,
            keep_default_na=False,
            encoding="utf-8-sig",
            usecols=keep,
            chunksize=chunksize,
        )


def timetable_engine(cfg, verbose=True):
    """Bus lines active on cfg['date'] and their scheduled in-service km.
    cfg keys: city, feed (path), date (YYYYMMDD), route_types (list), agency_ids (list or None),
    route_ids (list or None: a fixed perimeter list), trips_file, dist_unit_km (factor that turns
    shape_dist_traveled into km; None if the feed has none), line_col, drop_duplicate_trips, chunk_rows.
    Returns a dict with tables 'lines', 'trips', 'shapes' and the printed filter log 'steps'."""
    t0 = time.time()
    steps = []

    def say(step, value, note=""):
        steps.append({"city": cfg["city"], "step": step, "value": value, "note": note})
        if verbose:
            print(f"  {step:58s} {value:>12}  {note}")

    F = Feed(cfg["feed"])
    print(
        f"[{cfg['city']}] feed {Path(cfg['feed']).name} | date {cfg['date']} ({pd.Timestamp(cfg['date']):%A})"
    )

    # 1. perimeter: route type, operator, fixed route list
    routes = F.read(
        "routes.txt",
        ["route_id", "agency_id", "route_short_name", "route_long_name", "route_type"],
    )
    if "agency_id" not in routes:
        routes["agency_id"] = ""
    say("routes in feed", len(routes))
    r = routes[routes.route_type.isin([str(x) for x in cfg["route_types"]])]
    say(
        "routes with a bus route_type", len(r), f"types {sorted(r.route_type.unique())}"
    )
    if cfg.get("agency_ids"):
        r = r[r.agency_id.isin(cfg["agency_ids"])]
        say(
            "routes of the perimeter operator",
            len(r),
            f"agency_id in {cfg['agency_ids']}",
        )
    if cfg.get("route_ids") is not None:
        missing = len(set(cfg["route_ids"]) - set(r.route_id))
        r = r[r.route_id.isin(cfg["route_ids"])]
        say(
            "routes in the fixed perimeter list",
            len(r),
            f"{missing} listed route_ids not in this feed",
        )
    line_col = cfg.get("line_col", "route_short_name")
    r = r.assign(line=np.where(r[line_col].str.len() > 0, r[line_col], r.route_id))

    # 2. trips of the perimeter (all days) and the services active on the date
    trips = F.read(
        cfg.get("trips_file", "trips.txt"),
        ["route_id", "service_id", "trip_id", "direction_id", "shape_id"],
    )
    for c in ["direction_id", "shape_id"]:
        if c not in trips:
            trips[c] = ""
    trips = trips[trips.route_id.isin(r.route_id)]
    n0 = len(trips)
    trips = trips.drop_duplicates("trip_id")
    say(
        "perimeter trips in feed (all days)",
        f"{len(trips):,}",
        f"{n0 - len(trips)} repeated trip_id dropped",
    )
    cal = F.read("calendar.txt")
    cd = F.read("calendar_dates.txt")
    if cal is not None and len(cal):
        say("calendar.txt validity", f"{cal.start_date.min()}-{cal.end_date.max()}")
    if cd is not None and len(cd):
        say("calendar_dates.txt range", f"{cd.date.min()}-{cd.date.max()}")
    act = services_on(cal, cd, cfg["date"])
    day = trips[trips.service_id.isin(act)].copy()
    say("service_ids active on the date", len(act))
    say(
        "perimeter trips active on the date",
        f"{len(day):,}",
        f"on {day.route_id.nunique()} route_ids",
    )
    assert len(day), "no perimeter trip on the date"
    if F.has("frequencies.txt"):
        fq = F.read("frequencies.txt", ["trip_id"])
        say(
            "day trips that also have a frequencies.txt row",
            int(day.trip_id.isin(fq.trip_id).sum()),
            "not expanded (trips are listed one by one, as in NB1)",
        )

    # 3. stop_times, read in chunks, only the day's trips and the columns needed
    has_sd = (
        "shape_dist_traveled" in F.header("stop_times.txt")
        and cfg.get("dist_unit_km") is not None
    )
    cols = ["trip_id", "stop_sequence", "arrival_time", "departure_time", "stop_id"] + (
        ["shape_dist_traveled"] if has_sd else []
    )
    want = pd.Index(day.trip_id.unique())
    parts, nrows = [], 0
    for ch in F.read(
        "stop_times.txt", cols, chunksize=cfg.get("chunk_rows", 2_000_000)
    ):
        nrows += len(ch)
        parts.append(ch[ch.trip_id.isin(want)])
    st = pd.concat(parts, ignore_index=True)
    del parts
    say("stop_times rows read / kept for the day", f"{nrows:,}", f"kept {len(st):,}")
    st["seq"] = pd.to_numeric(st.stop_sequence, errors="coerce")
    t = st.departure_time.where(st.departure_time != "", st.arrival_time)
    st["sec"] = to_sec(t)
    st["d"] = (
        pd.to_numeric(st.shape_dist_traveled, errors="coerce") * cfg["dist_unit_km"]
        if has_sd
        else np.nan
    )
    stops = F.read("stops.txt", ["stop_id", "stop_lat", "stop_lon"])
    stops = stops.drop_duplicates("stop_id").set_index("stop_id")
    st["lat"] = pd.to_numeric(st.stop_id.map(stops.stop_lat), errors="coerce")
    st["lon"] = pd.to_numeric(st.stop_id.map(stops.stop_lon), errors="coerce")
    st = st.sort_values(["trip_id", "seq"]).reset_index(drop=True)
    same = st.trip_id.eq(st.trip_id.shift())
    st["seg"] = np.where(
        same, hav_km(st.lat.shift(), st.lon.shift(), st.lat, st.lon), 0.0
    )
    st["dd"] = np.where(same, st.d - st.d.shift(), 0.0)
    st["dna"] = st.d.isna().astype(int)
    g = st.groupby("trip_id", sort=False)
    tagg = g.agg(
        n_stops=("seq", "size"),
        start=("sec", "min"),
        end=("sec", "max"),
        first_stop=("stop_id", "first"),
        last_stop=("stop_id", "last"),
        dmin=("d", "min"),
        dmax=("d", "max"),
        stop_km=("seg", "sum"),
        dd_min=("dd", "min"),
        d_na=("dna", "sum"),
    )
    del st, g

    # 4. shapes of the perimeter (chunks): geometry km and the feed's own distance
    sids = pd.Index(trips.shape_id[trips.shape_id != ""].unique())
    shp_geo = pd.Series(dtype=float)
    shp_feed = pd.Series(dtype=float)
    if F.has("shapes.txt") and len(sids):
        scols = [
            "shape_id",
            "shape_pt_lat",
            "shape_pt_lon",
            "shape_pt_sequence",
            "shape_dist_traveled",
        ]
        parts = [
            ch[ch.shape_id.isin(sids)]
            for ch in F.read(
                "shapes.txt", scols, chunksize=cfg.get("chunk_rows", 2_000_000)
            )
        ]
        sh = pd.concat(parts, ignore_index=True)
        del parts
        for c in ["shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"]:
            sh[c] = pd.to_numeric(sh[c], errors="coerce")
        sh = sh.sort_values(["shape_id", "shape_pt_sequence"])
        same = sh.shape_id.eq(sh.shape_id.shift())
        sh["seg"] = np.where(
            same,
            hav_km(
                sh.shape_pt_lat.shift(),
                sh.shape_pt_lon.shift(),
                sh.shape_pt_lat,
                sh.shape_pt_lon,
            ),
            0.0,
        )
        shp_geo = sh.groupby("shape_id").seg.sum()
        if "shape_dist_traveled" in sh and cfg.get("dist_unit_km") is not None:
            shp_feed = (
                pd.to_numeric(sh.shape_dist_traveled, errors="coerce")
                .groupby(sh.shape_id)
                .max()
                * cfg["dist_unit_km"]
            )
        del sh
    say(
        "perimeter shapes with geometry",
        f"{len(shp_geo):,}",
        f"feed distance on {int(shp_feed.notna().sum()):,}",
    )
    if shp_feed.notna().any():
        rat = (shp_feed / shp_geo).replace([np.inf, -np.inf], np.nan).dropna()
        say(
            "shape check: feed distance / geometry (median)",
            f"{rat.median():.4f}",
            "unit check: should be close to 1",
        )

    # 5. trip km: stop_times distance when valid, else shape geometry, else stop-to-stop geometry
    day = day.merge(tagg, left_on="trip_id", right_index=True, how="left")
    shp_ok = shp_feed.notna() & ((shp_feed / shp_geo).between(0.9, 1.1))
    shp_use = shp_feed.where(shp_ok).combine_first(shp_geo)
    day["shape_geo_km"] = day.shape_id.map(shp_geo)
    day["shape_km"] = day.shape_id.map(shp_use)
    day["shape_src"] = np.where(
        day.shape_id.map(shp_ok).fillna(False).astype(bool),
        "shapes shape_dist_traveled",
        "shape geometry",
    )
    day["st_km"] = day.dmax - day.dmin
    ok = day.st_km.gt(0) & day.d_na.eq(0) & day.dd_min.ge(-1e-6)
    ok &= ~(day.shape_geo_km.notna() & (day.st_km > 1.15 * day.shape_geo_km))
    day["km"] = np.where(
        ok, day.st_km, np.where(day.shape_km.gt(0), day.shape_km, day.stop_km)
    )
    day["km_source"] = np.where(
        ok,
        "stop_times shape_dist_traveled",
        np.where(day.shape_km.gt(0), day.shape_src, "stop geometry"),
    )
    for k, v in day.km_source.value_counts().items():
        say(f"trip km source: {k}", f"{v:,}")
    nokm = day.km.isna() | day.km.le(0)
    say("trips with no usable distance (excluded)", int(nokm.sum()))
    day = day[~nokm]

    # 6. no trip counted twice: same route, direction, end stops and times = one trip
    key = [
        "route_id",
        "direction_id",
        "first_stop",
        "last_stop",
        "start",
        "end",
        "n_stops",
    ]
    dup = day.duplicated(key)
    say(
        "duplicate trips (same route, ends and times)",
        int(dup.sum()),
        "dropped" if cfg.get("drop_duplicate_trips", True) else "kept",
    )
    if cfg.get("drop_duplicate_trips", True):
        day = day[~dup]

    day = day.merge(r[["route_id", "line", "route_type"]], on="route_id", how="left")
    lines = (
        day.groupby("line")
        .agg(
            route_ids=("route_id", lambda s: "|".join(sorted(set(s)))),
            trips=("trip_id", "size"),
            km=("km", "sum"),
            first_dep_h=("start", "min"),
            last_arr_h=("end", "max"),
        )
        .reset_index()
    )
    lines["first_dep_h"] = (lines.first_dep_h / 3600).round(2)
    lines["last_arr_h"] = (lines.last_arr_h / 3600).round(2)
    lines["km"] = lines.km.round(2)
    shape_km = (day.groupby("shape_id").km.mean()).combine_first(shp_use)
    say(
        "bus lines with >=1 trip (distinct public codes)",
        len(lines),
        f"{day.route_id.nunique()} route_ids",
    )
    say("trips counted", f"{len(day):,}")
    say("scheduled in-service km", f"{day.km.sum():,.1f}")
    say(
        "cross-check: same trips with stop-to-stop geometry km",
        f"{day.stop_km.sum():,.1f}",
        f"ratio {day.km.sum() / day.stop_km.sum():.3f}",
    )
    say("run time (s)", f"{time.time() - t0:.0f}")
    return {
        "cfg": cfg,
        "lines": lines,
        "trips": day,
        "shape_km": shape_km,
        "all_trips": trips,
        "cal": cal,
        "cd": cd,
        "steps": pd.DataFrame(steps),
    }


def week_km(res, dates):
    """Supplementary: km on each date with the same perimeter, each trip valued at its shape's in-service km
    from the reference day (shape geometry when the shape did not run that day)."""
    tr = res["all_trips"]
    out = {}
    for d in dates:
        a = services_on(res["cal"], res["cd"], d)
        x = tr[tr.service_id.isin(a)]
        out[d] = float(x.shape_id.map(res["shape_km"]).sum())
    return pd.Series(out, name="km")
