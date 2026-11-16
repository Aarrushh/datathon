"""Build the simulation PROTOTYPE: one self-contained HTML with its data pack embedded.

This is a structure preview, not a result. The pack has the same shape the final one will have
(file1..file4 with the brief's column names, plus simulation tables), so the page will not change
when the real files arrive from the notebooks; only this builder is replaced by NB4.

What the numbers are:
  real, not yet gate-checked : line list, daily km, peak buses, km per bus, service hours (team dataset);
                               route shapes (EMT timetable feed); depot coordinates, 31 Dec 2025 fleet,
                               zero-emission lines at baseline, emission factors (Gate A research files)
  prototype rule             : every line Standard; nearest depot, no capacity cap; depot-led ranking;
                               S1 years in five equal bands; S0 at the unadjusted 2021-2025 pace;
                               constant fleet; capex = electric bus purchases only
  sample                     : depot connection MW; all peer-city values

Run:  pipeline/.venv/Scripts/python.exe -I pipeline/presentation/build_prototype.py
"""
raise SystemExit("Superseded by build_simulation.py: template.html now expects the real data pack (Files 1-4 and the day simulation).")

import csv
import datetime
import io
import json
import math
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PIPE = ROOT / "pipeline"
TEMPLATE = Path(__file__).with_name("template.html")
OUT = ROOT / "output" / "simulation" / "Madrid_Simulation_Prototype.html"

# ---- the brief's fixed parameters (standard bus)
KWH_KM, RANGE_KM, CHARGER_KW, WINDOW_H, EFF = 1.30, 300, 100, 7, 0.90
CNG_KG_KM, BUS_EUR, DAYS = 0.45, 615_000, 365
# ---- Gate A research values, not yet checked by the gate reviewer
F_CNG = 2.787   # kg CO2e per kg CNG, tank-to-wheel (pipeline/research/emission_factors.csv, MITECO)
F_EL = 0.1084   # t CO2e per MWh generated, Spain 2025 (pipeline/research/emission_factors.csv, REE)
BASE = {"total": 2210, "bev": 452, "h2": 10, "cng": 1748}   # 31 Dec 2025 (research/fleet_history_crosscheck.csv)
ZE_2020 = 81                                                 # zero-emission buses at 31 Dec 2020 (same file)
DEPOTS = [  # name, lat, lon (pipeline/data_raw/depots_geocode), buses in 2021 (brief)
    ("Carabanchel", 40.3705869, -3.7245386, 458),
    ("Fuencarral", 40.4796108, -3.6833299, 486),
    ("La Elipa", 40.4199948, -3.6488166, 314),
    ("Entrevías", 40.3741758, -3.6772452, 399),
    ("Sanchinarro", 40.4846471, -3.6473877, 438),
]
SAMPLE_CONNECTION_SHARE = 0.25   # sample: a quarter of the 2021 bus count could charge at once at 100 kW
YEARS = list(range(2026, 2036))
LAT0, LON0 = 40.42, -3.70
KX, KY = math.cos(math.radians(LAT0)) * 111_320, 110_540


def proj(lat, lon):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)


def hours(text):
    h, m = text.split(":")[:2]
    return int(h) + int(m) / 60


def simplify(pts, tol):
    """Douglas-Peucker on projected metres."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]
        bx, by = pts[b]
        dx, dy = bx - ax, by - ay
        d2 = dx * dx + dy * dy
        imax, dmax = -1, 0.0
        for i in range(a + 1, b):
            px, py = pts[i]
            if d2 == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / d2))
                d = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
            if d > dmax:
                imax, dmax = i, d
        if dmax > tol and imax > 0:
            keep[imax] = True
            stack.append((a, imax))
            stack.append((imax, b))
    return [p for p, k in zip(pts, keep) if k]


def length_km(pts):
    return sum(math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]) for i in range(1, len(pts))) / 1000


# ------------------------------------------------------------------ inputs
rows = list(csv.DictReader(open(ROOT / "FINAL BUSSES DATASET.csv", encoding="utf-8-sig")))
ze_routes = set()
ze_file = PIPE / "research" / "ze_lines_2025.csv"
if ze_file.exists():
    for r in csv.DictReader(open(ze_file, encoding="utf-8-sig")):
        if (r.get("route_id") or "").strip():
            ze_routes.add(r["route_id"].strip())

gtfs = zipfile.ZipFile(PIPE / "data_raw" / "emt_gtfs" / "gtfs_emt.zip")


def table(name):
    return csv.DictReader(io.TextIOWrapper(gtfs.open(name), encoding="utf-8-sig"))


votes = defaultdict(Counter)
for t in table("trips.txt"):
    votes[(t["route_id"], t["direction_id"])][t["shape_id"]] += 1
wanted = {k: c.most_common(1)[0][0] for k, c in votes.items()}
need = set(wanted.values())
raw = defaultdict(list)
for s in table("shapes.txt"):
    if s["shape_id"] in need:
        raw[s["shape_id"]].append((int(s["shape_pt_sequence"]), float(s["shape_pt_lat"]), float(s["shape_pt_lon"])))
shape = {sid: [proj(lat, lon) for _, lat, lon in sorted(p)] for sid, p in raw.items()}

depot_xy = {name: proj(lat, lon) for name, lat, lon, _ in DEPOTS}

# ------------------------------------------------------------------ File 2 (prototype)
lines, sim_lines, no_shape = [], {}, []
for r in rows:
    rid, lid = r["route_id"], r["route_short_name"]
    km, peak = float(r["daily_service_km"]), int(float(r["peak_buses_used"]))
    kpb = km / peak
    a = shape.get(wanted.get((rid, "0"), ""), [])
    b = shape.get(wanted.get((rid, "1"), ""), [])
    if not a and b:
        a, b = b, []
    if not a:
        no_shape.append(lid)
    ends = [a[0], a[-1]] if a else []
    depot = min(depot_xy, key=lambda d: sum(math.hypot(e[0] - depot_xy[d][0], e[1] - depot_xy[d][1]) for e in ends)) if ends else DEPOTS[0][0]
    first, last = hours(r["first_departure"]), hours(r["last_arrival"])
    span = max(0.5, last - first)
    energy = kpb * KWH_KM
    avoided = km * DAYS * (CNG_KG_KM * F_CNG - KWH_KM / EFF * F_EL) / 1000
    lines.append({
        "route_id": rid, "line_id": lid, "daily_km": round(km, 1), "peak_buses": peak, "km_per_bus_day": round(kpb, 1),
        "bus_type": "Standard", "energy_kwh_bus_day": round(energy, 1),
        "charging_strategy": "Depot" if kpb <= RANGE_KM else "Opportunity",
        "depot_name": depot, "co2_avoided_t_year": round(avoided, 1), "ze_base": rid in ze_routes,
    })
    flat = lambda pts: [int(round(v)) for p in simplify(pts, 12) for v in p]
    sim_lines[lid] = {
        "n": r["route_long_name"], "t": r["line_type"], "f": round(first, 3), "l": round(last, 3),
        "v": round(min(22, max(8, km / (peak * span * 0.8))), 1),
        "a": flat(a), "b": flat(b),
    }

total_km = sum(l["daily_km"] for l in lines)
total_peak = sum(l["peak_buses"] for l in lines)
reserve = BASE["total"] / total_peak   # buses owned per bus in peak service

# ------------------------------------------------------------------ File 3 (prototype)
file3 = []
for name, lat, lon, b2021 in DEPOTS:
    mine = [l for l in lines if l["depot_name"] == name]
    buses = sum(l["peak_buses"] for l in mine)
    night = sum(l["peak_buses"] * l["energy_kwh_bus_day"] for l in mine) / 1000
    managed = night / (WINDOW_H * EFF)
    conn = round(SAMPLE_CONNECTION_SHARE * b2021 * CHARGER_KW / 1000, 1)
    file3.append({
        "depot_name": name, "latitude": round(lat, 6), "longitude": round(lon, 6),
        "n_lines_assigned": len(mine), "buses_assigned": buses, "night_energy_mwh": round(night, 2),
        "peak_mw_unmanaged": round(buses * CHARGER_KW / 1000, 2), "peak_mw_managed": round(managed, 2),
        "connection_mw_estimate": conn, "connection_evidence": "Estimated",
        "readiness_status": "Ready" if managed <= conn else "Upgrade" if managed <= 1.5 * conn else "Critical",
        "conversion_year": None,
    })

# ------------------------------------------------------------------ ranking and years (prototype rule)
order = {"Ready": 0, "Upgrade": 1, "Critical": 2}
depot_rank = {d["depot_name"]: i for i, d in enumerate(sorted(file3, key=lambda d: (order[d["readiness_status"]], d["peak_mw_managed"] / d["connection_mw_estimate"])))}
ranked = sorted(lines, key=lambda l: (not l["ze_base"], depot_rank[l["depot_name"]], -l["co2_avoided_t_year"] / l["peak_buses"]))
to_convert = sum(l["peak_buses"] for l in ranked if not l["ze_base"])
done = 0
for i, l in enumerate(ranked, 1):
    l["priority_rank"] = i
    if l["ze_base"]:
        l["electrification_year"] = 2025
    else:
        l["electrification_year"] = 2026 + min(4, int(5 * done / to_convert))
        done += l["peak_buses"]
for d in file3:
    d["conversion_year"] = max(l["electrification_year"] for l in lines if l["depot_name"] == d["depot_name"])

# ------------------------------------------------------------------ fleet ledgers (prototype rule)
pace = (BASE["bev"] + BASE["h2"] - ZE_2020) / 5   # unadjusted 2021-2025 pace, zero-emission buses per year
ledger = {0: {2025: BASE["bev"]}, 1: {2025: BASE["bev"]}}
for y in YEARS:
    ledger[0][y] = min(BASE["total"] - BASE["h2"], round(BASE["bev"] + pace * (y - 2025)))
    cng = round(BASE["cng"] * max(0, 2030 - y) / 5)
    ledger[1][y] = BASE["total"] - BASE["h2"] - cng

s0_year, need_buses = {}, 0.0
for l in ranked:
    need_buses += l["peak_buses"] * reserve
    if l["ze_base"]:
        s0_year[l["line_id"]] = 2025
    else:
        s0_year[l["line_id"]] = next((y for y in YEARS if ledger[0][y] >= need_buses), None)
conv = {0: s0_year, 1: {l["line_id"]: l["electrification_year"] for l in lines}}


def co2(e_km_day):
    el = e_km_day * DAYS * KWH_KM / EFF / 1000
    cng = (total_km - e_km_day) * DAYS * CNG_KG_KM / 1000
    return el, cng, cng * F_CNG + el * F_EL


base_e_km = sum(l["daily_km"] for l in lines if l["ze_base"])
file4 = []
for scen in (0, 1):
    for y in YEARS:
        bev = ledger[scen][y]
        e_km = sum(l["daily_km"] for l in lines if (conv[scen][l["line_id"]] or 9999) <= y)
        el, cng_t, tco2 = co2(e_km)
        file4.append({
            "year": y, "scenario": scen, "fleet_total": BASE["total"], "n_bev": bev, "n_h2": BASE["h2"],
            "n_cng": BASE["total"] - bev - BASE["h2"], "ze_share_pct": round(100 * (bev + BASE["h2"]) / BASE["total"], 1),
            "electricity_mwh": round(el, 0), "cng_t": round(cng_t, 0), "co2_t": round(tco2, 0),
            "co2_avoided_t": round(co2(base_e_km)[2] - tco2, 0),
            "capex_meur": round((bev - ledger[scen][y - 1]) * BUS_EUR / 1e6, 1),
        })

# ------------------------------------------------------------------ depot night load (22:00 to 07:00, 15-minute steps)
STEPS = [22 + i * 0.25 for i in range(37)]


def load_curves(selected):
    un, ma = [0.0] * len(STEPS), [0.0] * len(STEPS)
    energy = sum(l["peak_buses"] * l["energy_kwh_bus_day"] for l in selected) / 1000
    for i, t in enumerate(STEPS):
        if 23 <= t < 30:
            ma[i] = energy / (WINDOW_H * EFF)
        for l in selected:
            if 23 <= t < 23 + l["energy_kwh_bus_day"] / EFF / CHARGER_KW:
                un[i] += l["peak_buses"] * CHARGER_KW / 1000
    return {"u": [round(v, 2) for v in un], "m": [round(v, 2) for v in ma]}


depot_load = {"full": {d[0]: load_curves([l for l in lines if l["depot_name"] == d[0]]) for d in DEPOTS}}
for scen in (0, 1):
    depot_load[str(scen)] = {}
    for y in YEARS:
        depot_load[str(scen)][str(y)] = {
            d[0]: load_curves([l for l in lines if l["depot_name"] == d[0] and (conv[scen][l["line_id"]] or 9999) <= y]) for d in DEPOTS
        }

# ------------------------------------------------------------------ File 1 (Madrid derived, peers are samples)
ref_date = rows[0]["gtfs_date"]
ref_date = f"{ref_date[:4]}-{ref_date[4:6]}-{ref_date[6:]}"
file1 = [{
    "city": "Madrid", "operator": "EMT Madrid", "reference_date": ref_date, "n_bus_lines": len(lines),
    "daily_bus_km": round(total_km, 0), "fleet_total": BASE["total"], "ze_fleet": BASE["bev"] + BASE["h2"],
    "ze_share_pct": round(100 * (BASE["bev"] + BASE["h2"]) / BASE["total"], 1), "fleet_data_year": 2025,
    "ze_target_year": None, "charging_model": "Depot", "energy_full_bev_mwh_day": round(total_km * 1.30 / 1000, 1),
    "grid_co2_g_kwh": round(F_EL * 1000, 1), "source_urls": "pending", "_sample": False,
}]
for city, op, n, km, fleet, ze, target, model, grid in [
    ("Helsinki", "HSL", 300, 250000, 1500, 600, 2030, "Mixed", 50),
    ("Berlin", "BVG", 150, 300000, 1500, 300, 2030, "Depot", 350),
    ("Brussels", "STIB/MIVB", 50, 100000, 800, 150, 2035, "Depot", 150),
    ("Paris", "Former RATP network", 300, 500000, 4500, 1000, None, "Depot", 50),
]:
    file1.append({
        "city": city, "operator": op, "reference_date": None, "n_bus_lines": n, "daily_bus_km": km, "fleet_total": fleet,
        "ze_fleet": ze, "ze_share_pct": round(100 * ze / fleet, 1), "fleet_data_year": 2025, "ze_target_year": target,
        "charging_model": model, "energy_full_bev_mwh_day": round(km * 1.30 / 1000, 1), "grid_co2_g_kwh": grid,
        "source_urls": "sample", "_sample": True,
    })

# ------------------------------------------------------------------ pack
F2_COLS = ["line_id", "daily_km", "peak_buses", "km_per_bus_day", "bus_type", "energy_kwh_bus_day", "charging_strategy",
           "depot_name", "priority_rank", "electrification_year", "co2_avoided_t_year"]
pack = {
    "meta": {
        "prototype": True,
        "built": datetime.datetime.now().strftime("%d %b %Y, %H:%M"),
        "timetable_date": ref_date, "supply_date": rows[0]["supply_date"],
        "params": {"kwh_km": KWH_KM, "range_km": RANGE_KM, "charger_kw": CHARGER_KW, "window_h": WINDOW_H, "eff": EFF,
                   "cng_kg_km": CNG_KG_KM, "bus_eur": BUS_EUR, "f_cng": F_CNG, "f_el": F_EL},
        "baseline": BASE, "s0_pace": round(pace, 1), "reserve_factor": round(reserve, 3),
        "lines_without_shape": no_shape,
        "provenance": {
            "real": [
                "Line list, daily km, peak buses, km per bus and service hours: the team's current line dataset (232 lines, timetable of " + ref_date + ", supply of " + rows[0]["supply_date"] + ").",
                "Route shapes: EMT timetable feed downloaded at Gate A.",
                "Depot locations, the 31 Dec 2025 fleet (2,210 buses: 452 electric, 10 hydrogen, 1,748 CNG) and the lines already zero-emission: Gate A research files.",
                "Emission factors: 2.787 kg CO2e per kg CNG (MITECO) and 0.1084 t CO2e per MWh (Red Eléctrica, 2025), from Gate A research.",
                "None of these has passed the gate reviewer yet.",
            ],
            "rule": [
                "Every line is treated as a Standard bus.",
                "Each line goes to its nearest depot, with no capacity cap.",
                "Lines above range are labelled Opportunity pending the real rule.",
                "Ranking: lines already zero-emission first, then depot by depot (most ready first), by CO2 avoided per bus.",
                "S1 converts the remaining lines in five equal bands, 2026 to 2030. S0 follows the unadjusted 2021-2025 pace of " + f"{pace:.1f}" + " buses a year.",
                "Fleet size is held constant; capex counts electric bus purchases only.",
                "Bus positions are an illustrative flow along each route, not the real duty schedule.",
            ],
            "sample": [
                "Depot connection capacity: a quarter of each depot's 2021 bus count at 100 kW. This decides every readiness colour shown.",
                "All values for Helsinki, Berlin, Brussels and Paris.",
            ],
        },
    },
    "file1": file1,
    "file2": [{c: l[c] for c in F2_COLS} for l in lines],
    "file3": file3,
    "file4": file4,
    "sim": {
        "lines": sim_lines,
        "s0_year": s0_year,
        "ze_base": [l["line_id"] for l in lines if l["ze_base"]],
        "depots": {name: [int(round(v)) for v in depot_xy[name]] for name in depot_xy},
        "load_steps": STEPS,
        "depot_load": depot_load,
    },
}

html = TEMPLATE.read_text(encoding="utf-8").replace("__PACK__", json.dumps(pack, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html, encoding="utf-8")

print(f"lines {len(lines)} | daily km {total_km:,.0f} | peak buses {total_peak} | reserve factor {reserve:.3f}")
print(f"zero-emission at baseline: {sum(l['ze_base'] for l in lines)} lines, {sum(l['peak_buses'] for l in lines if l['ze_base'])} peak buses")
print(f"over range (Standard): {sum(l['charging_strategy'] != 'Depot' for l in lines)} lines | without shape: {no_shape}")
for d in file3:
    print(f"  {d['depot_name']:<12} lines {d['n_lines_assigned']:>3} buses {d['buses_assigned']:>4} night {d['night_energy_mwh']:>6.1f} MWh "
          f"unmanaged {d['peak_mw_unmanaged']:>5.1f} MW managed {d['peak_mw_managed']:>5.1f} MW sample connection {d['connection_mw_estimate']:>5.1f} -> {d['readiness_status']} ({d['conversion_year']})")
for f in file4:
    if f["year"] in (2026, 2030, 2035):
        print(f"  S{f['scenario']} {f['year']}: ZE {f['ze_share_pct']}% bev {f['n_bev']} cng {f['n_cng']} elec {f['electricity_mwh']:,.0f} MWh co2 {f['co2_t']:,.0f} t avoided {f['co2_avoided_t']:,.0f} t capex {f['capex_meur']} M")
print(f"S0 lines converted by 2035: {sum(1 for v in s0_year.values() if v)} of {len(lines)}")
print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.2f} MB)")
