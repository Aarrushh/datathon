"""Gate A check: raw downloads (size, sha256), GTFS contents, outputs exist with columns."""

import csv, hashlib, os, sys, zipfile, io, json
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = os.path.join(ROOT, "pipeline")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def resolve(lp):
    for base in (ROOT, P, os.path.join(P, "evidence", "data_raw")):
        c = os.path.normpath(os.path.join(base, lp))
        if os.path.exists(c):
            return c
    return None


out = {}
for src in ("SOURCES.csv", "SOURCES_peers.csv"):
    df = pd.read_csv(os.path.join(P, "evidence", "data_raw", src), dtype=str)
    res = []
    for _, r in df.iterrows():
        lp = r.get("local_path")
        p = resolve(lp) if isinstance(lp, str) else None
        if p is None:
            res.append((lp, "missing"))
            continue
        b = os.path.getsize(p)
        s = sha(p)
        ok_b = str(b) == str(r["bytes"]).split(".")[0]
        ok_s = s == str(r["sha256"]).strip().lower()
        res.append(
            (
                lp,
                "ok"
                if ok_b and ok_s
                else f"MISMATCH bytes={b} vs {r['bytes']} sha_ok={ok_s}",
            )
        )
    bad = [x for x in res if x[1] != "ok"]
    print(f"{src}: {len(res)} rows, {len(res) - len(bad)} ok")
    for x in bad:
        print("   ", x)

# GTFS contents
std = ["agency.txt", "stops.txt", "routes.txt", "trips.txt", "stop_times.txt"]
for z in ("transitemt.zip", "gtfs_emt.zip"):
    zp = os.path.join(P, "evidence", "data_raw", "emt_gtfs", z)
    with zipfile.ZipFile(zp) as zf:
        names = zf.namelist()
        print(z, "files:", names)
        print("   missing standard:", [s for s in std if s not in names])
        cal = pd.read_csv(zf.open("calendar.txt"), dtype=str)
        print(
            "   calendar rows",
            len(cal),
            "start",
            cal.start_date.min(),
            "end",
            cal.end_date.max(),
        )
        fi = (
            pd.read_csv(zf.open("feed_info.txt"), dtype=str)
            if "feed_info.txt" in names
            else None
        )
        if fi is not None:
            print("   feed_info:", fi.to_dict("records"))

# outputs and columns
need = {
    "evidence/tables/depots.csv": "depot_name,status,address,latitude,longitude,geocode_method,buses_2021,lines_2021,chargers_reported,chargers_kind,charger_kw_if_stated,chargers_as_of,chargers_url,chargers_quote,electric_buses_based,electric_buses_url,connection_mw_direct,connection_mw_kind,connection_url,connection_quote,capacity_buses_if_published,notes",
    "evidence/tables/grid_nodes.csv": "depot_name,distributor,node_name,voltage_kv,spare_capacity_mw,distance_km,published_date,source_url,notes",
    "evidence/tables/depot_line_evidence.csv": "line_id,depot_name,source_url,quote,date,reliability",
    "evidence/tables/emission_factors.csv": "factor,value,unit,boundary,year,source_url,quote,class",
    "evidence/tables/fleet_published_totals.csv": "as_of_date,total_buses,electric,hydrogen,cng,other,source_name,source_url,quote",
    "evidence/tables/announced_plans.csv": "published_date,item,n_buses,technology,bus_size,expected_delivery_year,value_eur,source_url,quote",
    "evidence/tables/articulated_lines.csv": "line_id,evidence,source_url,quote,date,reliability",
    "evidence/tables/ze_lines_2025.csv": "line_id,technology,source_url,quote,date,reliability",
    "evidence/tables/unit_costs.csv": "item,value_eur,unit,what_is_included,year,source_url,quote,class",
    "evidence/tables/peers.csv": "city,field,value,as_of,class,source_url,quote,notes",
    "evidence/tables/peer_lessons.csv": "city,lesson,what_happened,source_url,transferable_to_madrid_because,limits",
    "evidence/data_raw/SOURCES.csv": "source_id,name,landing_url,file_url,local_path,bytes,sha256,downloaded_utc,period_covered,licence_note,notes",
    "evidence/data_raw/SOURCES_peers.csv": "city,landing_url,file_url,local_path,bytes,sha256,downloaded_utc,feed_valid_from,feed_valid_to,licence_note,notes",
}
for f, cols in need.items():
    p = os.path.join(P, f)
    if not os.path.exists(p):
        print("MISSING", f)
        continue
    df = pd.read_csv(p, dtype=str)
    miss = [c for c in cols.split(",") if c not in df.columns]
    print(f"{f}: rows={len(df)} missing_cols={miss}")
for f in [
    "evidence/tables/data_profile.md",
    "evidence/tables/reference_day.md",
    "evidence/tables/electricity_factor.md",
    "evidence/tables/las_tablas.md",
    "evidence/tables/depot_findings.md",
    "evidence/tables/hydrogen_baseline.md",
    "evidence/tables/fleet_findings.md",
    "evidence/tables/peer_feed_notes.md",
    "evidence/tables/peer_findings.md",
]:
    p = os.path.join(P, f)
    print(
        f,
        "exists" if os.path.exists(p) else "MISSING",
        os.path.getsize(p) if os.path.exists(p) else "",
    )
cols = "variable,value_or_range,class,evidence_url,why_it_matters,sensitivity_check,model,status".split(
    ","
)
for f in os.listdir(os.path.join(P, "register", "assumptions")):
    df = pd.read_csv(os.path.join(P, "register", "assumptions", f), dtype=str)
    print(
        "assumptions", f, len(df), "missing", [c for c in cols if c not in df.columns]
    )
