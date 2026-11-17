"""Build the simulation page from the gate-checked outputs: one self-contained HTML, data embedded.

Inputs (all produced by the notebooks, checked at gates A to D):
  pipeline/analysis/files/File_1.csv .. File_4.csv        the four mandatory files, shown as they are
  pipeline/analysis/handoff/route_shapes.geojson          route shapes (EMT timetable feed)
  pipeline/analysis/handoff/line_year_state.csv           technology of each line per scenario and year
  pipeline/analysis/handoff/lines_core.csv, nb1_lines_full.csv   line names, types, evidence notes
  pipeline/analysis/handoff/sim/duty_timeline.json        every vehicle duty of the reference weekday (NB4, M20)
  pipeline/analysis/handoff/sim/duty_battery.csv          which duties run short of battery
  pipeline/analysis/handoff/sim/depot_hourly_load.csv     depot night load per scenario, year and charging mode
  pipeline/analysis/handoff/las_tablas_whatif.csv         what-if: a depot at Las Tablas
  pipeline/analysis/handoff/file1_field_evidence.csv      evidence class of each benchmark value
  pipeline/register/assumptions_register.csv        counts only

Nothing is computed here except unit conversions, map projection and counts of rows.

Run:  pipeline/.venv/Scripts/python.exe -I pipeline/deliverables/page/build_simulation.py
"""

import csv
import datetime
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PIPE = ROOT / "pipeline"
HAND = PIPE / "analysis" / "handoff"
TEMPLATE = Path(__file__).with_name("template.html")
OUT = PIPE / "output" / "Madrid_Simulation.html"

LAT0, LON0 = 40.42, -3.70
KX, KY = math.cos(math.radians(LAT0)) * 111_320, 110_540
YEARS = list(range(2026, 2036))


def proj(lat, lon):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)


def typed(v):
    if v is None or v == "":
        return None
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    return v


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [
            {k: (v if k == "line_id" else typed(v)) for k, v in r.items()}
            for r in csv.DictReader(f)
        ]


def read_text(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def hours(text):
    h, m = str(text).split(":")[:2]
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


# ------------------------------------------------------------------ the four files, as delivered
file1 = read(PIPE / "analysis" / "files" / "File_1.csv")
file2 = read(PIPE / "analysis" / "files" / "File_2.csv")
file3 = read(PIPE / "analysis" / "files" / "File_3.csv")
file4 = read(PIPE / "analysis" / "files" / "File_4.csv")
for r in file2:
    r["line_id"] = str(r["line_id"])
params = json.load(open(HAND / "params.json", encoding="utf-8"))
std, art = params["BUS_TYPES"]["std12"], params["BUS_TYPES"]["art18"]

# evidence class of each benchmark value (file1_field_evidence.csv: city, field, class)
proxy_fields = defaultdict(set)
for r in read_text(HAND / "file1_field_evidence.csv"):
    if r["class"].strip().startswith("P"):
        for f in r["field"].split("/"):
            proxy_fields[r["city"]].add(f.strip())
for r in file1:
    r["_proxy"] = sorted(proxy_fields.get(r["city"], []))

# ------------------------------------------------------------------ lines: names, types, evidence notes
core = {str(r["line_id"]): r for r in read_text(HAND / "lines_core.csv")}
names = {
    str(r["route_short_name"]): r["route_long_name"]
    for r in read_text(HAND / "nb1_lines_full.csv")
}

state = defaultdict(dict)  # (scenario, line) -> {year: tech}
for r in read_text(HAND / "line_year_state.csv"):
    state[(int(r["scenario"]), r["line_id"])][int(r["year"])] = r["tech"]


def first_ze_year(scen, lid):
    ys = [y for y, t in state[(scen, lid)].items() if t != "CNG"]
    return min(ys) if ys else None


h2_lines = sorted({lid for (scen, lid), ys in state.items() if "H2" in ys.values()})

# ------------------------------------------------------------------ shapes and duties (NB4 day simulation)
timeline = json.load(open(HAND / "sim" / "duty_timeline.json", encoding="utf-8"))
geo = json.load(open(HAND / "route_shapes.geojson", encoding="utf-8"))
by_shape = {f["properties"]["shape_id"]: f for f in geo["features"]}
shapes, line_shapes = [], defaultdict(list)
for i, sid in enumerate(timeline["meta"]["shapes"]):
    f = by_shape[sid]
    pts = simplify([proj(lat, lon) for lon, lat in f["geometry"]["coordinates"]], 12)
    shapes.append([int(round(v)) for p in pts for v in p])
    line_shapes[str(f["properties"]["line_id"])].append(i)

short = {
    r["duty_id"]
    for r in read_text(HAND / "sim" / "duty_battery.csv")
    if r["flag"] == "short"
}
usable = timeline["meta"]["usable_kwh"]
duties, per_line = [], defaultdict(lambda: [0, 0])
for d in timeline["duties"]:
    lid = str(d["l"])
    per_line[lid][0] += 1
    per_line[lid][1] += d["id"] in short
    duties.append(
        {
            "l": lid,
            "d": d["d"],
            "u": usable["Articulated" if d["b"] == "A" else "Standard"],
            "s": 1 if d["id"] in short else 0,
            "po": d["po"],
            "pi": d["pi"],
            "e": d["soc_end"],
            "tr": [v for t in d["tr"] for v in (t[0], t[1], t[2], round(t[3]))],
        }
    )
depot_names = [d["name"] for d in timeline["meta"]["depots"]]

sim_lines = {}
for r in file2:
    lid = r["line_id"]
    c = core[lid]
    sim_lines[lid] = {
        "n": names.get(lid, ""),
        "t": c["line_type"],
        "f": round(hours(c["first_departure"]), 3),
        "l": round(hours(c["last_arrival"]), 3),
        "sh": line_shapes.get(lid, []),
        "nd": per_line[lid][0],
        "ns": per_line[lid][1],
        "pk": c["peak_source"].strip()[:1],
        "bt": c["bus_type_evidence"].strip()[:1],
    }

# ------------------------------------------------------------------ depot night load, 23:00 to 08:45 in 15-minute steps
steps = [23 + i * 0.25 for i in range(40)]
step_at = {}
for i, t in enumerate(steps):
    h = t % 24
    step_at[f"{int(h):02d}:{int(round((h % 1) * 60)):02d}"] = i
depot_load = defaultdict(
    lambda: defaultdict(lambda: defaultdict(lambda: {"u": [0.0] * 40, "m": [0.0] * 40}))
)
for r in read_text(HAND / "sim" / "depot_hourly_load.csv"):
    depot_load[r["scenario"]][r["year"]][r["depot_name"]][
        "u" if r["mode"] == "unmanaged" else "m"
    ][step_at[r["time_step"]]] = round(float(r["mw"]), 2)

# ------------------------------------------------------------------ what-if: a depot at Las Tablas (base opening case)
whatif = {}
for r in read(HAND / "las_tablas_whatif.csv"):
    if r["opening_case"] == "base" and r["year"] == 2035:
        whatif.setdefault(
            r["variant"], {"opening_year": r["opening_year"], "rows": []}
        )["rows"].append(
            {
                "depot_name": r["depot_name"],
                "active": str(r["site_active"]) == "True",
                "buses_assigned": r["buses_assigned"],
                "peak_mw_managed": r["peak_mw_managed"],
                "connection_mw": r["connection_mw_main"],
                "readiness": r["readiness_main"],
                "delta_buses": r["delta_buses_vs_file3"],
            }
        )

# what each depot's connection estimate rests on (NB2): contracted power is verified, a planned substation is an assumption
conn = {
    r["depot_name"]: {
        "basis": r["connection_basis"],
        "tag": "A" if r["connection_basis"].lower().startswith("planned") else "V",
    }
    for r in read_text(HAND / "depots_model.csv")
}

# ------------------------------------------------------------------ counts for the story and the evidence section
battery = read_text(HAND / "sim" / "duty_battery.csv")
s1_2030 = [r for r in battery if r["scenario"] == "1" and r["year"] == "2030"]
register = read_text(PIPE / "register" / "assumptions_register.csv")
madrid = file1[0]
base_h2 = file4[0]["n_h2"]
ze_base = madrid["ze_fleet"]
baseline = {
    "total": madrid["fleet_total"],
    "bev": ze_base - base_h2,
    "h2": base_h2,
    "cng": madrid["fleet_total"] - ze_base,
}
ref = str(params["GTFS_DATE"])
ref_date = f"{ref[:4]}-{ref[4:6]}-{ref[6:]}"
peak_total = sum(r["peak_buses"] for r in file2)
km_total = sum(r["daily_km"] for r in file2)

pack = {
    "meta": {
        "built": datetime.datetime.now().strftime("%d %b %Y, %H:%M"),
        "timetable_date": ref_date,
        "supply_date": params["SUPPLY_DATE"],
        "params": {
            "kwh_km": std["kwh_per_km"],
            "range_km": std["range_km"],
            "range_km_art": art["range_km"],
            "charger_kw": params["CHARGER_KW"],
            "window_h": params["CHARGE_HOURS"],
            "eff": params["GRID_EFF"],
        },
        "baseline": baseline,
        "counts": {
            "duties": len(duties),
            "duties_s1_2030": len(s1_2030),
            "short_s1_2030": sum(r["flag"] == "short" for r in s1_2030),
            "lines_short": sum(1 for v in per_line.values() if v[1]),
            "peak_buses": peak_total,
            "daily_km": round(km_total, 1),
            "register": len(register),
            "register_status": dict(Counter(r["status"] for r in register)),
        },
        "provenance": {
            "V": [
                "Peak buses per line: EMT's official supply file of "
                + params["SUPPLY_DATE"]
                + " (two lines without supply use the timetable peak, tagged proxy).",
                "Depot connection: contracted access power, night tariff period, from EMT's electricity tender of February 2025 (Carabanchel, Fuencarral, Entrevías, Sanchinarro).",
                "Grid factor 108.4 g CO2e per kWh (Red Eléctrica, Spain 2025) and 2.787 kg CO2e per kg of CNG (MITECO).",
                "Peer fleets of Berlin and Brussels, and every peer target year, from the operators' own reports.",
            ],
            "D": [
                "Daily km, km per bus, energy, charging strategy and CO2 avoided per line: computed from the EMT timetable of "
                + ref_date
                + " with the brief's fixed values.",
                "The "
                + f"{len(duties):,}"
                + " vehicle duties and their battery level: built from the same timetable, including the runs to and from the depot.",
                "Depot night energy and power; File 4 energy, CO2 and fleet counts; the fleet of 31 December 2025 ("
                + f"{baseline['total']:,}"
                + " buses) from EMT's fleet register.",
                "Lines and daily km of the four peer cities: the same method on each city's timetable feed.",
            ],
            "P": [
                "Helsinki and Paris fleet sizes (no exact total published) and the Paris line list.",
                "Articulated buses on line 70 and on two lines chosen by passenger load.",
                "Grid connection cost per MW, from a German reference.",
            ],
            "A": [
                "Each line belongs to its nearest depot, within the depot's capacity.",
                "Contracted power is read as the limit of the connection. It is a billing limit, not the physical capacity of the grid.",
                "La Elipa's 20 MW is a planned substation (works awarded September 2026); today the site has 0.04 MW.",
                "Ranking is depot by depot. S0 keeps the same order at the 2021-2025 pace, with a renewal floor.",
                "One bus per duty, no top-up charging during the day; the six lines above range are labelled Opportunity.",
            ],
        },
    },
    "file1": file1,
    "file2": file2,
    "file3": file3,
    "file4": file4,
    "sim": {
        "shapes": shapes,
        "lines": sim_lines,
        "s0_year": {r["line_id"]: first_ze_year(0, r["line_id"]) for r in file2},
        "h2_lines": h2_lines,
        "depots": {
            d["depot_name"]: [
                int(round(v)) for v in proj(d["latitude"], d["longitude"])
            ]
            for d in file3
        },
        "depot_names": depot_names,
        "duties": duties,
        "conn": conn,
        "load_steps": steps,
        "depot_load": depot_load,
        "whatif": whatif,
    },
}

html = TEMPLATE.read_text(encoding="utf-8").replace(
    "__PACK__",
    json.dumps(pack, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html, encoding="utf-8")

c = pack["meta"]["counts"]
print(
    f"lines {len(file2)} | daily km {km_total:,.1f} | peak buses {peak_total} | shapes {len(shapes)} | duties {len(duties)}"
)
print(
    f"S1 2030: {c['short_s1_2030']} of {c['duties_s1_2030']} electric duties run short | lines with a short duty: {c['lines_short']}"
)
print(
    f"S1 years differ from File 2: {sum(1 for r in file2 if first_ze_year(1, r['line_id']) != r['electrification_year'])} | hydrogen lines: {h2_lines}"
)
print(f"lines without a shape: {[l for l, s in sim_lines.items() if not s['sh']]}")
for d in file3:
    cur = depot_load["1"]["2030"][d["depot_name"]]
    print(
        f"  {d['depot_name']:<12} {d['readiness_status']:<8} S1 2030 peak: all at once {max(cur['u']):.1f} MW, managed {max(cur['m']):.1f} MW, connection {d['connection_mw_estimate']} MW"
    )
print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.2f} MB)")
