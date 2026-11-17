"""src-madrid: independent re-check of the headline numbers quoted in the research notes.

Run from the project root:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/madrid/src_madrid_verify.py
Uses only the standard library (csv, zipfile, json, math) so it does not share code paths with
src_madrid_profile.py / src_madrid_refday.py (pandas). Read-only on pipeline/evidence/data_raw.
Writes pipeline/evidence/tables/src_madrid_verify.json and prints it.
Downloads are untrusted data: parsed as text only, nothing is executed.
"""

import csv
import datetime as dt
import io
import json
import math
import os
import zipfile
from collections import defaultdict

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
RAW = os.path.join(ROOT, "pipeline", "evidence", "data_raw")
OUT = os.path.join(ROOT, "pipeline", "evidence", "tables", "src_madrid_verify.json")
GTFS_REF = "2026-11-18"
SUPPLY_REF = "2026-09-30"
WD = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def zrows(z, name):
    with z.open(name) as f:
        for row in csv.DictReader(
            io.TextIOWrapper(f, encoding="utf-8-sig", newline="")
        ):
            yield {(k or "").strip(): (v or "").strip() for k, v in row.items()}


def hav(lat1, lon1, lat2, lon2):
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(a))


def secs(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)


def gtfs_check(fname, dates):
    R = {}
    with zipfile.ZipFile(os.path.join(RAW, "emt_gtfs", fname)) as z:
        R["members_dated"] = {
            i.filename: "%04d-%02d-%02d" % i.date_time[:3] for i in z.infolist()
        }
        cal = list(zrows(z, "calendar.txt"))
        cd = list(zrows(z, "calendar_dates.txt"))
        routes = {r["route_id"]: r for r in zrows(z, "routes.txt")}
        trips = list(zrows(z, "trips.txt"))
        # shape length two ways: last shape_dist_traveled, and geodesic sum over the points
        pts = defaultdict(list)
        for r in zrows(z, "shapes.txt"):
            pts[r["shape_id"]].append(
                (
                    int(r["shape_pt_sequence"]),
                    float(r["shape_pt_lat"]),
                    float(r["shape_pt_lon"]),
                    float(r["shape_dist_traveled"])
                    if r["shape_dist_traveled"]
                    else float("nan"),
                )
            )
        dist, geo = {}, {}
        for sid, p in pts.items():
            p.sort()
            dist[sid] = max(x[3] for x in p)
            geo[sid] = sum(
                hav(p[i][1], p[i][2], p[i + 1][1], p[i + 1][2])
                for i in range(len(p) - 1)
            )
        R["validity"] = [
            min(c["start_date"] for c in cal),
            max(c["end_date"] for c in cal),
        ]
        R["calendar_dates"] = [
            "%s:%s:%s" % (x["date"], x["service_id"], x["exception_type"]) for x in cd
        ]
        R["agency"] = list(zrows(z, "agency.txt"))
        ratios = sorted(geo[s] / dist[s] for s in dist if dist[s] > 0)
        R["shapes"] = len(dist)
        R["geodesic_over_shape_dist_min_median_max"] = [
            round(ratios[0], 4),
            round(ratios[len(ratios) // 2], 4),
            round(ratios[-1], 4),
        ]
        by_date = {}
        for d in dates:
            ymd = d.replace("-", "")
            wd = WD[dt.date.fromisoformat(d).weekday()]
            act = {
                c["service_id"]
                for c in cal
                if c["start_date"] <= ymd <= c["end_date"] and c[wd] == "1"
            }
            act |= {
                x["service_id"]
                for x in cd
                if x["date"] == ymd and x["exception_type"] == "1"
            }
            act -= {
                x["service_id"]
                for x in cd
                if x["date"] == ymd and x["exception_type"] == "2"
            }
            t = [x for x in trips if x["service_id"] in act]
            by_date[d] = {
                "in_validity": R["validity"][0] <= ymd <= R["validity"][1],
                "services": sorted(act),
                "trips": len(t),
                "routes": len({x["route_id"] for x in t}),
                "blocks": len({x["block_id"] for x in t}),
                "km_shape_dist": round(sum(dist[x["shape_id"]] for x in t) / 1000, 1),
                "km_geodesic": round(sum(geo[x["shape_id"]] for x in t) / 1000, 1),
            }
        R["by_date"] = by_date
        # reference-day detail
        ymd = GTFS_REF.replace("-", "")
        act = set(by_date[GTFS_REF]["services"])
        ref = {x["trip_id"]: x for x in trips if x["service_id"] in act}
        km_route = defaultdict(float)
        for x in ref.values():
            km_route[x["route_id"]] += dist[x["shape_id"]] / 1000
        R["ref_routes"] = {rid: round(v, 3) for rid, v in sorted(km_route.items())}
        R["ref_route_short_names"] = {
            rid: routes[rid]["route_short_name"] for rid in km_route
        }
        R["routes_total"] = len(routes)
        R["routes_not_active_on_ref"] = sorted(
            routes[r]["route_short_name"] for r in routes if r not in km_route
        )
        R["direction_ids_on_ref"] = sorted({x["direction_id"] for x in ref.values()})
        # are trips enumerated one by one (not headway templates)? first departure of every reference-day trip
        first = {}
        last = {}
        with z.open("stop_times.txt") as f:
            rd = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
            h = [c.strip() for c in next(rd)]
            it, isq, idp, iar = (
                h.index("trip_id"),
                h.index("stop_sequence"),
                h.index("departure_time"),
                h.index("arrival_time"),
            )
            for row in rd:
                tid = row[it]
                if tid not in ref:
                    continue
                s = int(row[isq])
                if tid not in first or s < first[tid][0]:
                    first[tid] = (s, row[idp].strip())
                if tid not in last or s > last[tid][0]:
                    last[tid] = (s, row[iar].strip())
        keys = {
            (ref[t]["route_id"], ref[t]["direction_id"], ref[t]["shape_id"], v[1])
            for t, v in first.items()
        }
        R["ref_trips_with_stop_times"] = len(first)
        R["ref_distinct_route_dir_shape_departure"] = len(keys)
        dep = sorted(secs(v[1]) for v in first.values())
        arr = sorted(secs(v[1]) for v in last.values())
        R["ref_first_departure"] = "%02d:%02d" % (dep[0] // 3600, dep[0] % 3600 // 60)
        R["ref_last_departure"] = "%02d:%02d" % (dep[-1] // 3600, dep[-1] % 3600 // 60)
        R["ref_last_arrival"] = "%02d:%02d" % (arr[-1] // 3600, arr[-1] % 3600 // 60)
        R["ref_trips_departing_at_or_after_24h"] = sum(1 for x in dep if x >= 86400)
        fr = list(zrows(z, "frequencies.txt"))
        R["frequencies_rows"] = len(fr)
        R["frequencies_rows_for_ref_trips"] = sum(1 for x in fr if x["trip_id"] in ref)
        span = [
            (secs(x["end_time"]) - secs(x["start_time"])) / float(x["headway_secs"])
            for x in fr
            if x["trip_id"] in ref and float(x["headway_secs"]) > 0
        ]
        span.sort()
        R["frequencies_window_over_headway_min_median_max"] = (
            [round(span[0], 3), round(span[len(span) // 2], 3), round(span[-1], 3)]
            if span
            else None
        )
    return R


def supply_check():
    R = {}
    with zipfile.ZipFile(os.path.join(RAW, "emt_supply", "2026busoferta.zip")) as z:
        name = z.infolist()[0].filename
        peak = defaultdict(lambda: defaultdict(int))  # date -> line -> max buses
        band = defaultdict(lambda: defaultdict(int))  # date -> band -> buses
        hours = defaultdict(int)
        dtype = {}
        n = 0
        with z.open(name) as f:
            rd = csv.reader(
                io.TextIOWrapper(f, encoding="utf-8-sig", newline=""), delimiter=";"
            )
            h = None
            for row in rd:
                if not row or not "".join(row).strip():
                    continue
                if h is None:
                    h = [c.strip().lower() for c in row]
                    continue
                r = dict(zip(h, row))
                d, ln, b, v = (
                    r["fechaser"][:10],
                    r["linea"].strip(),
                    int(r["codfranja"]),
                    int(r["numccreal"]),
                )
                n += 1
                if v > peak[d][ln]:
                    peak[d][ln] = v
                band[d][b] += v
                hours[d] += v
                dtype[d] = r["tipodiamo"].strip()
    R["rows"] = n
    R["date_range"] = [min(peak), max(peak)]
    R["n_dates"] = len(peak)
    days = {}
    for d in sorted(peak):
        if d >= "2026-09-14" and dt.date.fromisoformat(d).weekday() in (1, 2):
            days[d] = {
                "day_type": dtype[d],
                "lines": len(peak[d]),
                "sum_line_peaks": sum(peak[d].values()),
                "bus_hours": hours[d],
                "network_peak": max(band[d].values()),
                "network_peak_band": max(band[d], key=band[d].get),
                "bands": [min(band[d]), max(band[d])],
            }
    R["tue_wed_from_2026-09-14"] = days
    R["ref_line_peaks"] = dict(sorted(peak[SUPPLY_REF].items()))
    R["ref_peak_distribution"] = {
        "min": min(peak[SUPPLY_REF].values()),
        "max": max(peak[SUPPLY_REF].values()),
        "lines_with_1_bus": sum(1 for v in peak[SUPPLY_REF].values() if v == 1),
    }
    return R


def ridership_check():
    tot = defaultdict(int)
    lines = defaultdict(set)
    bands = set()
    with open(
        os.path.join(RAW, "emt_ridership", "2026demdialineafranjaanual.csv"),
        encoding="utf-8-sig",
        newline="",
    ) as f:
        rd = csv.reader(f, delimiter=";")
        next(rd)
        for d, ln, b, v in rd:
            tot[d] += int(float(v))
            lines[d].add(ln)
            bands.add(b)
    R = {
        "date_range": [min(tot), max(tot)],
        "n_dates": len(tot),
        "total_2026_to_date": sum(tot.values()),
        SUPPLY_REF: {"passengers": tot[SUPPLY_REF], "lines": len(lines[SUPPLY_REF])},
        "bands": sorted(bands),
    }
    y25 = 0
    with zipfile.ZipFile(
        os.path.join(RAW, "emt_ridership", "2019_2025_dem_linea_franja.zip")
    ) as z:
        with z.open("2025_dem_linea_franja.csv") as f:
            rd = csv.reader(
                io.TextIOWrapper(f, encoding="utf-8-sig", newline=""), delimiter=";"
            )
            next(rd)
            for row in rd:
                y25 += int(float(row[3]))
    R["total_2025"] = y25
    R["lines_on_ref_set"] = sorted(lines[SUPPLY_REF])
    return R


def fleet_check():
    seen = {}
    with open(
        os.path.join(RAW, "fleet", "vehicles.csv"), encoding="utf-8-sig", newline=""
    ) as f:
        lines = [x for x in f if x.strip()]
    rows = list(csv.DictReader(lines))
    cut = "2025-12-31"
    for r in rows:
        r = {k.strip(): (v or "").strip() for k, v in r.items()}
        if r["dateIni"][:10] <= cut <= r["dateEnd"][:10]:
            seen.setdefault(r["vehicleId"], set()).add(
                (r["fuelType"], r["typeCapacity"])
            )
    multi = sum(1 for v in seen.values() if len(v) > 1)
    fuel, typ, cross = defaultdict(int), defaultdict(int), defaultdict(int)
    for v in seen.values():
        f_, t_ = sorted(v)[0]
        fuel[f_] += 1
        typ[t_] += 1
        cross[f_ + "/" + t_] += 1
    return {
        "rows": len(rows),
        "active_2025-12-31": len(seen),
        "vehicles_with_conflicting_versions_on_cut": multi,
        "by_fuel": dict(sorted(fuel.items())),
        "by_typeCapacity": dict(sorted(typ.items())),
        "fuel_x_type": dict(sorted(cross.items())),
        "ze_share_pct": round(100 * (fuel["EL"] + fuel["H"]) / len(seen), 2),
    }


def ree_check():
    def val(fn, title):
        with open(os.path.join(RAW, "ree", fn), encoding="utf-8") as f:
            j = json.load(f)
        for it in j["included"]:
            if it["type"] == title:
                v = it["attributes"]["values"]
                return (
                    v[0]["value"],
                    v[0]["datetime"],
                    len(v),
                    j["data"]["attributes"].get("title"),
                    j["data"]["attributes"].get("last-update"),
                )
        raise KeyError(title)

    e = val("ree_2025_emisiones_nacional_year.json", "Total tCO2 eq.")
    f_ = val("ree_2025_emisiones_nacional_year.json", "tCO2 eq./MWh")
    g = val("ree_2025_estructura_generacion_nacional_year.json", "Generación total")
    return {
        "emissions_tco2eq": e[0],
        "generation_mwh": g[0],
        "factor_computed": e[0] / g[0],
        "factor_published": f_[0],
        "datetime": e[1],
        "values_in_series": e[2],
        "emissions_title": e[3],
        "generation_title": g[3],
        "emissions_last_update": e[4],
        "generation_last_update": g[4],
    }


def main():
    dates = [
        "2026-11-17",
        "2026-11-18",
        "2026-11-24",
        "2026-11-25",
        "2026-12-01",
        "2026-12-02",
        "2026-12-08",
        "2026-12-09",
        "2026-12-15",
        "2026-12-16",
        "2026-11-16",
        "2026-11-19",
        "2026-11-20",
        "2026-11-28",
        "2026-11-29",
    ]  # Mon, Thu, Fri, Sat, Sun of the winter timetable
    F = {
        "gtfs_transitemt": gtfs_check("transitemt.zip", dates),
        "gtfs_portal_copy": gtfs_check("gtfs_emt.zip", dates),
        "supply": supply_check(),
        "ridership": ridership_check(),
        "fleet": fleet_check(),
        "ree": ree_check(),
    }
    g, s = F["gtfs_transitemt"], F["supply"]
    gl, sl = set(g["ref_routes"]), set(s["ref_line_peaks"])
    F["line_match"] = {
        "gtfs_lines": len(gl),
        "supply_lines": len(sl),
        "both": len(gl & sl),
        "gtfs_only": {
            r: [g["ref_route_short_names"][r], g["ref_routes"][r]]
            for r in sorted(gl - sl)
        },
        "supply_only": sorted(sl - gl),
        "ridership_lines_not_in_gtfs": sorted(
            set(F["ridership"]["lines_on_ref_set"]) - gl
        ),
        "gtfs_lines_not_in_ridership": sorted(
            gl - set(F["ridership"]["lines_on_ref_set"])
        ),
    }
    kpb = {r: g["ref_routes"][r] / s["ref_line_peaks"][r] for r in gl & sl}
    F["avg_km_screen"] = {
        "lines": len(kpb),
        "gt_300": sorted(
            g["ref_route_short_names"][r] for r, v in kpb.items() if v > 300
        ),
        "n_gt_240": sum(1 for v in kpb.values() if v > 240),
        "network_km_per_peak_bus": round(
            sum(g["ref_routes"][r] for r in gl & sl)
            / sum(s["ref_line_peaks"][r] for r in gl & sl),
            1,
        ),
    }
    # line groups from linesemt.csv (grpLin of the latest row per line): km and peak buses per group on the reference pair
    grp = {}
    with open(
        os.path.join(RAW, "emt_lines", "linesemt.csv"), encoding="utf-8-sig", newline=""
    ) as f:
        for r in sorted(csv.DictReader(f), key=lambda x: x["dateIni"]):
            grp[r["line"].strip()] = r["grpLin"].strip()
    G = defaultdict(
        lambda: {
            "lines": 0,
            "km": 0.0,
            "peak_buses": 0,
            "lines_without_supply": 0,
            "labels": [],
        }
    )
    for r in sorted(gl):
        x = G[grp.get(r, "missing")]
        x["lines"] += 1
        x["km"] += g["ref_routes"][r]
        x["labels"].append(g["ref_route_short_names"][r])
        if r in sl:
            x["peak_buses"] += s["ref_line_peaks"][r]
        else:
            x["lines_without_supply"] += 1
    tot_km = sum(g["ref_routes"].values())
    for k, x in G.items():
        x["km"] = round(x["km"], 1)
        x["km_share_pct"] = round(100 * x["km"] / tot_km, 2)
        x["peak_share_pct"] = round(
            100 * x["peak_buses"] / sum(s["ref_line_peaks"].values()), 2
        )
        if x["lines"] > 20:
            x["labels"] = x["labels"][:5] + ["... %d lines" % x["lines"]]
    F["line_groups_on_reference_pair"] = dict(sorted(G.items()))
    same = {
        r
        for r in set(F["gtfs_portal_copy"]["ref_routes"]) & gl
        if abs(F["gtfs_portal_copy"]["ref_routes"][r] - g["ref_routes"][r]) < 0.01
    }
    F["two_feed_copies"] = {
        "routes_same_km": len(same),
        "routes_differing": sorted(
            set(F["gtfs_portal_copy"]["ref_routes"]) ^ gl | (gl - same)
        ),
    }
    for k in ("gtfs_transitemt", "gtfs_portal_copy"):
        F[k].pop("ref_routes")
        F[k].pop("ref_route_short_names")
    s.pop("ref_line_peaks")
    F["ridership"].pop("lines_on_ref_set")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(F, f, indent=1, ensure_ascii=False)
    print(json.dumps(F, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
