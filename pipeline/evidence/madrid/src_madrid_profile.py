"""src-madrid: profile the Madrid raw data (L0). Read-only on data_raw.

Run from the project root:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/madrid/src_madrid_profile.py [section ...]
Sections: gtfs supply calendar lines ridership fleet   (default: all)
Writes pipeline/evidence/tables/data_profile_facts.json (merged across runs) and prints the facts.
Downloads are untrusted data: files are parsed as CSV/JSON text only, nothing is executed.
Code is written to run on pandas 2 and pandas 3.
"""

import io
import json
import os
import sys
import zipfile

import numpy as np
import pandas as pd

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
RAW = os.path.join(ROOT, "pipeline", "evidence", "data_raw")
OUT = os.path.join(ROOT, "pipeline", "evidence", "tables", "data_profile_facts.json")
FACTS = {}


def zread(z, name, **kw):
    with z.open(name) as f:
        return pd.read_csv(f, dtype=str, encoding="utf-8-sig", **kw)


def hms_to_s(s):
    p = s.str.split(":", expand=True).astype(float)
    return p[0] * 3600 + p[1] * 60 + p[2]


def profile_gtfs(fname):
    path = os.path.join(RAW, "emt_gtfs", fname)
    F = {"bytes": os.path.getsize(path)}
    with zipfile.ZipFile(path) as z:
        F["members"] = {i.filename: i.file_size for i in z.infolist()}
        F["has_feed_info"] = "feed_info.txt" in F["members"]
        cal = zread(z, "calendar.txt")
        cd = zread(z, "calendar_dates.txt")
        routes = zread(z, "routes.txt")
        trips = zread(z, "trips.txt")
        freq = zread(z, "frequencies.txt")
        shapes = zread(z, "shapes.txt")
        stops = zread(z, "stops.txt")
        st = zread(
            z,
            "stop_times.txt",
            usecols=[
                "trip_id",
                "departure_time",
                "stop_sequence",
                "shape_dist_traveled",
            ],
        )
    F["rows"] = {
        "calendar": len(cal),
        "calendar_dates": len(cd),
        "routes": len(routes),
        "trips": len(trips),
        "frequencies": len(freq),
        "shapes": len(shapes),
        "stops": len(stops),
        "stop_times": len(st),
    }
    F["columns"] = {
        "calendar": list(cal.columns),
        "calendar_dates": list(cd.columns),
        "routes": list(routes.columns),
        "trips": list(trips.columns),
        "frequencies": list(freq.columns),
        "shapes": list(shapes.columns),
        "stops": list(stops.columns),
        "stop_times": "trip_id,arrival_time,departure_time,stop_id,stop_sequence,stop_headsign,pickup_type,drop_off_type,shape_dist_traveled".split(
            ","
        ),
    }
    F["calendar"] = cal.to_dict("records")
    F["calendar_dates"] = cd.to_dict("records")
    F["validity_start"] = cal.start_date.min()
    F["validity_end"] = cal.end_date.max()
    F["route_type_counts"] = routes.route_type.value_counts().to_dict()
    F["n_routes"] = int(routes.route_id.nunique())
    F["n_route_short_names"] = int(routes.route_short_name.nunique())
    F["trips_by_service"] = {
        k: {"trips": int(len(g)), "routes": int(g.route_id.nunique())}
        for k, g in trips.groupby("service_id")
    }
    F["block_id_filled_share"] = float(trips.block_id.notna().mean())
    F["n_blocks"] = int(trips.block_id.nunique())
    F["shape_id_filled_share"] = float(trips.shape_id.notna().mean())
    # special service ids (not the five generic day types)
    special = trips[~trips.service_id.isin(["LA", "LJ", "VV", "SA", "FE"])]
    F["special_services"] = {
        k: {"trips": int(len(g)), "routes": sorted(g.route_id.unique().tolist())}
        for k, g in special.groupby("service_id")
    }
    # regular Tuesday / Wednesday = services flagged tuesday=1 and wednesday=1
    tw = cal[(cal.tuesday == "1") & (cal.wednesday == "1")].service_id.tolist()
    F["tue_wed_services"] = tw
    act = trips[trips.service_id.isin(tw)]
    F["tue_wed_trips"] = int(len(act))
    F["tue_wed_routes"] = int(act.route_id.nunique())
    F["tue_wed_blocks"] = int(act.block_id.nunique())
    no_trip = sorted(set(routes.route_id) - set(act.route_id))
    F["routes_without_tue_wed_trips"] = [
        (r, routes.set_index("route_id").route_short_name.get(r)) for r in no_trip
    ]
    # shape length (metres, from shape_dist_traveled) and service km of a regular Tue/Wed
    shapes["d"] = pd.to_numeric(shapes.shape_dist_traveled, errors="coerce")
    slen = shapes.groupby("shape_id").d.max()
    F["n_shapes"] = int(slen.size)
    F["shape_len_m_min_median_max"] = [
        float(slen.min()),
        float(slen.median()),
        float(slen.max()),
    ]
    F["shapes_with_zero_or_nan_len"] = int(((slen.isna()) | (slen <= 0)).sum())
    km = act.shape_id.map(slen) / 1000.0
    F["tue_wed_trips_without_shape_len"] = int(km.isna().sum())
    F["tue_wed_service_km_shape"] = float(km.sum())
    # same from stop_times (last stop distance), as a cross-check
    st["d"] = pd.to_numeric(st.shape_dist_traveled, errors="coerce")
    tlen = st.groupby("trip_id").d.max()
    km2 = act.trip_id.map(tlen) / 1000.0
    F["tue_wed_service_km_stop_times"] = float(km2.sum())
    F["stop_times_distinct_trips"] = int(st.trip_id.nunique())
    F["trips_without_stop_times"] = int((~trips.trip_id.isin(tlen.index)).sum())
    # frequencies.txt: is it a template (few trips) or does trips.txt already list every departure?
    F["frequencies_distinct_trips"] = int(freq.trip_id.nunique())
    F["frequencies_rows_per_trip_max"] = int(freq.groupby("trip_id").size().max())
    F["trips_listed_in_frequencies_share"] = float(
        trips.trip_id.isin(set(freq.trip_id)).mean()
    )
    F["frequencies_has_exact_times_col"] = "exact_times" in freq.columns
    f2 = freq.merge(
        trips[["trip_id", "route_id", "service_id", "direction_id"]],
        on="trip_id",
        how="left",
    )
    f2["dur"] = hms_to_s(f2.end_time) + 1 - hms_to_s(f2.start_time)
    f2["hw"] = pd.to_numeric(f2.headway_secs, errors="coerce")
    ex = f2[(f2.route_id == "001") & (f2.service_id.isin(tw))]
    # departures implied by headways for route 001, direction 0: one band counted once
    b = ex[ex.direction_id == "0"].drop_duplicates(["start_time", "end_time", "hw"])
    F["route001_dir0_departures_implied_by_headways"] = float((b.dur / b.hw).sum())
    F["route001_dir0_trips_listed"] = int(
        ((act.route_id == "001") & (act.direction_id == "0")).sum()
    )
    first = st[st.stop_sequence == "1"].set_index("trip_id").departure_time
    a1 = (
        act[(act.route_id == "001") & (act.direction_id == "0")]
        .trip_id.map(first)
        .dropna()
    )
    F["route001_dir0_first_departures_sample"] = sorted(a1.tolist())[:12]
    F["route001_dir0_distinct_first_departures"] = int(a1.nunique())
    # service span of a regular Tue/Wed
    fd = hms_to_s(act.trip_id.map(first).dropna())
    F["tue_wed_first_departure_h"] = float(fd.min() / 3600)
    F["tue_wed_last_trip_start_h"] = float(fd.max() / 3600)
    # route id / short name samples
    F["route_id_sample"] = (
        routes[["route_id", "route_short_name"]].head(5).to_dict("records")
    )
    F["route_short_names_nonnumeric_sample"] = sorted(
        [s for s in routes.route_short_name if not s.isdigit()]
    )[:60]
    F["tue_wed_route_ids"] = sorted(act.route_id.unique().tolist())
    return F


def read_supply(path_or_buf):
    df = pd.read_csv(
        path_or_buf, sep=";", dtype=str, encoding="utf-8-sig", skip_blank_lines=True
    )
    df.columns = [c.strip() for c in df.columns]
    ren = {
        c: {
            "linea": "Linea",
            "fechaser": "FechaSer",
            "tipodiamo": "TipoDiaMo",
            "codfranja": "CodFranja",
            "numccreal": "NumCCReal",
        }.get(c.lower(), c)
        for c in df.columns
    }
    df = df.rename(columns=ren)
    df["date"] = df.FechaSer.str.slice(0, 10)
    df["band"] = pd.to_numeric(df.CodFranja, errors="coerce")
    df["n"] = pd.to_numeric(df.NumCCReal, errors="coerce")
    return df


def supply_facts(df, raw_cols):
    F = {
        "raw_columns": raw_cols,
        "rows": int(len(df)),
        "date_min": df.date.min(),
        "date_max": df.date.max(),
        "n_dates": int(df.date.nunique()),
        "n_lines": int(df.Linea.nunique()),
        "day_types": df.drop_duplicates("date").TipoDiaMo.value_counts().to_dict(),
        "band_min": float(df.band.min()),
        "band_max": float(df.band.max()),
        "n_null": int(df.n.isna().sum()),
        "n_min": float(df.n.min()),
        "n_max": float(df.n.max()),
        "dup_line_date_band": int(df.duplicated(["Linea", "date", "band"]).sum()),
        "fecha_format_sample": df.FechaSer.iloc[0],
    }
    return F


def profile_supply():
    d = os.path.join(RAW, "emt_supply")
    F = {}
    frames = {}
    for f in ("2026busoferta.csv", "202509ccr.csv", "202511ccr.csv", "202512ccr.csv"):
        with open(os.path.join(d, f), "rb") as fh:
            head = fh.read(200)
        df = read_supply(os.path.join(d, f))
        raw_cols = head.decode("utf-8-sig", "replace").strip().splitlines()[0]
        F[f] = supply_facts(df, raw_cols)
        F[f]["first_bytes_blank_line"] = (
            head.lstrip(b"\xef\xbb\xbf")[:2] in (b"\r\n", b"\n\n")
            or head.lstrip(b"\xef\xbb\xbf")[:1] == b"\n"
        )
        frames[f] = df
    with zipfile.ZipFile(os.path.join(d, "2026busoferta.zip")) as z:
        F["2026busoferta.zip"] = {
            "members": {i.filename: i.file_size for i in z.infolist()}
        }
        name = z.infolist()[0].filename
        with z.open(name) as fh:
            raw = fh.read()
    dz = read_supply(io.BytesIO(raw))
    F["2026busoferta.zip"].update(
        supply_facts(
            dz, raw[:200].decode("utf-8-sig", "replace").strip().splitlines()[0]
        )
    )
    # is the plain csv a subset of the zip content?
    dc = frames["2026busoferta.csv"]
    k = ["Linea", "date", "band"]
    m = dc.merge(dz[k + ["n"]], on=k, how="left", suffixes=("", "_zip"))
    F["csv_vs_zip"] = {
        "csv_rows": int(len(dc)),
        "zip_rows": int(len(dz)),
        "csv_rows_missing_in_zip": int(m.n_zip.isna().sum()),
        "csv_rows_value_differs": int((m.n_zip.notna() & (m.n_zip != m.n)).sum()),
    }
    # daily network metrics on the fullest 2026 file
    g = dz.groupby(["date", "Linea"]).n.max().reset_index()
    day = (
        g.groupby("date")
        .agg(lines=("Linea", "nunique"), sum_line_peaks=("n", "sum"))
        .reset_index()
    )
    bh = dz.groupby("date").n.sum().rename("bus_hours").reset_index()
    net = (
        dz.groupby(["date", "band"])
        .n.sum()
        .reset_index()
        .groupby("date")
        .n.max()
        .rename("network_peak_buses")
        .reset_index()
    )
    day = (
        day.merge(bh, on="date")
        .merge(net, on="date")
        .merge(dz.drop_duplicates("date")[["date", "TipoDiaMo"]], on="date")
    )
    day["dow"] = pd.to_datetime(day.date).dt.day_of_week
    day.assign(
        raw_file="pipeline/evidence/data_raw/emt_supply/2026busoferta.zip",
        **{"class": "D: daily totals computed from EMT's 2026 bus supply file"},
    ).to_csv(
        os.path.join(
            ROOT, "pipeline", "evidence", "tables", "supply_daily_summary_2026.csv"
        ),
        index=False,
    )
    F["daily_summary_file"] = "pipeline/evidence/tables/supply_daily_summary_2026.csv"
    F["daily_summary_rows"] = int(len(day))
    tw = day[day.dow.isin([1, 2]) & (day.TipoDiaMo == "LA")]
    F["tue_wed_LA_days_2026"] = int(len(tw))
    F["sep_2026_tue_wed"] = tw[tw.date >= "2026-09-01"].to_dict("records")
    F["lines_last_day"] = sorted(dz[dz.date == dz.date.max()].Linea.unique().tolist())
    # 2025 months present
    for f in ("202509ccr.csv", "202511ccr.csv", "202512ccr.csv"):
        df = frames[f]
        g5 = df.groupby(["date", "Linea"]).n.max().reset_index().groupby("date").n.sum()
        F[f]["sum_line_peaks_median_all_days"] = float(g5.median())
    return F


def profile_calendar():
    df = pd.read_csv(
        os.path.join(RAW, "emt_calendar", "calendar.csv"),
        dtype=str,
        encoding="utf-8-sig",
    )
    F = {
        "columns": list(df.columns),
        "rows": int(len(df)),
        "date_min": df.Fecha.min(),
        "date_max": df.Fecha.max(),
        "dup_dates": int(df.Fecha.duplicated().sum()),
    }
    for c in ("TipoDiaEs", "TemporadaTG", "DiaSemana", "Clima"):
        F[c + "_counts"] = df[c].fillna("<NA>").value_counts().to_dict()
    df["y"] = df.Fecha.str.slice(0, 4)
    F["TipoDiaEs_by_year"] = {
        y: g.TipoDiaEs.fillna("<NA>").value_counts().to_dict()
        for y, g in df.groupby("y")
    }
    d26 = df[df.y == "2026"].sort_values("Fecha")
    # season runs in 2026
    runs, prev, start = [], None, None
    for _, r in d26.iterrows():
        if r.TemporadaTG != prev:
            if prev is not None:
                runs.append([prev, start, last])
            prev, start = r.TemporadaTG, r.Fecha
        last = r.Fecha
    runs.append([prev, start, last])
    F["season_runs_2026"] = runs
    keys = [
        "2026-09-29",
        "2026-09-30",
        "2026-10-27",
        "2026-10-28",
        "2026-11-17",
        "2026-11-18",
        "2026-11-24",
        "2026-11-25",
        "2026-12-01",
        "2026-12-02",
        "2026-12-07",
        "2026-12-08",
        "2026-12-09",
        "2026-11-09",
        "2026-11-02",
        "2026-10-12",
    ]
    F["key_dates"] = df[df.Fecha.isin(keys)].sort_values("Fecha").to_dict("records")
    F["clima_nonblank_2026"] = d26[d26.Clima.fillna("").str.strip() != ""][
        ["Fecha", "TipoDiaEs", "Clima"]
    ].to_dict("records")[:80]
    last_temp = df[(pd.to_numeric(df.TemperaturaMax, errors="coerce") != 0)].Fecha.max()
    F["last_date_with_temperature"] = last_temp
    return F


def profile_lines():
    df = pd.read_csv(
        os.path.join(RAW, "emt_lines", "linesemt.csv"), dtype=str, encoding="utf-8-sig"
    )
    F = {
        "columns": list(df.columns),
        "rows": int(len(df)),
        "n_lines": int(df.line.nunique()),
        "n_labels": int(df.label.nunique()),
        "dateIni_min": df.dateIni.min(),
        "dateEnd_max": df.dateEnd.max(),
    }
    F["grpLin_counts"] = df.drop_duplicates("line").grpLin.value_counts().to_dict()
    F["depo_counts_all_rows"] = df.depo.fillna("<NA>").value_counts().to_dict()
    cur = df[
        (df.dateIni <= "2026-11-18 00:00:00") & (df.dateEnd >= "2026-11-18 00:00:00")
    ]
    F["rows_valid_on_2026-11-18"] = int(len(cur))
    F["lines_valid_on_2026-11-18"] = int(cur.line.nunique())
    F["depo_counts_valid_on_2026-11-18"] = (
        cur.drop_duplicates("line").depo.fillna("<NA>").value_counts().to_dict()
    )
    F["lines_with_more_than_one_valid_row"] = int(
        (cur.groupby("line").size() > 1).sum()
    )
    c930 = df[
        (df.dateIni <= "2026-09-30 00:00:00") & (df.dateEnd >= "2026-09-30 00:00:00")
    ]
    F["lines_valid_on_2026-09-30"] = int(c930.line.nunique())
    F["valid_1118_not_0930"] = sorted(set(cur.line) - set(c930.line))
    F["valid_0930_not_1118"] = sorted(set(c930.line) - set(cur.line))
    F["label_differs_from_line_sample"] = (
        cur[cur.label.str.strip() != cur.line.str.lstrip("0")][["line", "label"]]
        .drop_duplicates()
        .head(40)
        .to_dict("records")
    )
    F["latest_rows_sample"] = df.sort_values("dateIni").tail(5).to_dict("records")
    # depot code per line (the file has one row per line "version"; dates are version dates, not service dates)
    df["depo"] = df.depo.str.strip()
    g = df.sort_values("dateIni").groupby("line")
    dep = g.agg(
        label=("label", "last"),
        grpLin=("grpLin", "last"),
        n_versions=("depo", "size"),
        depo_latest=("depo", "last"),
        depo_all=("depo", lambda x: "|".join(sorted(set(x)))),
        latest_dateIni=("dateIni", "last"),
        latest_dateEnd=("dateEnd", "last"),
        nameFrom=("nameFrom", "last"),
        nameTo=("nameTo", "last"),
    ).reset_index()
    dep["label"] = dep.label.str.strip()
    gt = FACTS_GTFS_ROUTES()
    dep["in_gtfs_tue_wed"] = dep.line.isin(gt)
    dep.assign(
        raw_file="pipeline/evidence/data_raw/emt_lines/linesemt.csv; pipeline/evidence/data_raw/emt_gtfs/transitemt.zip",
        **{
            "class": "D: one row per line from EMT's linesemt.csv (depot codes as published, versions counted); in_gtfs_tue_wed from transitemt.zip"
        },
    ).to_csv(
        os.path.join(ROOT, "pipeline", "evidence", "tables", "lines_depot_codes.csv"),
        index=False,
    )
    F["depot_table_file"] = "pipeline/evidence/tables/lines_depot_codes.csv"
    F["depot_table_rows"] = int(len(dep))
    F["lines_with_more_than_one_depo_code"] = dep[
        dep.depo_all.str.contains("|", regex=False)
    ][["line", "label", "depo_all", "depo_latest"]].to_dict("records")
    F["gtfs_tue_wed_routes"] = len(gt)
    F["gtfs_tue_wed_routes_with_depo_code"] = int(dep.in_gtfs_tue_wed.sum())
    F["gtfs_tue_wed_routes_missing_in_linesemt"] = sorted(set(gt) - set(dep.line))
    F["depo_latest_counts_gtfs_tue_wed_lines"] = (
        dep[dep.in_gtfs_tue_wed].depo_latest.value_counts().to_dict()
    )
    F["latest_dateIni_year_counts_gtfs_tue_wed_lines"] = (
        dep[dep.in_gtfs_tue_wed]
        .latest_dateIni.str.slice(0, 4)
        .value_counts()
        .sort_index()
        .to_dict()
    )
    F["depo_examples"] = {
        k: v.head(12).tolist()
        for k, v in dep[dep.in_gtfs_tue_wed]
        .assign(
            t=lambda x: (
                x.label + " " + x.nameFrom.str.strip() + " - " + x.nameTo.str.strip()
            )
        )
        .groupby("depo_latest")
        .t
    }
    # lines_detail.zip: the member is named .geojson but is a CSV with two columns holding Python-literal dicts
    import ast
    import csv

    csv.field_size_limit(2**31 - 1)
    with zipfile.ZipFile(os.path.join(RAW, "emt_lines", "lines_detail.zip")) as z:
        name = z.infolist()[0].filename
        with z.open(name) as fh:
            rawb = fh.read()
    G = {
        "member": name,
        "bytes": len(rawb),
        "head_200": rawb[:200].decode("utf-8", "replace"),
    }
    rows = list(csv.reader(io.StringIO(rawb.decode("utf-8-sig", "replace"))))
    hdr, body = rows[0], rows[1:]
    G["format"] = (
        "CSV text (not GeoJSON); columns itinerary and stops hold Python-literal dicts (single quotes)"
    )
    G["columns"] = hdr
    G["rows"] = len(body)
    ix = {c: i for i, c in enumerate(hdr)}
    G["n_lines"] = len({r[ix["line"]] for r in body})
    G["lines_in_gtfs_tue_wed"] = len({r[ix["line"]] for r in body} & set(gt))
    G["gtfs_tue_wed_routes_missing"] = sorted(set(gt) - {r[ix["line"]] for r in body})
    ok = bad = 0
    geom_types, sec_keys, n_feat, n_stop_feat = {}, set(), 0, 0
    first = None
    for r in body:
        try:
            it = ast.literal_eval(
                r[ix["itinerary"]]
            )  # literals only, no code execution
            stp = ast.literal_eval(r[ix["stops"]])
            ok += 1
        except (ValueError, SyntaxError):
            bad += 1
            continue
        if first is None:
            first = (it, stp)
        for k, fc in it.items():
            sec_keys.add(k)
            for f in (fc or {}).get("features", []) if isinstance(fc, dict) else []:
                n_feat += 1
                t = (f.get("geometry") or {}).get("type")
                geom_types[t] = geom_types.get(t, 0) + 1
        for k, fc in stp.items():
            for f in (fc or {}).get("features", []) if isinstance(fc, dict) else []:
                n_stop_feat += 1
    G.update(
        {
            "rows_parsed": ok,
            "rows_unparsed": bad,
            "itinerary_keys": sorted(sec_keys),
            "itinerary_features": n_feat,
            "itinerary_geometry_types": geom_types,
            "stop_features": n_stop_feat,
        }
    )
    if first:
        it, stp = first
        k0 = sorted(it.keys())[0]
        f0 = it[k0]["features"][0]
        G["itinerary_first_feature_properties"] = {
            k: str(v)[:80] for k, v in (f0.get("properties") or {}).items()
        }
        G["itinerary_fc_keys"] = list(it[k0].keys())
        s0 = sorted(stp.keys())[0]
        sf = stp[s0]["features"][0]
        G["stops_first_feature_properties"] = {
            k: str(v)[:80] for k, v in (sf.get("properties") or {}).items()
        }
        G["stops_fc_keys"] = list(stp[s0].keys())
    F["lines_detail"] = G
    return F


def FACTS_GTFS_ROUTES():
    """route_ids with trips on a regular Tuesday/Wednesday in transitemt.zip (same ids as supply 'Linea')."""
    with zipfile.ZipFile(os.path.join(RAW, "emt_gtfs", "transitemt.zip")) as z:
        cal = zread(z, "calendar.txt")
        trips = zread(z, "trips.txt", usecols=["route_id", "service_id"])
    tw = cal[(cal.tuesday == "1") & (cal.wednesday == "1")].service_id.tolist()
    return sorted(trips[trips.service_id.isin(tw)].route_id.unique().tolist())


def rid_facts(df):
    df["v"] = pd.to_numeric(df.TotalViajeros, errors="coerce")
    return {
        "columns": list(df.columns[:4]),
        "rows": int(len(df)),
        "date_min": df.Fecha.min(),
        "date_max": df.Fecha.max(),
        "n_dates": int(df.Fecha.nunique()),
        "n_lines": int(df.Linea.nunique()),
        "bands": sorted(df.Franja.unique().tolist()),
        "total_passengers": float(df.v.sum()),
        "null_values": int(df.v.isna().sum()),
        "negative_values": int((df.v < 0).sum()),
        "dup_date_line_band": int(df.duplicated(["Fecha", "Linea", "Franja"]).sum()),
    }


def profile_ridership():
    d = os.path.join(RAW, "emt_ridership")
    F = {}
    df = pd.read_csv(
        os.path.join(d, "2026demdialineafranjaanual.csv"),
        sep=";",
        dtype=str,
        encoding="utf-8-sig",
    )
    F["2026demdialineafranjaanual.csv"] = rid_facts(df)
    by_m = df.groupby(df.Fecha.str.slice(0, 7)).v.sum()
    F["2026demdialineafranjaanual.csv"]["passengers_by_month"] = {
        k: float(v) for k, v in by_m.items()
    }
    daily = (
        df.groupby("Fecha")
        .agg(passengers=("v", "sum"), lines=("Linea", "nunique"))
        .reset_index()
    )
    daily.assign(
        raw_file="pipeline/evidence/data_raw/emt_ridership/2026demdialineafranjaanual.csv",
        **{"class": "D: daily totals computed from EMT's 2026 ridership file"},
    ).to_csv(
        os.path.join(
            ROOT, "pipeline", "evidence", "tables", "ridership_daily_summary_2026.csv"
        ),
        index=False,
    )
    F["2026demdialineafranjaanual.csv"]["lines_last_day"] = int(
        df[df.Fecha == df.Fecha.max()].Linea.nunique()
    )
    F["2026_line_codes_sample"] = sorted(df.Linea.unique().tolist())[:8]
    with zipfile.ZipFile(os.path.join(d, "2019_2025_dem_linea_franja.zip")) as z:
        F["zip_members"] = {i.filename: i.file_size for i in z.infolist()}
        for i in z.infolist():
            with z.open(i) as fh:
                dy = pd.read_csv(fh, sep=";", dtype=str, encoding="utf-8-sig")
            F[i.filename] = rid_facts(dy)
            if i.filename.startswith("2025"):
                by_m = dy.groupby(dy.Fecha.str.slice(0, 7)).v.sum()
                F[i.filename]["passengers_by_month"] = {
                    k: float(v) for k, v in by_m.items()
                }
                top = dy.groupby("Linea").v.sum().sort_values(ascending=False).head(10)
                F[i.filename]["top10_lines_2025"] = {
                    k: float(v) for k, v in top.items()
                }
    return F


def profile_fleet():
    d = os.path.join(RAW, "fleet")
    F = {}
    dfs = {}
    for f in ("vehicles.csv", "vehicles_portal_download.csv"):
        df = pd.read_csv(
            os.path.join(d, f), dtype=str, encoding="utf-8-sig", skip_blank_lines=True
        )
        df.columns = [c.strip() for c in df.columns]
        for c in df.columns:
            df[c] = df[c].str.strip()
        dfs[f] = df
        G = {
            "columns": list(df.columns),
            "rows": int(len(df)),
            "n_vehicleId": int(df.vehicleId.nunique()),
            "dup_vehicleId_rows": int(df.vehicleId.duplicated(keep=False).sum()),
            "exact_dup_rows": int(df.duplicated().sum()),
            "dateIni_min": df.dateIni.min(),
            "dateIni_max": df.dateIni.max(),
            "dateEnd_values_top": df.dateEnd.value_counts().head(3).to_dict(),
            "dateEnd_min": df.dateEnd.min(),
        }
        for c in ("fuelType", "typeCapacity", "accesibility", "colour", "trade"):
            G[c + "_counts"] = df[c].fillna("<NA>").value_counts().to_dict()
        G["capacity_min_max"] = [
            float(pd.to_numeric(df.capacity, errors="coerce").min()),
            float(pd.to_numeric(df.capacity, errors="coerce").max()),
        ]
        # one record per vehicle (keep highest version) active at end of 31 Dec 2025
        one = df.sort_values(["vehicleId", "dateIni", "version"]).drop_duplicates(
            ["vehicleId", "dateIni", "dateEnd"], keep="last"
        )
        act = one[
            (one.dateIni <= "2025-12-31 23:59:59")
            & (one.dateEnd > "2025-12-31 23:59:59")
        ]
        G["active_2025-12-31_rows"] = int(len(act))
        G["active_2025-12-31_vehicles"] = int(act.vehicleId.nunique())
        G["active_2025-12-31_by_fuelType"] = (
            act.drop_duplicates("vehicleId").fuelType.value_counts().to_dict()
        )
        G["active_2025-12-31_by_typeCapacity"] = (
            act.drop_duplicates("vehicleId").typeCapacity.value_counts().to_dict()
        )
        ct = pd.crosstab(
            act.drop_duplicates("vehicleId").fuelType,
            act.drop_duplicates("vehicleId").typeCapacity,
        )
        G["active_2025-12-31_fuel_x_type"] = {
            i: {c: int(ct.loc[i, c]) for c in ct.columns} for i in ct.index
        }
        cap = (
            act.drop_duplicates("vehicleId")
            .assign(cap=lambda x: pd.to_numeric(x.capacity, errors="coerce"))
            .groupby("typeCapacity")
            .cap.agg(["min", "median", "max", "count"])
        )
        G["active_capacity_by_typeCapacity"] = {
            i: {c: float(cap.loc[i, c]) for c in cap.columns} for i in cap.index
        }
        mod = (
            act.drop_duplicates("vehicleId")
            .groupby(["typeCapacity", "fuelType", "trade", "model"])
            .size()
            .sort_values(ascending=False)
            .head(40)
        )
        G["active_models_top"] = [list(k) + [int(v)] for k, v in mod.items()]
        yr = (
            one.drop_duplicates("vehicleId", keep="last")
            .dateIni.str.slice(0, 4)
            .value_counts()
            .sort_index()
        )
        G["vehicles_by_entry_year_since_2018"] = {
            k: int(v) for k, v in yr.items() if k >= "2018"
        }
        ends = one[~one.dateEnd.str.startswith("9999")].dateEnd
        G["latest_retirement_date"] = ends.max()
        G["retirements_by_year_since_2022"] = {
            k: int(v)
            for k, v in one[~one.dateEnd.str.startswith("9999")]
            .drop_duplicates("vehicleId", keep="last")
            .dateEnd.str.slice(0, 4)
            .value_counts()
            .sort_index()
            .items()
            if k >= "2022"
        }
        G["open_ended_vehicles_today"] = int(
            one[one.dateEnd.str.startswith("9999")].vehicleId.nunique()
        )
        G["version_values"] = one.version.value_counts().head(8).to_dict()
        F[f] = G
    a, b = dfs["vehicles.csv"], dfs["vehicles_portal_download.csv"]
    ka = set(map(tuple, a.values.tolist()))
    kb = set(map(tuple, b.values.tolist()))
    F["root_copy_vs_portal_today"] = {
        "rows_only_in_root_copy": [list(x) for x in sorted(ka - kb)][:20],
        "rows_only_in_portal_today": [list(x) for x in sorted(kb - ka)][:20],
        "n_only_root": len(ka - kb),
        "n_only_portal": len(kb - ka),
    }
    return F


def main():
    secs = set(sys.argv[1:]) or {
        "gtfs",
        "supply",
        "calendar",
        "lines",
        "ridership",
        "fleet",
    }
    facts = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            facts = json.load(f)
    if "gtfs" in secs:
        facts["gtfs"] = {f: profile_gtfs(f) for f in ("transitemt.zip", "gtfs_emt.zip")}
    if "supply" in secs:
        facts["supply"] = profile_supply()
    if "calendar" in secs:
        facts["calendar"] = profile_calendar()
    if "lines" in secs:
        facts["lines"] = profile_lines()
    if "ridership" in secs:
        facts["ridership"] = profile_ridership()
    if "fleet" in secs:
        facts["fleet"] = profile_fleet()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(facts, f, indent=1, ensure_ascii=False, default=str)
    for s in sorted(secs):
        print("=====", s)
        print(json.dumps(facts[s], indent=1, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
