"""src-madrid: reference-day analysis. Read-only on data_raw.

Run from the project root:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/madrid/src_madrid_refday.py
Writes
    pipeline/evidence/tables/reference_day_candidates.csv   one row per candidate Tuesday/Wednesday
    pipeline/evidence/tables/reference_day_line_check.csv   per line: GTFS km, supply peak on the proxy date
    pipeline/evidence/tables/reference_day_facts.json       numbers quoted in reference_day.md
Downloads are untrusted data: parsed as CSV text only. Runs on pandas 2 and pandas 3.
"""

import datetime as dt
import io
import json
import os
import zipfile

import pandas as pd

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
RAW = os.path.join(ROOT, "pipeline", "evidence", "data_raw")
RES = os.path.join(ROOT, "pipeline", "evidence", "tables")
TODAY = "2026-11-14"  # date of this analysis
GTFS_REF = "2026-11-18"  # team's timetable date
SUPPLY_REF = "2026-09-30"  # team's supply date

# School calendar 2026/27, Comunidad de Madrid, ORDEN 2034/2026 (BOCM 4 Jun 2026, BOCM-20260604-13), section 5
SCHOOL_START = "2026-09-08"  # secondary; infant and primary start 2026-09-07
XMAS = ("2026-12-23", "2027-01-06")
EASTER = ("2027-03-20", "2027-03-28")
SCHOOL_OFF = {
    "2026-10-12": "festivity",
    "2026-11-02": "festivity",
    "2026-12-07": "festivity",
    "2026-12-08": "festivity",
    "2026-11-09": "local festivity (Madrid city)",
    "2027-01-07": "non-teaching day",
    "2027-01-08": "non-teaching day",
    "2027-02-12": "non-teaching day",
    "2027-02-15": "non-teaching day",
    "2027-03-19": "non-teaching day",
    "2027-03-29": "non-teaching day",
}


def school_status(d):
    if d in SCHOOL_OFF:
        return "no school: " + SCHOOL_OFF[d]
    if XMAS[0] <= d <= XMAS[1]:
        return "no school: Christmas holidays"
    if EASTER[0] <= d <= EASTER[1]:
        return "no school: Easter holidays"
    if d < SCHOOL_START or d > "2027-06-18":
        return "no school: outside term"
    return "school day"


def day_label(x):
    """EMT day type NA (Christmas) would be read back as a missing value by pandas, so spell it out."""
    return "NA_christmas" if x == "NA" else x


def zread(z, name, **kw):
    with z.open(name) as f:
        return pd.read_csv(f, dtype=str, encoding="utf-8-sig", **kw)


def load_gtfs(fname):
    with zipfile.ZipFile(os.path.join(RAW, "emt_gtfs", fname)) as z:
        cal = zread(z, "calendar.txt")
        cd = zread(z, "calendar_dates.txt")
        trips = zread(z, "trips.txt")
        routes = zread(z, "routes.txt")
        shapes = zread(z, "shapes.txt", usecols=["shape_id", "shape_dist_traveled"])
    shapes["d"] = pd.to_numeric(shapes.shape_dist_traveled, errors="coerce")
    return cal, cd, trips, routes, shapes.groupby("shape_id").d.max()


def active_services(cal, cd, d):
    """GTFS rule: calendar.txt by weekday and validity, then calendar_dates exceptions (1 add, 2 remove)."""
    ymd = d.replace("-", "")
    wd = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"][
        dt.date.fromisoformat(d).weekday()
    ]
    act = set(
        cal[
            (cal.start_date <= ymd) & (cal.end_date >= ymd) & (cal[wd] == "1")
        ].service_id
    )
    ex = cd[cd.date == ymd]
    act |= set(ex[ex.exception_type == "1"].service_id)
    act -= set(ex[ex.exception_type == "2"].service_id)
    return act, ex


def read_supply(buf):
    df = pd.read_csv(
        buf, sep=";", dtype=str, encoding="utf-8-sig", skip_blank_lines=True
    )
    df.columns = [
        {
            "linea": "Linea",
            "fechaser": "FechaSer",
            "tipodiamo": "TipoDiaMo",
            "codfranja": "CodFranja",
            "numccreal": "NumCCReal",
        }.get(c.strip().lower(), c.strip())
        for c in df.columns
    ]
    df["date"] = df.FechaSer.str.slice(0, 10)
    df["band"] = pd.to_numeric(df.CodFranja, errors="coerce")
    df["n"] = pd.to_numeric(df.NumCCReal, errors="coerce")
    return df


def daily_metrics(df):
    lp = df.groupby(["date", "Linea"]).n.max().reset_index()
    day = (
        lp.groupby("date")
        .agg(supply_lines=("Linea", "nunique"), sum_line_peaks=("n", "sum"))
        .reset_index()
    )
    day = day.merge(
        df.groupby("date").n.sum().rename("bus_hours").reset_index(), on="date"
    )
    net = (
        df.groupby(["date", "band"])
        .n.sum()
        .reset_index()
        .groupby("date")
        .n.max()
        .rename("network_peak_buses")
        .reset_index()
    )
    day = day.merge(net, on="date").merge(
        df.drop_duplicates("date")[["date", "TipoDiaMo"]], on="date"
    )
    return day, lp


def main():
    F = {"analysis_date": TODAY}
    # --- calendars ---------------------------------------------------------------------------
    emt = pd.read_csv(
        os.path.join(RAW, "emt_calendar", "calendar.csv"),
        dtype=str,
        encoding="utf-8-sig",
        keep_default_na=False,
    )
    emt = emt.set_index("Fecha")
    lab = pd.read_csv(
        os.path.join(
            RAW, "madrid_calendars", "ayto_madrid_calendario_laboral_2013_2027.csv"
        ),
        sep=";",
        dtype=str,
        encoding="utf-8-sig",
        keep_default_na=False,
    )
    lab.columns = ["Dia", "Dia_semana", "tipo", "tipo_festivo", "festividad"]
    lab["date"] = (
        lab.Dia.str.slice(6, 10)
        + "-"
        + lab.Dia.str.slice(3, 5)
        + "-"
        + lab.Dia.str.slice(0, 2)
    )
    lab = lab.set_index("date")
    F["city_holidays_2026_H2"] = (
        lab[
            (lab.index >= "2026-09-01")
            & (lab.index <= "2027-01-31")
            & (lab.tipo.str.strip() == "festivo")
        ][["Dia_semana", "tipo_festivo", "festividad"]]
        .reset_index()
        .to_dict("records")
    )
    F["emt_calendar_special_days_2026_H2"] = (
        emt[
            (emt.index >= "2026-09-01")
            & (emt.index <= "2026-12-31")
            & (~emt.TipoDiaEs.isin(["LA", "SA", "FE"]))
        ][["TipoDiaEs", "TemporadaTG", "DiaSemana", "Clima"]]
        .reset_index()
        .to_dict("records")
    )
    F["emt_calendar_BBB_days_2026_09_to_12"] = emt[
        (emt.index >= "2026-09-01")
        & (emt.index <= "2026-12-22")
        & (emt.Clima.str.strip() == "BBB")
    ].index.tolist()

    # --- feed ---------------------------------------------------------------------------------
    feeds = {f: load_gtfs(f) for f in ("transitemt.zip", "gtfs_emt.zip")}
    cal, cd, trips, routes, slen = feeds["transitemt.zip"]
    F["feed_validity"] = {
        f: [v[0].start_date.min(), v[0].end_date.max()] for f, v in feeds.items()
    }
    F["feed_calendar_dates"] = cd.to_dict("records")
    F["feed_service_ids_in_trips"] = sorted(trips.service_id.unique().tolist())
    F["feed_calendar_dates_services_without_trips"] = sorted(
        set(cd.service_id) - set(trips.service_id)
    )
    trips["km"] = trips.shape_id.map(slen) / 1000.0
    by_service = trips.groupby("service_id").agg(
        trips=("trip_id", "size"), km=("km", "sum")
    )

    # --- supply -------------------------------------------------------------------------------
    with zipfile.ZipFile(os.path.join(RAW, "emt_supply", "2026busoferta.zip")) as z:
        with z.open(z.infolist()[0].filename) as fh:
            sup = read_supply(io.BytesIO(fh.read()))
    day26, lp26 = daily_metrics(sup)
    F["supply_2026_range"] = [sup.date.min(), sup.date.max()]
    rid = pd.read_csv(
        os.path.join(RAW, "emt_ridership", "2026demdialineafranjaanual.csv"),
        sep=";",
        dtype=str,
        encoding="utf-8-sig",
    )
    rid["v"] = pd.to_numeric(rid.TotalViajeros, errors="coerce")
    rid_day = rid.groupby("Fecha").v.sum()
    F["ridership_2026_range"] = [rid.Fecha.min(), rid.Fecha.max()]

    rows = []
    # A. feed-side candidates: every Tuesday/Wednesday from the feed start to 31 Jan 2027
    start = dt.date.fromisoformat(
        min(v[0] for v in F["feed_validity"].values())[:4]
        + "-"
        + min(v[0] for v in F["feed_validity"].values())[4:6]
        + "-"
        + min(v[0] for v in F["feed_validity"].values())[6:8]
    )
    d = start
    while d <= dt.date(2027, 1, 31):
        ds = d.isoformat()
        if d.weekday() in (1, 2):
            act, ex = active_services(cal, cd, ds)
            in_feed = {
                f: (v[0].start_date.min() <= ds.replace("-", "") <= v[0].end_date.max())
                for f, v in feeds.items()
            }
            e = emt.loc[ds] if ds in emt.index else None
            l = lab.loc[ds] if ds in lab.index else None
            sch = school_status(ds)
            n_trips = int(
                by_service.loc[[s for s in act if s in by_service.index]].trips.sum()
            )
            km = float(
                by_service.loc[[s for s in act if s in by_service.index]].km.sum()
            )
            problems = []
            if not in_feed["transitemt.zip"]:
                problems.append("before validity of transitemt.zip")
            if sorted(act) != ["LA", "LJ"]:
                problems.append("feed services " + "+".join(sorted(act)))
            if e is not None and e.TipoDiaEs != "LA":
                problems.append("EMT calendar day type " + e.TipoDiaEs)
            if e is not None and e.TemporadaTG != "IV":
                problems.append("EMT season " + e.TemporadaTG)
            if e is not None and e.Clima.strip() == "BBB":
                problems.append("EMT calendar flag BBB (meaning not documented)")
            if l is not None and l.tipo.strip() != "laborable":
                problems.append("city calendar: " + l.tipo.strip() + " " + l.festividad)
            if sch != "school day":
                problems.append(sch)
            prev = (d - dt.timedelta(days=1)).isoformat()
            if prev in lab.index and lab.loc[prev].tipo.strip() == "festivo":
                problems.append("day after a public holiday")
            rows.append(
                {
                    "side": "feed",
                    "date": ds,
                    "weekday": ["Mon", "Tue", "Wed"][d.weekday()],
                    "in_transitemt_validity": in_feed["transitemt.zip"],
                    "in_gtfs_emt_validity": in_feed["gtfs_emt.zip"],
                    "feed_services": "+".join(sorted(act)),
                    "feed_exceptions": ";".join(
                        ex.service_id + ":" + ex.exception_type
                    ),
                    "feed_trips": n_trips,
                    "feed_service_km": round(km, 1),
                    "emt_day_type": None if e is None else day_label(e.TipoDiaEs),
                    "emt_season": None if e is None else e.TemporadaTG,
                    "emt_flag": None if e is None else e.Clima.strip(),
                    "city_calendar": None if l is None else l.tipo.strip(),
                    "school": sch,
                    "supply_published": ds <= sup.date.max(),
                    "date_is_future_on_analysis_day": ds > TODAY,
                    "problems": "; ".join(problems),
                    "regular": len(problems) == 0,
                }
            )
        d += dt.timedelta(days=1)
    # B. supply-side candidates: Tuesdays/Wednesdays of the winter season (EMT season IV) in the last published months
    cand = day26[(day26.date >= "2026-09-01")].copy()
    for _, r in cand.iterrows():
        ds = r.date
        dd = dt.date.fromisoformat(ds)
        if dd.weekday() not in (1, 2):
            continue
        e, l, sch = emt.loc[ds], lab.loc[ds], school_status(ds)
        problems = []
        if r.TipoDiaMo != "LA":
            problems.append("supply day type " + r.TipoDiaMo)
        if e.TipoDiaEs != "LA":
            problems.append("EMT calendar day type " + e.TipoDiaEs)
        if e.TemporadaTG != "IV":
            problems.append(
                "EMT season " + e.TemporadaTG + " (not the winter timetable)"
            )
        if e.Clima.strip() == "BBB":
            problems.append("EMT calendar flag BBB (meaning not documented)")
        if l.tipo.strip() != "laborable":
            problems.append("city calendar: " + l.tipo.strip())
        if sch != "school day":
            problems.append(sch)
        rows.append(
            {
                "side": "supply",
                "date": ds,
                "weekday": ["Mon", "Tue", "Wed"][dd.weekday()],
                "in_transitemt_validity": False,
                "in_gtfs_emt_validity": False,
                "emt_day_type": day_label(e.TipoDiaEs),
                "emt_season": e.TemporadaTG,
                "emt_flag": e.Clima.strip(),
                "city_calendar": l.tipo.strip(),
                "school": sch,
                "supply_published": True,
                "date_is_future_on_analysis_day": False,
                "supply_day_type": r.TipoDiaMo,
                "supply_lines": int(r.supply_lines),
                "sum_line_peaks": int(r.sum_line_peaks),
                "bus_hours": int(r.bus_hours),
                "network_peak_buses": int(r.network_peak_buses),
                "ridership": int(rid_day.get(ds, 0)),
                "days_before_gtfs_ref": (dt.date.fromisoformat(GTFS_REF) - dd).days,
                "problems": "; ".join(problems),
                "regular": len(problems) == 0,
            }
        )
    C = pd.DataFrame(rows)
    C.assign(
        raw_file="; ".join(
            "pipeline/evidence/data_raw/" + p
            for p in (
                "emt_gtfs/transitemt.zip",
                "emt_gtfs/gtfs_emt.zip",
                "emt_calendar/calendar.csv",
                "madrid_calendars/ayto_madrid_calendario_laboral_2013_2027.csv",
                "madrid_calendars/orden_2034_2026_calendario_escolar_2026-27.pdf",
                "emt_supply/2026busoferta.zip",
                "emt_ridership/2026demdialineafranjaanual.csv",
            )
        ),
        **{
            "class": "D: computed from the timetable feeds, the EMT, city and school calendars and the 2026 supply and ridership files"
        },
    ).to_csv(os.path.join(RES, "reference_day_candidates.csv"), index=False)
    F["candidates_file_rows"] = int(len(C))
    F["dates_in_both_feed_validity_and_supply"] = C[
        (C.side == "feed") & C.in_transitemt_validity & C.supply_published
    ].date.tolist()
    F["feed_regular_candidates"] = C[(C.side == "feed") & C.regular].date.tolist()
    F["feed_irregular_candidates"] = C[(C.side == "feed") & ~C.regular][
        ["date", "problems"]
    ].to_dict("records")
    F["supply_regular_candidates"] = C[(C.side == "supply") & C.regular][
        [
            "date",
            "weekday",
            "supply_lines",
            "sum_line_peaks",
            "bus_hours",
            "network_peak_buses",
            "ridership",
            "days_before_gtfs_ref",
        ]
    ].to_dict("records")
    F["supply_irregular_candidates"] = C[(C.side == "supply") & ~C.regular][
        ["date", "sum_line_peaks", "problems"]
    ].to_dict("records")
    F["feed_regular_trips_km"] = (
        C[(C.side == "feed") & C.regular][["feed_trips", "feed_service_km"]]
        .drop_duplicates()
        .to_dict("records")
    )

    # C. is the proxy day normal? compare with the other regular winter Tue/Wed of 2026 (EMT season IV, day type LA, school day)
    reg = day26.copy()
    reg["wd"] = pd.to_datetime(reg.date).dt.day_of_week
    reg = reg[reg.wd.isin([1, 2]) & (reg.TipoDiaMo == "LA")]
    reg = reg[
        reg.date.map(
            lambda x: (
                emt.loc[x].TipoDiaEs == "LA"
                and emt.loc[x].TemporadaTG == "IV"
                and school_status(x) == "school day"
                if x >= SCHOOL_START
                else emt.loc[x].TipoDiaEs == "LA" and emt.loc[x].TemporadaTG == "IV"
            )
        )
    ]
    reg["month"] = reg.date.str.slice(0, 7)
    reg["ridership"] = reg.date.map(rid_day)
    F["regular_winter_tue_wed_2026_by_month"] = (
        reg.groupby("month")
        .agg(
            days=("date", "size"),
            sum_line_peaks_median=("sum_line_peaks", "median"),
            sum_line_peaks_min=("sum_line_peaks", "min"),
            sum_line_peaks_max=("sum_line_peaks", "max"),
            bus_hours_median=("bus_hours", "median"),
            ridership_median=("ridership", "median"),
        )
        .reset_index()
        .to_dict("records")
    )
    p = day26[day26.date == SUPPLY_REF].iloc[0]
    F["proxy_day"] = {
        "date": SUPPLY_REF,
        "supply_lines": int(p.supply_lines),
        "sum_line_peaks": int(p.sum_line_peaks),
        "bus_hours": int(p.bus_hours),
        "network_peak_buses": int(p.network_peak_buses),
        "ridership": int(rid_day.get(SUPPLY_REF, 0)),
        "emt_day_type": emt.loc[SUPPLY_REF].TipoDiaEs,
        "emt_season": emt.loc[SUPPLY_REF].TemporadaTG,
    }
    late = reg[(reg.date >= "2026-09-15")]
    F["late_sep_2026_regular_tue_wed"] = late[
        [
            "date",
            "supply_lines",
            "sum_line_peaks",
            "bus_hours",
            "network_peak_buses",
            "ridership",
        ]
    ].to_dict("records")
    F["proxy_vs_feb_jun_2026_median_pct"] = round(
        100
        * (
            p.sum_line_peaks
            / reg[
                (reg.date >= "2026-02-01") & (reg.date <= "2026-06-19")
            ].sum_line_peaks.median()
            - 1
        ),
        2,
    )

    # D. seasonal check with last year's files: late September 2025 against November 2025 (Tue/Wed, day type LA)
    d25 = {}
    for f in ("202509ccr.csv", "202511ccr.csv", "202512ccr.csv"):
        s5 = read_supply(os.path.join(RAW, "emt_supply", f))
        m5, _ = daily_metrics(s5)
        m5["wd"] = pd.to_datetime(m5.date).dt.day_of_week
        m5 = m5[m5.wd.isin([1, 2]) & (m5.TipoDiaMo == "LA")]
        m5["emt_day_type"] = m5.date.map(lambda x: emt.loc[x].TipoDiaEs)
        m5["emt_season"] = m5.date.map(lambda x: emt.loc[x].TemporadaTG)
        d25[f] = m5
    F["tue_wed_2025"] = {
        f: v[
            [
                "date",
                "supply_lines",
                "sum_line_peaks",
                "bus_hours",
                "network_peak_buses",
                "emt_day_type",
                "emt_season",
            ]
        ].to_dict("records")
        for f, v in d25.items()
    }
    sep25 = d25["202509ccr.csv"]
    sep25 = sep25[(sep25.date >= "2025-09-16") & (sep25.emt_season == "IV")]
    nov25 = d25["202511ccr.csv"]
    nov25 = nov25[(nov25.date >= "2025-11-11") & (nov25.date <= "2025-11-26")]
    F["seasonal_check_2025"] = {
        "late_sep_2025_dates": sep25.date.tolist(),
        "late_sep_2025_sum_line_peaks_median": float(sep25.sum_line_peaks.median()),
        "late_sep_2025_bus_hours_median": float(sep25.bus_hours.median()),
        "mid_nov_2025_dates": nov25.date.tolist(),
        "mid_nov_2025_sum_line_peaks_median": float(nov25.sum_line_peaks.median()),
        "mid_nov_2025_bus_hours_median": float(nov25.bus_hours.median()),
    }
    sc = F["seasonal_check_2025"]
    sc["nov_over_late_sep_peaks_pct"] = round(
        100
        * (
            sc["mid_nov_2025_sum_line_peaks_median"]
            / sc["late_sep_2025_sum_line_peaks_median"]
            - 1
        ),
        2,
    )
    sc["nov_over_late_sep_bus_hours_pct"] = round(
        100
        * (
            sc["mid_nov_2025_bus_hours_median"] / sc["late_sep_2025_bus_hours_median"]
            - 1
        ),
        2,
    )
    # same lines, line by line: last regular Wed of Sep 2025 against a mid-Nov 2025 Wed
    s5 = read_supply(os.path.join(RAW, "emt_supply", "202509ccr.csv"))
    n5 = read_supply(os.path.join(RAW, "emt_supply", "202511ccr.csv"))
    a = s5[s5.date == "2025-09-24"].groupby("Linea").n.max()
    b = n5[n5.date == "2025-11-19"].groupby("Linea").n.max()
    j = pd.concat([a.rename("sep"), b.rename("nov")], axis=1)
    both = j.dropna()
    sc["line_level_2025-09-24_vs_2025-11-19"] = {
        "lines_both": int(len(both)),
        "only_sep": sorted(j[j.nov.isna()].index.tolist()),
        "only_nov": sorted(j[j.sep.isna()].index.tolist()),
        "same_peak": int((both.sep == both.nov).sum()),
        "differ_by_1": int(((both.sep - both.nov).abs() == 1).sum()),
        "differ_by_2_or_more": int(((both.sep - both.nov).abs() >= 2).sum()),
        "sum_sep": int(both.sep.sum()),
        "sum_nov": int(both.nov.sum()),
    }

    # E. line sets and the average-km screen under the recommended pair
    act = trips[trips.service_id.isin(["LA", "LJ"])]
    gk = (
        act.groupby("route_id")
        .agg(
            daily_km=("km", "sum"),
            trips=("trip_id", "size"),
            blocks=("block_id", "nunique"),
        )
        .reset_index()
    )
    gk = gk.merge(routes[["route_id", "route_short_name"]], on="route_id", how="left")
    pk = lp26[lp26.date == SUPPLY_REF].set_index("Linea").n.rename("peak_buses_supply")
    pk_prev = (
        lp26[lp26.date == "2026-09-29"]
        .set_index("Linea")
        .n.rename("peak_buses_2026-09-29")
    )
    med = (
        lp26[lp26.date.isin(late.date)]
        .groupby("Linea")
        .n.median()
        .rename("peak_median_late_sep")
    )
    L = (
        gk.merge(pk, left_on="route_id", right_index=True, how="outer")
        .merge(pk_prev, left_on="route_id", right_index=True, how="left")
        .merge(med, left_on="route_id", right_index=True, how="left")
    )
    L["in_gtfs"] = L.daily_km.notna()
    L["in_supply"] = L.peak_buses_supply.notna()
    L["km_per_bus_day"] = L.daily_km / L.peak_buses_supply
    L.sort_values("route_id").assign(
        raw_file="pipeline/evidence/data_raw/emt_gtfs/transitemt.zip; pipeline/evidence/data_raw/emt_supply/2026busoferta.zip",
        **{
            "class": "D: timetable km per line and supply peaks computed from the raw files"
        },
    ).to_csv(os.path.join(RES, "reference_day_line_check.csv"), index=False)
    F["line_sets"] = {
        "gtfs_lines": int(L.in_gtfs.sum()),
        "supply_lines": int(L.in_supply.sum()),
        "both": int((L.in_gtfs & L.in_supply).sum()),
        "gtfs_only": L[L.in_gtfs & ~L.in_supply][
            ["route_id", "route_short_name", "daily_km", "trips"]
        ]
        .round(1)
        .to_dict("records"),
        "supply_only": L[~L.in_gtfs & L.in_supply][
            ["route_id", "peak_buses_supply"]
        ].to_dict("records"),
    }
    B = L[L.in_gtfs & L.in_supply]
    F["network_totals"] = {
        "gtfs_service_km_all_lines": round(float(L.daily_km.sum()), 1),
        "gtfs_service_km_matched_lines": round(float(B.daily_km.sum()), 1),
        "sum_line_peaks_matched": int(B.peak_buses_supply.sum()),
        "avg_km_per_peak_bus": round(
            float(B.daily_km.sum() / B.peak_buses_supply.sum()), 1
        ),
    }
    F["avg_km_screen"] = {
        "lines": int(len(B)),
        "le_300km_per_bus": int((B.km_per_bus_day <= 300).sum()),
        "gt_300": int((B.km_per_bus_day > 300).sum()),
        "le_240km_per_bus": int((B.km_per_bus_day <= 240).sum()),
        "gt_240": int((B.km_per_bus_day > 240).sum()),
        "lines_gt_300": B[B.km_per_bus_day > 300][
            ["route_short_name", "daily_km", "peak_buses_supply", "km_per_bus_day"]
        ]
        .round(1)
        .to_dict("records"),
        "median_km_per_bus": round(float(B.km_per_bus_day.median()), 1),
    }
    F["proxy_day_vs_neighbours_line_level"] = {
        "lines_peak_differs_from_2026-09-29": int(
            (B.peak_buses_supply != B["peak_buses_2026-09-29"]).sum()
        ),
        "lines_peak_differs_from_late_sep_median_by_2_or_more": int(
            ((B.peak_buses_supply - B.peak_median_late_sep).abs() >= 2).sum()
        ),
    }
    # F. depot code carried by linesemt.csv (written by src_madrid_profile.py), totals per code on the reference pair
    dep_path = os.path.join(RES, "lines_depot_codes.csv")
    if os.path.exists(dep_path):
        dep = pd.read_csv(dep_path, dtype=str)[["line", "depo_latest", "depo_all"]]
        G = L[L.in_gtfs].merge(dep, left_on="route_id", right_on="line", how="left")
        G["peak_for_total"] = G.peak_buses_supply.fillna(
            1
        )  # the two lines without supply record: 1 bus each (proxy)
        agg = (
            G.groupby("depo_latest")
            .agg(
                lines=("route_id", "size"),
                peak_buses=("peak_for_total", "sum"),
                daily_km=("daily_km", "sum"),
                lines_with_changed_code=(
                    "depo_all",
                    lambda x: int(x.str.contains("|", regex=False).sum()),
                ),
            )
            .reset_index()
        )
        agg["share_of_buses_pct"] = (100 * agg.peak_buses / agg.peak_buses.sum()).round(
            1
        )
        agg["daily_km"] = agg.daily_km.round(0)
        F["depot_code_totals_reference_pair"] = agg.to_dict("records")
        F["depot_code_lines_without_code"] = int(G.depo_latest.isna().sum())
    with open(
        os.path.join(RES, "reference_day_facts.json"), "w", encoding="utf-8"
    ) as f:
        json.dump(F, f, indent=1, ensure_ascii=False, default=str)
    print(json.dumps(F, indent=1, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
