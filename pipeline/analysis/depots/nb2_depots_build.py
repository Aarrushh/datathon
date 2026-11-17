"""Build pipeline/analysis/notebooks/NB2a_depots.ipynb (depots: T7, M8, M9, M10, M16).

The roadmap (M11-M15, Files 2-4) is its own notebook, NB2b_roadmap.ipynb, written by
pipeline/analysis/plan/nb2_roadmap_build.py (decision D-031). NB2b reads the tables this notebook saves.
Run:  pipeline/.venv/Scripts/python.exe -I pipeline/analysis/depots/nb2_depots_build.py
Then execute from pipeline/analysis/notebooks with nbconvert (see the report).
"""

from pathlib import Path
import sys
import nbformat

ROOT = Path(__file__).resolve().parents[3]
DST = ROOT / "pipeline" / "analysis" / "notebooks" / "NB2a_depots.ipynb"
H2_TEXT_FILE = ROOT / "pipeline" / "analysis" / "depots" / "nb2_depots_h2_text.md"
OUTLINE = ROOT / "pipeline" / "analysis" / "depots" / "nb2_depots_owner_outline.md"

cells = []


def md(s):
    cells.append(nbformat.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    cells.append(nbformat.v4.new_code_cell(s.strip("\n")))


# The owner's to-do outline (task T-033, decision D-029): the first cell. It holds the depot part; the
# roadmap part is the first cell of NB2b (decision D-031). It is removed before submission.
md(OUTLINE.read_text(encoding="utf-8"))

# =====================================================================================
md(r"""
# NB2 Depots and roadmap: EMT Madrid
**IE Sustainability Datathon (Kearney x IE). Notebook 2 of 4. Part 1: depots.**

This first part answers the depot question of our argument (**H2: the real bottleneck is electrical power at the depots,
and whether charging is managed decides if a depot is Ready or Critical**). The second part (roadmap: ranking, years,
fleet ledger, Files 2-4) follows below and reuses the tables saved here.

| Step | Model | What it does here |
|---|---|---|
| 1 | T7 Depot register | The five operating centres named in the brief, with coordinates and 2021 bus counts |
| 2 | M8 Depot allocation | Each line gets one primary depot: least empty running, capped by depot size. Alternative: nearest depot, no cap |
| 3 | M8 check | Depot runs (pull-out and pull-in) added to every vehicle duty, then the range check again |
| 4 | Fleet reconciliation | Physical fleet against line peaks; reserve buses spread over depots (documentation only) |
| 5 | M9 Energy and power | Night MWh, unmanaged MW, managed MW, exactly as the brief defines them |
| 6 | M10 Connection and readiness | Connection MW per depot, Evidenced or Estimated, Ready / Upgrade / Critical, plus alternative hypotheses |
| 7 | Sensitivities | La Elipa closed until 2029; opportunity charging; Not_feasible labels |
| 8 | M16 Las Tablas what-if | A sixth depot from a derived opening year (supplementary, never in File 3) |

**Fixed brief parameters** (mandatory columns use only these): 1.30 / 1.85 kWh per km; 300 / 240 km range; 100 kW charger;
charging window 23:00-06:00 (7 h); 90 % charging efficiency.

Evidence tags: **V** verified source, **D** derived from source data, **P** proxy, **A** assumption.

**Saved tables** (folder `pipeline/analysis/handoff/`): `depot_alloc.csv`, `depots_model.csv`, `las_tablas_whatif.csv`, `duties_deadhead.csv`.
""")

md(r"""
## 0. Setup
The first cell finds the data folder (`BASE`). On Google Colab it mounts Drive and uses `MyDrive/Datathon/pipeline`
(the shared team folder). Elsewhere it walks up from the current folder to the folder named `pipeline`.
All inputs here are tables saved by NB1 (`analysis/handoff/`) and by the depot research (`evidence/tables/`); no raw download is needed.
""")

code(r'''
import os, sys, json, math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds

ON_COLAB = "google.colab" in sys.modules
if ON_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
    BASE = Path("/content/drive/MyDrive/Datathon/pipeline")
else:
    here = Path.cwd().resolve()
    BASE = next((c for c in [here, *here.parents] if c.name == "pipeline"), None)
    if BASE is None:
        BASE = next((c / "pipeline" for c in [here, *here.parents] if (c / "pipeline").is_dir()), None)
assert BASE is not None and BASE.is_dir(), "folder 'pipeline' not found"
RAW, RESEARCH, HANDOFF = BASE / "evidence" / "data_raw", BASE / "evidence" / "tables", BASE / "analysis" / "handoff"
print("BASE found:", "Google Drive" if ON_COLAB else "local folder", "->", BASE.name)
print("pandas", pd.__version__, "| numpy", np.__version__)
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)
pd.set_option("display.max_colwidth", 60)


def load(path, **kw):
    """Read a CSV, print where it came from, its shape and its columns."""
    df = pd.read_csv(path, **kw)
    print(f"loaded {path.relative_to(BASE).as_posix()}  shape={df.shape}")
    print("  columns:", list(df.columns))
    return df
''')

md(r"""
### 0.1 Fixed parameters and NB2 settings
Brief parameters come from `analysis/handoff/params.json`, written by NB1, so both notebooks use the same numbers.
The settings below them are **our** modelling choices for this notebook. Each is an assumption, tagged and tested later.
""")

code(r"""
P = json.loads((HANDOFF / "params.json").read_text(encoding="utf-8"))
print("loaded analysis/handoff/params.json  keys:", len(P))
BT = {v["bus_type"]: v for v in P["BUS_TYPES"].values()}
KWH_PER_KM = {k: v["kwh_per_km"] for k, v in BT.items()}            # V brief: 1.30 / 1.85
RANGE_KM   = {k: v["range_km"] for k, v in BT.items()}              # V brief: 300 / 240
USABLE_KWH = {k: RANGE_KM[k] * KWH_PER_KM[k] for k in BT}            # D: 390 / 444 kWh per full charge
CHARGER_KW, CHARGE_HOURS, GRID_EFF = P["CHARGER_KW"], P["CHARGE_HOURS"], P["GRID_EFF"]   # V brief: 100 kW, 7 h, 0.90
print("kWh/km:", KWH_PER_KM, "| range km:", RANGE_KM, "| usable kWh:", USABLE_KWH)
print("charger kW:", CHARGER_KW, "| window h:", CHARGE_HOURS, P["CHARGE_WINDOW"], "| efficiency:", GRID_EFF)

# ---- NB2 settings (our choices; see register/assumptions/nb2-depots.csv) -------------------------
DEPOT_ORDER  = ["Carabanchel", "Fuencarral", "La Elipa", "Entrevías", "Sanchinarro"]  # V brief: the five File 3 rows
DETOUR       = 1.30   # A: road km per straight-line km for depot runs (tested 1.2-1.4)
CAP_TOL      = 0.10   # A: a depot may take up to 10 % more than its 2021 share of line peak buses (tested 5 %, 20 %, no cap)
SIMULTANEITY = 0.58   # D: 15.0 MW contracted for e-bus charging / (260 points x 100 kW), Carabanchel 2024 (range 0.45-0.60)
LT_OPEN_BASE, LT_OPEN_SENS = 2031, (2030, 2032)   # A: Las Tablas opening, derived in evidence/tables/las_tablas.md (no date published)
LT_CAPACITY_PHYSICAL = 620                          # V: "aforo de 620 autobuses" (diario.madrid.es, 28 Mar 2026)
LA_ELIPA_BACK = 2029                                # D/A: works awarded 30 Sep 2026, 32 months -> about mid-2029
print("settings: detour", DETOUR, "| cap tolerance", CAP_TOL, "| simultaneity", SIMULTANEITY,
      "| Las Tablas opening", LT_OPEN_BASE, LT_OPEN_SENS, "| La Elipa back", LA_ELIPA_BACK)
""")

md(r"""
### 0.2 Inputs
Lines and duties come from NB1. The depot tables come from the depot research (sources inside each file).
""")

code(r"""
lines = load(HANDOFF / "lines_core.csv", dtype={"line_id": str, "route_id": str})
duties = load(HANDOFF / "duties.csv", dtype={"line_id": str, "duty_id": str})
fleet_base = load(HANDOFF / "fleet_baseline.csv")
dep_raw = load(RESEARCH / "depots.csv")
grid = load(RESEARCH / "grid_nodes.csv")
supply = load(RESEARCH / "depot_supply_points.csv")
evid = load(RESEARCH / "depot_line_evidence.csv", dtype=str)
print()
print("lines:", len(lines), "| sum of peak_buses:", int(lines.peak_buses.sum()),
      "| duties:", len(duties), "| duties whose line is in lines_core:", int(duties.line_id.isin(lines.line_id).sum()))
print("charging_strategy:", lines.charging_strategy.value_counts().to_dict())
print("bus_type:", lines.bus_type.value_counts().to_dict())
assert lines.line_id.is_unique and set(duties.line_id) <= set(lines.line_id)
""")

# =====================================================================================
md(r"""
## 1. Depot register (T7)
The brief names five operating centres for File 3. We keep all five, as listed.
La Elipa has held no buses since 7 March 2022 (its fleet runs from Fuencarral) and is being rebuilt; works were awarded on 30 Sep 2026
with a 32-month limit. Keeping it in File 3 is a **team decision still open**: section 7.1 shows the four-depot alternative.
Coordinates are centres of the OpenStreetMap site polygons that match EMT's published addresses (D).
The 2021 bus and line counts are the ones the brief quotes (EMT Resumen Ejecutivo 2021).
""")

code(r"""
reg = dep_raw[dep_raw.depot_name.isin(DEPOT_ORDER)].set_index("depot_name").loc[DEPOT_ORDER].reset_index()
reg = reg[["depot_name", "status", "latitude", "longitude", "buses_2021", "lines_2021"]].copy()
reg["buses_2021"] = reg.buses_2021.astype(int)
reg["lines_2021"] = reg.lines_2021.astype(int)
reg["share_2021"] = reg.buses_2021 / reg.buses_2021.sum()
reg["status"] = reg.status.str.slice(0, 70)
print(reg.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
print("\n2021 totals: buses", reg.buses_2021.sum(), "| lines", reg.lines_2021.sum())
assert len(reg) == 5 and reg[["latitude", "longitude"]].notna().all().all()
""")

# =====================================================================================
md(r"""
## 2. Depot allocation (M8)
**Main rule (agreed with the team lead).** Each line gets one primary depot so that total empty running is smallest,
subject to a capacity cap per depot.

* Empty running for line *l* at depot *d*: each bus makes one pull-out and one pull-in a day. On average one of them uses terminal A and
  the other terminal B, so a bus runs `(dist(A, d) + dist(B, d)) x detour` empty km a day. Times the line's peak buses gives the line's daily empty km.
* Distances are straight lines (haversine) times a detour factor of **1.30** (A). The factor multiplies every option equally, so it changes the km,
  never the choice of depot.
* Cap of depot *d* = its share of the 2021 bus counts x the total of line peak buses (2,000) x **1.10** (10 % tolerance, A).
* Solved exactly as a small assignment model (0/1 variable per line and depot; each line one depot; peak buses per depot under its cap)
  with `scipy.optimize.milp` (the HiGHS solver shipped with SciPy, available on Colab).

**Alternative rule (sensitivity).** Nearest depot, no cap.
""")

code(r'''
def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))


def per_bus_empty_km(L, sites, detour=DETOUR):
    """Matrix lines x sites: daily empty km of one bus (one pull-out + one pull-in, average of the two terminals)."""
    dA = haversine_km(L.terminal_a_lat.values[:, None], L.terminal_a_lon.values[:, None],
                      sites.latitude.values[None, :], sites.longitude.values[None, :])
    dB = haversine_km(L.terminal_b_lat.values[:, None], L.terminal_b_lon.values[:, None],
                      sites.latitude.values[None, :], sites.longitude.values[None, :])
    return (dA + dB) * detour


def assign(cost, peak, cap):
    """Exact assignment: minimise sum(cost * x), each line to one site, sum(peak) per site <= cap. Returns site index per line."""
    n, m = cost.shape
    A_one = np.zeros((n, n * m))
    for i in range(n):
        A_one[i, i * m:(i + 1) * m] = 1
    cons = [LinearConstraint(A_one, 1, 1)]
    finite = np.isfinite(cap)
    if finite.any():
        A_cap = np.zeros((m, n * m))
        for j in range(m):
            A_cap[j, j::m] = peak
        cons.append(LinearConstraint(A_cap[finite], -np.inf, cap[finite]))
    res = milp(cost.ravel(), constraints=cons, integrality=np.ones(n * m), bounds=Bounds(0, 1),
               options={"time_limit": 300})
    assert res.success, res.message
    x = res.x.reshape(n, m).round().astype(int)
    assert (x.sum(1) == 1).all()
    return x.argmax(1), res


PEAK = lines.peak_buses.values.astype(float)
TOTAL_PEAK = PEAK.sum()
KM_BUS = per_bus_empty_km(lines, reg)            # 234 x 5
COST = KM_BUS * PEAK[:, None]                     # daily empty km of the whole line
CAP = reg.share_2021.values * TOTAL_PEAK * (1 + CAP_TOL)
print("matrix:", COST.shape, "| total peak buses:", int(TOTAL_PEAK))
print("caps (peak buses):", dict(zip(DEPOT_ORDER, CAP.round(1).tolist())), "| sum of caps:", round(float(CAP.sum()), 1))

j_main, res_main = assign(COST, PEAK, CAP)
j_near = KM_BUS.argmin(1)                          # alternative: nearest depot, no cap
lines["depot_name"] = np.array(DEPOT_ORDER)[j_main]
lines["depot_alt_rule"] = np.array(DEPOT_ORDER)[j_near]
lines["empty_km_per_bus"] = KM_BUS[np.arange(len(lines)), j_main]
lines["deadhead_km_est"] = COST[np.arange(len(lines)), j_main]
lines["deadhead_km_alt"] = COST[np.arange(len(lines)), j_near]
print(f"\nsolver status: {res_main.message}")
print(f"MAIN objective = {res_main.fun:,.1f} empty km per day  ({res_main.fun / TOTAL_PEAK:.2f} km per bus)")
print(f"ALT (nearest, no cap) = {lines.deadhead_km_alt.sum():,.1f} empty km per day  ({lines.deadhead_km_alt.sum() / TOTAL_PEAK:.2f} km per bus)")
print(f"cost of the cap: +{res_main.fun - lines.deadhead_km_alt.sum():,.1f} km per day "
      f"(+{(res_main.fun / lines.deadhead_km_alt.sum() - 1) * 100:.1f} %)")
''')

md(r"""
**Load of each depot against its cap.** Main rule against the alternative, and both against the 2021 shares the brief quotes.
""")

code(r"""
def depot_load(col):
    g = lines.groupby(col).agg(n_lines=("line_id", "size"), buses=("peak_buses", "sum"))
    return g.reindex(DEPOT_ORDER).fillna(0).astype(int)

load_main, load_alt = depot_load("depot_name"), depot_load("depot_alt_rule")
cmp = pd.DataFrame({
    "cap_buses": CAP.round(1),
    "buses_main": load_main.buses.values, "use_of_cap_%": (load_main.buses.values / CAP * 100).round(1),
    "buses_nearest": load_alt.buses.values,
    "share_main_%": (load_main.buses.values / TOTAL_PEAK * 100).round(1),
    "share_nearest_%": (load_alt.buses.values / TOTAL_PEAK * 100).round(1),
    "share_2021_%": (reg.share_2021.values * 100).round(1),
    "lines_main": load_main.n_lines.values, "lines_nearest": load_alt.n_lines.values, "lines_2021": reg.lines_2021.values,
}, index=DEPOT_ORDER)
print(cmp.to_string())
print("\ntotal buses main / nearest:", load_main.buses.sum(), "/", load_alt.buses.sum(),
      "| total lines:", load_main.n_lines.sum(), "/", load_alt.n_lines.sum())
mad = lambda s: np.abs(s - reg.share_2021.values * 100).mean()
print(f"mean gap to 2021 bus shares (percentage points): main {mad(cmp['share_main_%'].values):.1f} | nearest {mad(cmp['share_nearest_%'].values):.1f}")
assert (load_main.buses.values <= CAP + 1e-6).all()
""")

md(r"""
**What changes between the two rules.** Lines and buses that sit at a different depot under the nearest rule.
""")

code(r"""
moved = lines[lines.depot_name != lines.depot_alt_rule]
print(f"lines that change depot: {len(moved)} of {len(lines)} | peak buses that change depot: {int(moved.peak_buses.sum())} of {int(TOTAL_PEAK)}")
flows = moved.groupby(["depot_name", "depot_alt_rule"]).agg(lines=("line_id", "size"), buses=("peak_buses", "sum")).reset_index()
flows.columns = ["main depot", "nearest depot", "lines", "buses"]
print(flows.to_string(index=False))
""")

md(r"""
**Comparison with evidenced line-depot pairings** (`evidence/tables/depot_line_evidence.csv`). Three kinds of evidence:
the depot code that EMT's open line file gives for the line's latest version (official, but the code-to-depot key is derived and some versions are old),
Wikipedia infoboxes (secondary), and official press notes (few lines). Where a line has two pairings, a match with either counts.
The open-data code still labels 36 day lines as La Elipa although their buses park at Fuencarral since 2022.
""")

code(r"""
ev = evid[evid.line_id.isin(lines.line_id)].copy()
ev["kind"] = np.where(ev.reliability.str.startswith("official (EMT open data"), "open_data_code",
              np.where(ev.reliability.eq("secondary"), "wikipedia", "press_note"))
print("evidence rows on lines in lines_core:", len(ev), "of", len(evid), "| by kind:", ev.kind.value_counts().to_dict())
print("depot names in evidence:", sorted(ev.depot_name.unique()))
rows = []
for kind, grp in list(ev.groupby("kind")) + [("any", ev)]:
    sets = grp.groupby("line_id").depot_name.agg(set)
    L = lines.set_index("line_id").loc[sets.index]
    m_main = np.mean([d in s for d, s in zip(L.depot_name, sets)])
    m_alt = np.mean([d in s for d, s in zip(L.depot_alt_rule, sets)])
    w = L.peak_buses.values
    b_main = np.sum(w * np.array([d in s for d, s in zip(L.depot_name, sets)])) / w.sum()
    rows.append([kind, len(sets), round(m_main * 100, 1), round(m_alt * 100, 1), round(b_main * 100, 1)])
match = pd.DataFrame(rows, columns=["evidence", "lines_with_evidence", "match_main_%", "match_nearest_%", "match_main_buses_%"])
print(match.to_string(index=False))

# empty running if each line used the depot its open-data code names (La Elipa code read as La Elipa)
code_dep = ev[ev.kind == "open_data_code"].drop_duplicates("line_id").set_index("line_id").depot_name
idx = lines.line_id.isin(code_dep.index).values
jj = np.array([DEPOT_ORDER.index(code_dep[l]) for l in lines.line_id[idx]])
ev_km = COST[np.where(idx)[0], jj].sum()
print(f"\nlines with an open-data depot code: {idx.sum()} | their empty km/day: main rule {lines.deadhead_km_est[idx].sum():,.0f}, "
      f"nearest {lines.deadhead_km_alt[idx].sum():,.0f}, EMT code depot {ev_km:,.0f}")
code_load = pd.Series(jj).map(dict(enumerate(DEPOT_ORDER))).to_frame("d").assign(b=PEAK[idx]).groupby("d").b.sum().reindex(DEPOT_ORDER)
print("peak buses by EMT code depot:", code_load.astype(int).to_dict())
""")

md(r"""
**Per-line allocation table** (all 234 lines). `km/bus` is the daily empty running of one bus under the main rule.
""")

code(r"""
show = lines[["line_id", "line_type", "peak_buses", "depot_name", "empty_km_per_bus", "deadhead_km_est", "depot_alt_rule"]].copy()
code_map = ev[ev.kind == "open_data_code"].groupby("line_id").depot_name.first()
wiki_map = ev[ev.kind == "wikipedia"].groupby("line_id").depot_name.first()
show["emt_code_depot"] = show.line_id.map(code_map).fillna("-")
show["wikipedia_depot"] = show.line_id.map(wiki_map).fillna("-")
show.columns = ["line", "type", "peak", "depot (main)", "km/bus", "line empty km", "nearest", "EMT code", "Wikipedia"]
with pd.option_context("display.max_rows", 300):
    print(show.to_string(index=False, float_format=lambda v: f"{v:.1f}"))
""")

md(r"""
**Allocation sensitivity.** The cap tolerance changes which lines move; the detour factor does not (it scales all options equally).
""")

code(r"""
rows = []
for tol in [0.05, 0.10, 0.20, np.inf]:
    cap = reg.share_2021.values * TOTAL_PEAK * (1 + tol) if np.isfinite(tol) else np.full(5, np.inf)
    jt, rt = assign(COST, PEAK, cap)
    loads = pd.Series(PEAK).groupby(jt).sum().reindex(range(5)).fillna(0).astype(int).values
    rows.append(["no cap" if not np.isfinite(tol) else f"{tol:.0%}", round(rt.fun), int((jt != j_main).sum()), *loads])
sens = pd.DataFrame(rows, columns=["cap tolerance", "empty km/day", "lines moved vs main", *DEPOT_ORDER])
print(sens.to_string(index=False))
for f in [1.2, 1.4]:
    jf, rf = assign(per_bus_empty_km(lines, reg, f) * PEAK[:, None], PEAK, CAP)
    print(f"detour {f}: empty km/day {rf.fun:,.0f}; lines with a different depot from the main run: {(jf != j_main).sum()}")
""")

# =====================================================================================
md(r"""
## 3. Depot runs added to every duty (Gate B request)
NB1's duties start and end at line terminals. Here each duty also drives from its line's depot to its first stop and back from its last stop:
`pull-out = dist(depot, first stop) x detour`, `pull-in = dist(last stop, depot) x detour`.
The range check then uses the brief's effective range by bus type (300 km standard, 240 km articulated).
This is the block-level test of H1 with empty running included. Gate B found 74 of 2,106 duties over range without depot runs,
and 33 lines with at least one duty over range when each duty adds a flat 20 km.
""")

code(r"""
def duty_check(dep_col):
    d = duties.merge(lines[["line_id", "bus_type", "charging_strategy", dep_col]], on="line_id", how="left")
    site = reg.set_index("depot_name").loc[d[dep_col]]
    d["pullout_km"] = haversine_km(site.latitude.values, site.longitude.values, d.start_lat.values, d.start_lon.values) * DETOUR
    d["pullin_km"] = haversine_km(d.end_lat.values, d.end_lon.values, site.latitude.values, site.longitude.values) * DETOUR
    d["km_with_depot_runs"] = d.km + d.pullout_km + d.pullin_km
    d["range_km"] = d.bus_type.map(RANGE_KM)
    d["over_range_service_only"] = d.km > d.range_km
    d["over_range_with_depot_runs"] = d.km_with_depot_runs > d.range_km
    return d

dd = duty_check("depot_name")
dd_alt = duty_check("depot_alt_rule")
print(f"duties: {len(dd)} | depot runs per duty (km): mean {(dd.pullout_km + dd.pullin_km).mean():.1f}, "
      f"median {(dd.pullout_km + dd.pullin_km).median():.1f}, 90th pct {(dd.pullout_km + dd.pullin_km).quantile(.9):.1f}, "
      f"max {(dd.pullout_km + dd.pullin_km).max():.1f}")
summ = pd.DataFrame({
    "service km only": [int(dd.over_range_service_only.sum()), dd[dd.over_range_service_only].line_id.nunique()],
    "+ depot runs, main allocation": [int(dd.over_range_with_depot_runs.sum()), dd[dd.over_range_with_depot_runs].line_id.nunique()],
    "+ depot runs, nearest depot": [int(dd_alt.over_range_with_depot_runs.sum()), dd_alt[dd_alt.over_range_with_depot_runs].line_id.nunique()],
}, index=["duties over range", "lines with >= 1 duty over range"])
print(summ.to_string())
fit_share = 1 - dd.over_range_with_depot_runs.mean()
print(f"\nduties that fit one overnight charge with depot runs (main allocation): {int((~dd.over_range_with_depot_runs).sum())} "
      f"of {len(dd)} = {fit_share:.1%}")
by_line = (dd.groupby(["line_id", "depot_name", "bus_type", "charging_strategy"])
             .agg(duties=("duty_id", "size"), over_service=("over_range_service_only", "sum"),
                  over_with_runs=("over_range_with_depot_runs", "sum"), max_km_with_runs=("km_with_depot_runs", "max"))
             .reset_index())
by_line = by_line[by_line.over_with_runs > 0].sort_values("over_with_runs", ascending=False)
print(f"\nlines with at least one duty over range after depot runs: {len(by_line)} "
      f"(of which labelled Depot in NB1: {(by_line.charging_strategy == 'Depot').sum()})")
print(by_line.head(40).to_string(index=False, float_format=lambda v: f"{v:.1f}"))
print("\nduties over range with depot runs, by depot:", dd[dd.over_range_with_depot_runs].depot_name.value_counts().reindex(DEPOT_ORDER).fillna(0).astype(int).to_dict())
""")

# =====================================================================================
md(r"""
## 4. Fleet and reserve reconciliation (documentation only)
File 3's `buses_assigned` is the sum of line peak buses: the active service requirement, not the physical fleet.
The brief says reserves must never be added into it. Here we show the gap and how we would spread it.

**Rule for spreading reserve buses:** in proportion to each depot's `buses_assigned` (largest-remainder rounding).
Why: reserve buses cover maintenance, breakdowns and peaks of the buses a depot dispatches, so they scale with them.
EMT publishes no reserve by depot, so this is an assumption (A).
""")

code(r"""
fleet_total = int(fleet_base.n_buses.sum())
reserve = fleet_total - int(TOTAL_PEAK)
print(f"physical fleet on 31 Dec 2025 (NB1 baseline): {fleet_total} | sum of line peak buses: {int(TOTAL_PEAK)} | reserve: {reserve}")
print(f"reserve ratio: {reserve / TOTAL_PEAK:.1%} of peak buses = {reserve / fleet_total:.1%} of the fleet")
print(fleet_base.groupby("technology").n_buses.sum().to_string())

raw = reserve * load_main.buses / load_main.buses.sum()
alloc_res = np.floor(raw)
extra = int(reserve - alloc_res.sum())
alloc_res[(raw - alloc_res).sort_values(ascending=False).index[:extra]] += 1
recon = pd.DataFrame({"buses_assigned": load_main.buses, "reserve_alloc": alloc_res.astype(int)})
recon["physical_est"] = recon.buses_assigned + recon.reserve_alloc
recon["buses_2021"] = reg.set_index("depot_name").buses_2021
recon["physical_minus_2021"] = recon.physical_est - recon.buses_2021
print()
print(recon.to_string())
print("\ncheck: reserve spread sums to", int(recon.reserve_alloc.sum()), "| physical total", int(recon.physical_est.sum()), "=", fleet_total)
print("Reading: the 2021 counts total", reg.buses_2021.sum(), "buses. Where physical_est exceeds the 2021 count, the depot would need")
print("more parking than it used in 2021. La Elipa's buses park at Fuencarral today (section 7.1).")
""")

# =====================================================================================
md(r"""
## 5. Depot energy and power (M9)
Exactly as the brief defines them, for all assigned lines whatever their charging strategy (full-BEV screening case):

* `night_energy_mwh` = sum over assigned lines of `peak_buses x energy_kwh_bus_day / 1000` (battery energy, before losses)
* `peak_mw_unmanaged` = `buses_assigned x 100 / 1000` (every bus on a 100 kW charger at once)
* `peak_mw_managed` = `night_energy_mwh / (7 x 0.90)` (average grid power over the 7-hour window)
""")

code(r"""
lines["night_kwh"] = lines.peak_buses * lines.energy_kwh_bus_day


def energy_power(L, col, order):
    g = L.groupby(col).agg(n_lines_assigned=("line_id", "size"), buses_assigned=("peak_buses", "sum"),
                           night_kwh=("night_kwh", "sum")).reindex(order)
    g[["n_lines_assigned", "buses_assigned"]] = g[["n_lines_assigned", "buses_assigned"]].fillna(0).astype(int)
    g["night_energy_mwh"] = g.night_kwh.fillna(0) / 1000
    g["peak_mw_unmanaged"] = g.buses_assigned * CHARGER_KW / 1000
    g["peak_mw_managed"] = g.night_energy_mwh / (CHARGE_HOURS * GRID_EFF)
    return g.drop(columns="night_kwh")

ep = energy_power(lines, "depot_name", DEPOT_ORDER)
ep_alt = energy_power(lines, "depot_alt_rule", DEPOT_ORDER)
print(ep.to_string(float_format=lambda v: f"{v:.3f}"))
tot = ep.sum()
print(f"\nnetwork: {int(tot.buses_assigned)} buses, {tot.night_energy_mwh:.1f} MWh a night, unmanaged {tot.peak_mw_unmanaged:.1f} MW, managed {tot.peak_mw_managed:.1f} MW")
print(f"managed / unmanaged = {tot.peak_mw_managed / tot.peak_mw_unmanaged:.2f}: spreading the charge over 7 h cuts the peak by "
      f"{(1 - tot.peak_mw_managed / tot.peak_mw_unmanaged):.0%}")
print("night lines (their buses run inside the 23:00-06:00 window):",
      lines[lines.line_type == "night"].groupby("depot_name").peak_buses.sum().reindex(DEPOT_ORDER).fillna(0).astype(int).to_dict())
""")

# =====================================================================================
md(r"""
## 6. Connection and readiness (M10)
**Main estimate (standing choice, confirmed by the team):** where a depot's real grid connection in MW is documented, we use it and mark it **Evidenced**.
At Gate A the depot research found the contracted access power of every supply point in EMT's own electricity tender
(expediente 24/141/2, annex of contracted powers, published 4 Feb 2025). We sum the supply points in use today.

* **Tariff period.** These are 6.1 TD contracts with six power periods. We use **P6**, the night period, which covers 00:00-08:00
  on working days, so 6 of the 7 hours of the charging window. Between 23:00 and 24:00 a lower period (P2-P5 by season) applies;
  we show that value as a check (Gate A note: Fuencarral has 3.9 MW, not 7.75, in that hour).
* **La Elipa** has only a 0.04 MW provisional supply because it is closed. We use the **20 MW substation** in the works contract awarded on
  30 Sep 2026 ("contará con una subestación eléctrica de hasta 20 MW", diario.madrid.es). It is documented, but it is a planned
  connection, available about mid-2029, so we tag it **Estimated** (team decision, 15 Nov 2026). The value stays 20 MW.

**Alternative hypotheses (sensitivity, as Rule 4 asks):**
1. *Chargers x 100 kW x simultaneity* (the team lead's original main method): chargers publicly reported x 100 kW x **0.58**.
   0.58 is derived from Carabanchel (15.0 MW contracted for e-bus charging / 260 points x 100 kW, 2024). Fuencarral's count of 60 is 20 reported
   pantograph points plus about 40 plug points obtained as a residual of EMT's network total (P). La Elipa uses its 318 planned pantographs.
2. *Grid node*: today's contract plus the spare capacity at the nearest substation of the depot's own distributor (`grid_nodes.csv`,
   largest spare transformer of that substation). Spare capacity is indicative and non-binding.
3. *Low / high range* and *announced by 2030* from the depot research (`evidence/tables/depot_findings.md`).

Readiness (Rule 4): **Ready** if `peak_mw_managed <= connection`; **Upgrade** if it is at most 1.5 x connection; **Critical** above.
""")

code(r"""
def readiness(need, conn):
    if pd.isna(conn):
        return "not_assessed"
    if need <= conn:
        return "Ready"
    if need <= 1.5 * conn:
        return "Upgrade"
    return "Critical"

# ---- contracted power from the supply points in use (rows marked 'historical' are older contracts) ----
cur = supply[~supply.notes.fillna("").str.startswith("historical")].copy()
per = cur.groupby("depot_name")[["p2_kw", "p3_kw", "p4_kw", "p5_kw", "p6_kw"]].sum() / 1000
contract = pd.DataFrame({"p6_mw": per.p6_kw, "h23_mw": per[["p2_kw", "p3_kw", "p4_kw", "p5_kw"]].min(axis=1),
                         "supply_points": cur.groupby("depot_name").size()}).reindex(DEPOT_ORDER)
contract["distributor"] = cur.groupby("depot_name").distributor.first().reindex(DEPOT_ORDER)
print("supply points in use:", len(cur), "of", len(supply))
print(contract.to_string(float_format=lambda v: f"{v:.3f}"))

# ---- main connection estimate ----
dmw = dep_raw.set_index("depot_name").loc[DEPOT_ORDER]
conn = pd.DataFrame(index=DEPOT_ORDER)
conn["connection_mw_estimate"] = dmw.connection_mw_direct.astype(float)
conn["connection_evidence"] = np.where(conn.connection_mw_estimate.notna(), "Evidenced", "Estimated")
# Team decision, 15 Nov 2026 (AS-098): La Elipa's 20 MW is planned, not in service, so it is tagged Estimated.
conn.loc["La Elipa", "connection_evidence"] = "Estimated"
conn["connection_basis"] = ["contracted access power, P6 (00-08 h), 3 supply points (tender 24/141/2, Feb 2025)",
                            "contracted access power, P6 (00-08 h), 3 supply points (tender 24/141/2, Feb 2025)",
                            "planned substation up to 20 MW in works awarded 30 Sep 2026 (today 0.04 MW provisional)",
                            "contracted access power, P6 (00-08 h), 2 supply points (tender 24/141/2, Feb 2025)",
                            "contracted access power, P6 (00-08 h), 2 supply points (tender 24/141/2, Feb 2025)"]
conn["connection_url"] = dmw.connection_url
gap = (conn.connection_mw_estimate - contract.p6_mw).drop("La Elipa").abs()
print("\ncheck: depots.csv connection vs sum of P6 supply points (MW), largest gap:", round(gap.max(), 3), "PASS" if gap.max() < 0.01 else "FAIL")
print("La Elipa today:", round(contract.loc["La Elipa", "p6_mw"], 4), "MW provisional | planned:", conn.loc["La Elipa", "connection_mw_estimate"], "MW")

# ---- alternative 1: chargers x 100 kW x simultaneity ----
chargers = pd.Series({"Carabanchel": 320, "Fuencarral": 60, "La Elipa": 318, "Entrevías": 10, "Sanchinarro": 20})
chargers_note = {"Carabanchel": "V 320 points (230 pantograph + 90 plug)", "Fuencarral": "V 20 pantograph + P ~40 plug (residual of EMT total)",
                 "La Elipa": "V 318 pantographs planned", "Entrevías": "V 10 chargers", "Sanchinarro": "V 20 plug in service (114 contracted)"}
conn["chargers_used"] = chargers
conn["connection_mw_chargers"] = chargers * CHARGER_KW / 1000 * SIMULTANEITY

# ---- alternative 2: contract + spare at the nearest substation of the serving distributor ----
dist_short = contract.distributor.str.split(" ").str[0]          # 'i-DE' or 'UFD'
gn_rows = []
for d in DEPOT_ORDER:
    g = grid[(grid.depot_name == d) & (grid.distributor == dist_short[d])]
    near = g[g.distance_km == g.distance_km.min()]
    gn_rows.append([d, dist_short[d], near.node_name.iloc[0], near.distance_km.iloc[0], near.spare_capacity_mw.max()])
gn = pd.DataFrame(gn_rows, columns=["depot", "distributor", "nearest_node", "km", "spare_mw"]).set_index("depot")
print("\nnearest substation of the serving distributor (grid_nodes.csv, published 2026-11-01 / 2026-11-04):")
print(gn.to_string())
conn["gridnode_name"] = gn.nearest_node
conn["gridnode_spare_mw"] = gn.spare_mw
conn["connection_mw_gridnode"] = conn.connection_mw_estimate + gn.spare_mw

# ---- alternative 3: low / high / announced-by-2030 (evidence/tables/depot_findings.md, AS-022) ----
conn["connection_mw_low"] = pd.Series({"Carabanchel": 15.0, "Fuencarral": 7.3, "La Elipa": 0.0, "Entrevías": 2.2, "Sanchinarro": 3.2})
conn["connection_mw_high"] = pd.Series({"Carabanchel": 20.0, "Fuencarral": 10.3, "La Elipa": 20.0, "Entrevías": 10.2, "Sanchinarro": 13.0})
conn["connection_mw_announced_2030"] = pd.Series({"Carabanchel": 17.3, "Fuencarral": 7.75, "La Elipa": 20.0, "Entrevías": 2.65, "Sanchinarro": 8.0})
conn["connection_mw_23h"] = contract.h23_mw
conn.loc["La Elipa", "connection_mw_23h"] = np.nan
print()
print(conn[["connection_mw_estimate", "connection_evidence", "connection_mw_23h", "chargers_used", "connection_mw_chargers",
            "connection_mw_gridnode", "connection_mw_low", "connection_mw_high", "connection_mw_announced_2030"]].to_string(float_format=lambda v: f"{v:.2f}"))
for d in DEPOT_ORDER:
    print(f"  {d}: {conn.loc[d, 'connection_basis']} | chargers: {chargers_note[d]}")
""")

md(r"""
**Readiness under each hypothesis.** The main label goes to File 3. The other columns are the sensitivity Rule 4 requires.
""")

code(r"""
dm = ep.join(conn)
HYP = {"main (contract P6)": "connection_mw_estimate", "23-24 h period": "connection_mw_23h",
       "chargers x 0.58": "connection_mw_chargers", "contract + grid node": "connection_mw_gridnode",
       "low": "connection_mw_low", "high": "connection_mw_high", "announced 2030": "connection_mw_announced_2030"}
dm["readiness_status"] = [readiness(n, c) for n, c in zip(dm.peak_mw_managed, dm.connection_mw_estimate)]
tab = pd.DataFrame(index=DEPOT_ORDER)
tab["need managed MW"] = dm.peak_mw_managed.round(2)
tab["need unmanaged MW"] = dm.peak_mw_unmanaged.round(2)
for name, col in HYP.items():
    tab[name] = [f"{readiness(n, c)} ({c:.1f})" if pd.notna(c) else "n/a" for n, c in zip(dm.peak_mw_managed, dm[col])]
tab["unmanaged vs main"] = [readiness(n, c) for n, c in zip(dm.peak_mw_unmanaged, dm.connection_mw_estimate)]
print(tab.to_string())
print("\nratio managed need / main connection:", (dm.peak_mw_managed / dm.connection_mw_estimate).round(2).to_dict())
print("\nlabels that change against the main hypothesis:")
for name, col in list(HYP.items())[1:]:
    ch = [d for d in DEPOT_ORDER if pd.notna(dm.loc[d, col]) and readiness(dm.loc[d, "peak_mw_managed"], dm.loc[d, col]) != dm.loc[d, "readiness_status"]]
    print(f"  {name:22s}: {', '.join(f'{d} -> ' + readiness(dm.loc[d, 'peak_mw_managed'], dm.loc[d, col]) for d in ch) if ch else 'none'}")
ch = [d for d in DEPOT_ORDER if readiness(dm.loc[d, "peak_mw_unmanaged"], dm.loc[d, "connection_mw_estimate"]) != dm.loc[d, "readiness_status"]]
print(f"  {'unmanaged charging':22s}: {', '.join(d + ' -> ' + readiness(dm.loc[d, 'peak_mw_unmanaged'], dm.loc[d, 'connection_mw_estimate']) for d in ch) if ch else 'none'}")

# allocation sensitivity: readiness under the nearest-depot rule
dm["buses_assigned_nearest"] = ep_alt.buses_assigned
dm["peak_mw_managed_nearest"] = ep_alt.peak_mw_managed
dm["readiness_nearest"] = [readiness(n, c) for n, c in zip(dm.peak_mw_managed_nearest, dm.connection_mw_estimate)]
print("\nunder the nearest-depot allocation (main connection):",
      {d: f"{dm.loc[d, 'readiness_nearest']} ({dm.loc[d, 'peak_mw_managed_nearest']:.1f} MW)" for d in DEPOT_ORDER})
print("shortfall managed need - connection (MW), main:", (dm.peak_mw_managed - dm.connection_mw_estimate).round(2).to_dict())
""")

# =====================================================================================
md(r"""
## 7. Sensitivities (supplementary, not in File 3)
### 7.1 La Elipa closed until about 2029
Today La Elipa holds no buses; its fleet runs from Fuencarral. Here we re-run the allocation with four active depots.
Fuencarral's cap takes La Elipa's 2021 share. This is the picture for 2026-2028; from about mid-2029 (`LA_ELIPA_BACK`) the five-depot
allocation of File 3 applies again.
""")

code(r"""
four = [d for d in DEPOT_ORDER if d != "La Elipa"]
reg4 = reg.set_index("depot_name").loc[four].reset_index()
sh4 = reg4.buses_2021.values.astype(float)
sh4[four.index("Fuencarral")] += reg.set_index("depot_name").loc["La Elipa", "buses_2021"]
sh4 = sh4 / sh4.sum()
KM4 = per_bus_empty_km(lines, reg4)
j4, r4 = assign(KM4 * PEAK[:, None], PEAK, sh4 * TOTAL_PEAK * (1 + CAP_TOL))
lines["depot_four_sites"] = np.array(four)[j4]
ep4 = energy_power(lines, "depot_four_sites", four).join(conn[["connection_mw_estimate"]])
ep4.loc["Fuencarral", "connection_mw_estimate"] = conn.loc["Fuencarral", "connection_mw_estimate"]
ep4["readiness"] = [readiness(n, c) for n, c in zip(ep4.peak_mw_managed, ep4.connection_mw_estimate)]
ep4["buses_5_sites"] = ep.buses_assigned.reindex(four)
print(f"four-site empty km/day: {r4.fun:,.0f} (five sites: {res_main.fun:,.0f})")
print(ep4.to_string(float_format=lambda v: f"{v:.2f}"))
print(f"\nFuencarral with La Elipa's lines: {ep4.loc['Fuencarral', 'peak_mw_managed']:.1f} MW managed against "
      f"{ep4.loc['Fuencarral', 'connection_mw_estimate']:.2f} MW contracted = {ep4.loc['Fuencarral', 'peak_mw_managed'] / ep4.loc['Fuencarral', 'connection_mw_estimate']:.1f} x")
""")

md(r"""
### 7.2 Opportunity-charging adjusted case
NB1 labels six lines **Opportunity** (Gate B kept this label: a short top-up at line ends at 360 kW, which is not a brief value).
Here their buses take only one full battery from the depot (390 kWh standard, 444 kWh articulated) and the rest at termini.
File 3 itself keeps all energy at the depot, as the brief requires.
""")

code(r"""
opp = lines.charging_strategy.eq("Opportunity")
lines["night_kwh_opp_adj"] = np.where(opp, lines.peak_buses * np.minimum(lines.energy_kwh_bus_day, lines.bus_type.map(USABLE_KWH)), lines.night_kwh)
lines["termini_kwh"] = lines.night_kwh - lines.night_kwh_opp_adj
print(lines.loc[opp, ["line_id", "line_type", "bus_type", "peak_buses", "km_per_bus_day", "energy_kwh_bus_day", "termini_kwh", "depot_name"]]
      .to_string(index=False, float_format=lambda v: f"{v:.1f}"))
oa = lines.groupby("depot_name")[["night_kwh", "night_kwh_opp_adj"]].sum().reindex(DEPOT_ORDER) / 1000
oa.columns = ["night_energy_mwh", "night_energy_mwh_opp_adjusted"]
oa["peak_mw_managed_opp_adjusted"] = oa.night_energy_mwh_opp_adjusted / (CHARGE_HOURS * GRID_EFF)
oa["readiness_opp_adjusted"] = [readiness(n, c) for n, c in zip(oa.peak_mw_managed_opp_adjusted, conn.connection_mw_estimate)]
oa["change_mwh"] = oa.night_energy_mwh_opp_adjusted - oa.night_energy_mwh
print()
print(oa.to_string(float_format=lambda v: f"{v:.3f}"))
print(f"\nenergy moved to termini: {lines.termini_kwh.sum() / 1000:.2f} MWh a night = {lines.termini_kwh.sum() / lines.night_kwh.sum():.2%} of the network")
""")

md(r"""
### 7.3 What changes if the six lines were Not_feasible
""")

code(r"""
o = lines[opp]
print(f"lines: {len(o)} ({', '.join(o.line_id)}) | peak buses: {int(o.peak_buses.sum())} = {o.peak_buses.sum() / TOTAL_PEAK:.1%} of the network")
print(f"their night energy: {o.night_kwh.sum() / 1000:.2f} MWh = {o.night_kwh.sum() / lines.night_kwh.sum():.1%}; by depot:",
      o.groupby("depot_name").peak_buses.sum().to_dict())
print("File 3: no change (night energy counts every line whatever its strategy).")
print("Opportunity-adjusted case: no change either: with Not_feasible no energy moves to termini, so it equals File 3.")
print(f"File 2: charging_strategy flips for these {len(o)} lines; Depot lines stay {int((~opp).sum())},")
print(f"  and lines without an electric solution on the brief's buses rise from 0 to {len(o)}. For H1 this is {len(o)} of {len(lines)} lines "
      f"({o.peak_buses.sum() / TOTAL_PEAK:.1%} of buses): the claim 'range is not the limit' still holds for {1 - o.peak_buses.sum() / TOTAL_PEAK:.1%} of buses.")
print("Roadmap half: these lines would need an extra bus per duty, a mid-day depot return, or a later year; their electrification year must say so.")
""")

# =====================================================================================
md(r"""
## 8. Las Tablas what-if (M16, supplementary, never in Files 2-4)
EMT is designing a new operating centre at Las Tablas that will **replace Fuencarral** (closing for Madrid Nuevo Norte).
Published: 620 buses capacity (28 Mar 2026), a design contract of 12 months, and a substation plus high-voltage line in the design.
**Not published:** opening year, connection MW, charger count. The opening year here is derived (A): base 2031, sensitivity 2030 and 2032.
The site point is approximate (P, about 500 m). Capacity in active buses = 620 x 2,000 / 2,210 = 561 (the physical 620 minus the fleet-wide reserve share, A).

Two variants from the opening year:
* **a. sixth site**: Las Tablas joins the five depots, other caps unchanged.
* **b. replaces Fuencarral**: Fuencarral closes, Las Tablas takes its role.
""")

code(r"""
lt = dep_raw.set_index("depot_name").loc["Las Tablas"]
lt_site = pd.DataFrame({"depot_name": ["Las Tablas"], "latitude": [float(lt.latitude)], "longitude": [float(lt.longitude)]})
LT_CAP = math.floor(LT_CAPACITY_PHYSICAL * TOTAL_PEAK / fleet_total)
print("Las Tablas point:", lt_site.iloc[0].to_dict(), "| active-bus cap:", LT_CAP)
print("Las Tablas grid context: nearest i-DE node FUENCA.M at 0.33 km shows 0 MW spare; connection MW not_found")

six = DEPOT_ORDER + ["Las Tablas"]
sites6 = pd.concat([reg[["depot_name", "latitude", "longitude"]], lt_site], ignore_index=True)
KM6 = per_bus_empty_km(lines, sites6)
variants = {}
cap_a = np.append(CAP, LT_CAP)
ja, ra = assign(KM6 * PEAK[:, None], PEAK, cap_a)
variants["a_sixth_site"] = (np.array(six)[ja], ra.fun)
keep = [i for i, d in enumerate(six) if d != "Fuencarral"]
cap_b = np.append(CAP, LT_CAP)[keep]
jb, rb = assign((KM6 * PEAK[:, None])[:, keep], PEAK, cap_b)
variants["b_replaces_fuencarral"] = (np.array(six)[keep][jb], rb.fun)

wf = []
for v, (dep, obj) in variants.items():
    lines["_d"] = dep
    e = energy_power(lines, "_d", six)
    e["connection_mw_main"] = conn.connection_mw_estimate.reindex(six)
    e["readiness_main"] = [readiness(n, c) for n, c in zip(e.peak_mw_managed, e.connection_mw_main)]
    if v == "b_replaces_fuencarral":
        e.loc["Fuencarral", "readiness_main"] = "closed"
    e["delta_buses_vs_file3"] = e.buses_assigned - ep.buses_assigned.reindex(six).fillna(0).astype(int)
    e["delta_mw_managed_vs_file3"] = e.peak_mw_managed - ep.peak_mw_managed.reindex(six).fillna(0)
    print(f"\n--- variant {v}: empty km/day {obj:,.0f} (File 3 allocation {res_main.fun:,.0f})")
    print(e.to_string(float_format=lambda x: f"{x:.2f}"))
    variants[v] = (dep, obj, e)
lines = lines.drop(columns="_d")

ratio = (ep.peak_mw_managed / conn.connection_mw_estimate).sort_values(ascending=False)
top = list(ratio.index[:3])
print("\nmost constrained depots in File 3 (managed need / connection):", ratio.round(2).to_dict())
for v in variants:
    e = variants[v][2]
    print(f"{v}: buses removed from {top}: {(-e.delta_buses_vs_file3.reindex(top)).to_dict()}; "
          f"MW removed: {(-e.delta_mw_managed_vs_file3.reindex(top)).round(2).to_dict()}; "
          f"Las Tablas need {e.loc['Las Tablas', 'peak_mw_managed']:.1f} MW managed / {e.loc['Las Tablas', 'peak_mw_unmanaged']:.1f} MW unmanaged")
""")

md(r"""
**Reading.** Las Tablas sits at the northern edge of the network, so as an extra site (variant a) it is the cheapest depot for only
3 lines (9 buses, taken from Sanchinarro): it relieves almost nothing. As Fuencarral's replacement (variant b) it takes 314 of Fuencarral's 510 buses;
the other lines move to Sanchinarro (+162) and Carabanchel (+34), so Sanchinarro, already Critical, gets worse. Las Tablas itself would need
about 12 MW managed (31 MW unmanaged); its connection is not published. With a derived opening of 2031 it cannot help the 2030 target.
""")

md(r"""
The what-if table has one row per depot, year (2026-2035), opening-year case and variant. Before the opening year every depot carries its File 3 load.
""")

code(r"""
rows = []
base_e = ep.copy().reindex(six)
base_e.loc["Las Tablas", ["n_lines_assigned", "buses_assigned"]] = 0
base_e = base_e.fillna(0)
for case, oy in [("base", LT_OPEN_BASE), ("early", LT_OPEN_SENS[0]), ("late", LT_OPEN_SENS[1])]:
    for v, (_, _, e) in variants.items():
        for y in range(2026, 2036):
            src = e if y >= oy else base_e
            for d in six:
                open_ = (d != "Las Tablas" or y >= oy) and not (v == "b_replaces_fuencarral" and d == "Fuencarral" and y >= oy)
                c = conn.connection_mw_estimate.get(d, np.nan)
                rows.append({"year": y, "opening_case": case, "opening_year": oy, "variant": v, "depot_name": d,
                             "site_active": bool(open_), "n_lines_assigned": int(src.loc[d, "n_lines_assigned"]),
                             "buses_assigned": int(src.loc[d, "buses_assigned"]),
                             "night_energy_mwh": round(float(src.loc[d, "night_energy_mwh"]), 3),
                             "peak_mw_unmanaged": round(float(src.loc[d, "peak_mw_unmanaged"]), 3),
                             "peak_mw_managed": round(float(src.loc[d, "peak_mw_managed"]), 3),
                             "connection_mw_main": c,
                             "readiness_main": readiness(src.loc[d, "peak_mw_managed"], c) if open_ else "closed",
                             "delta_buses_vs_file3": int(src.loc[d, "buses_assigned"] - base_e.loc[d, "buses_assigned"])})
las_tablas_whatif = pd.DataFrame(rows)
print("las_tablas_whatif:", las_tablas_whatif.shape)
print(las_tablas_whatif[(las_tablas_whatif.opening_case == "base") & (las_tablas_whatif.year.isin([2030, 2031]))]
      .to_string(index=False))
""")

# =====================================================================================
md(r"""
## 9. Save the depot tables
* `depot_alloc.csv`: one row per line: `line_id, depot_name` (main rule, goes to File 2), `depot_alt_rule` (nearest, no cap), `deadhead_km_est` (daily empty km of the whole line, main rule).
* `depots_model.csv`: one row per File 3 depot: every File 3 column except `conversion_year` (set by the roadmap half), then the alternative-hypothesis and sensitivity columns.
* `las_tablas_whatif.csv`: section 8.
* `duties_deadhead.csv`: one row per duty with its depot runs (for the day simulation, M20).
""")

code(r"""
FILE3_COLS = ["depot_name", "latitude", "longitude", "n_lines_assigned", "buses_assigned", "night_energy_mwh",
              "peak_mw_unmanaged", "peak_mw_managed", "connection_mw_estimate", "connection_evidence", "readiness_status"]
depot_alloc = lines[["line_id", "depot_name", "depot_alt_rule", "deadhead_km_est"]].copy()
depot_alloc["deadhead_km_est"] = depot_alloc.deadhead_km_est.round(3)

depots_model = dm.join(reg.set_index("depot_name")[["latitude", "longitude", "buses_2021"]]).join(oa[["night_energy_mwh_opp_adjusted", "peak_mw_managed_opp_adjusted", "readiness_opp_adjusted"]])
depots_model["reserve_buses_alloc"] = recon.reserve_alloc
depots_model["connection_tariff_period"] = ["P6", "P6", "planned", "P6", "P6"]
for name, col in [("23h", "connection_mw_23h"), ("chargers", "connection_mw_chargers"), ("gridnode", "connection_mw_gridnode"),
                  ("low", "connection_mw_low"), ("high", "connection_mw_high"), ("announced_2030", "connection_mw_announced_2030")]:
    depots_model[f"readiness_{name}"] = [readiness(n, c) for n, c in zip(depots_model.peak_mw_managed, depots_model[col])]
depots_model["buses_assigned_four_sites"] = ep4.buses_assigned.reindex(DEPOT_ORDER).fillna(0).astype(int)
depots_model["peak_mw_managed_four_sites"] = ep4.peak_mw_managed.reindex(DEPOT_ORDER).fillna(0)
depots_model["readiness_four_sites"] = ep4.readiness.reindex(DEPOT_ORDER).fillna("closed")
depots_model = depots_model.reset_index().rename(columns={"index": "depot_name"})
extra = ["connection_basis", "connection_tariff_period", "connection_url", "connection_mw_23h", "readiness_23h",
         "chargers_used", "connection_mw_chargers", "readiness_chargers", "gridnode_name", "gridnode_spare_mw",
         "connection_mw_gridnode", "readiness_gridnode", "connection_mw_low", "readiness_low", "connection_mw_high",
         "readiness_high", "connection_mw_announced_2030", "readiness_announced_2030", "buses_assigned_nearest",
         "peak_mw_managed_nearest", "readiness_nearest", "buses_assigned_four_sites", "peak_mw_managed_four_sites",
         "readiness_four_sites", "night_energy_mwh_opp_adjusted", "peak_mw_managed_opp_adjusted", "readiness_opp_adjusted",
         "reserve_buses_alloc", "buses_2021"]
depots_model = depots_model[FILE3_COLS + extra]
for c in ["night_energy_mwh", "peak_mw_unmanaged", "peak_mw_managed", "connection_mw_chargers", "connection_mw_gridnode",
          "peak_mw_managed_nearest", "peak_mw_managed_four_sites", "night_energy_mwh_opp_adjusted", "peak_mw_managed_opp_adjusted"]:
    depots_model[c] = depots_model[c].astype(float).round(3)

duties_deadhead = dd[["duty_id", "line_id", "depot_name", "km", "pullout_km", "pullin_km", "km_with_depot_runs", "range_km",
                      "over_range_service_only", "over_range_with_depot_runs"]].round(3)

OUT = {"depot_alloc.csv": depot_alloc, "depots_model.csv": depots_model,
       "las_tablas_whatif.csv": las_tablas_whatif, "duties_deadhead.csv": duties_deadhead}
for name, df in OUT.items():
    df.to_csv(HANDOFF / name, index=False, encoding="utf-8")
    print(f"saved analysis/handoff/{name}  shape={df.shape}")
""")

md(r"""
### 9.1 Read back and checks
Each table is read back from disk. The checks compare the saved numbers with the brief's definitions.
""")

code(r"""
back = {}
for name in OUT:
    b = pd.read_csv(HANDOFF / name, dtype={"line_id": str})
    back[name] = b
    print(f"== analysis/handoff/{name}: {len(b)} rows")
    print(b.dtypes.to_string())
    print(b.head(10).to_string(index=False))
    print()
""")

code(r"""
A, M = back["depot_alloc.csv"], back["depots_model.csv"]
def check(name, a, b, ok):
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {a} vs {b}")
    return ok

ok = []
ok.append(check("buses_assigned total = sum of line peak_buses", int(M.buses_assigned.sum()), int(lines.peak_buses.sum()),
                int(M.buses_assigned.sum()) == int(lines.peak_buses.sum())))
ok.append(check("n_lines_assigned total = lines in lines_core", int(M.n_lines_assigned.sum()), len(lines), int(M.n_lines_assigned.sum()) == len(lines)))
ok.append(check("depot_alloc: one row per line, same line set", len(A), len(lines),
                A.line_id.is_unique and set(A.line_id) == set(lines.line_id)))
ok.append(check("every allocated depot is a File 3 depot", sorted(A.depot_name.unique()), sorted(M.depot_name),
                set(A.depot_name) <= set(M.depot_name)))
ok.append(check("five File 3 depots, names as in the brief", list(M.depot_name), DEPOT_ORDER, list(M.depot_name) == DEPOT_ORDER))
re_b = A.merge(lines[["line_id", "peak_buses"]]).groupby("depot_name").peak_buses.sum().reindex(M.depot_name).values
ok.append(check("buses_assigned per depot = sum of peak_buses of its lines (max gap)", 0, int(np.abs(re_b - M.buses_assigned.values).max()),
                np.abs(re_b - M.buses_assigned.values).max() == 0))
e_tot = (lines.peak_buses * lines.energy_kwh_bus_day).sum() / 1000
ok.append(check("night_energy_mwh total = sum peak x kWh / 1000", round(M.night_energy_mwh.sum(), 2), round(e_tot, 2), abs(M.night_energy_mwh.sum() - e_tot) < 0.01))
g1 = np.abs(M.peak_mw_managed - M.night_energy_mwh / (7 * 0.90)).max()
ok.append(check("peak_mw_managed = night_energy_mwh / 6.3 (max gap)", round(g1, 4), 0, g1 < 1e-3))
g2 = np.abs(M.peak_mw_unmanaged - M.buses_assigned * 100 / 1000).max()
ok.append(check("peak_mw_unmanaged = buses_assigned x 0.1 (max gap)", round(g2, 4), 0, g2 < 1e-3))
rr = [readiness(n, c) for n, c in zip(M.peak_mw_managed, M.connection_mw_estimate)]
ok.append(check("readiness_status follows Rule 4", list(M.readiness_status), rr, list(M.readiness_status) == rr))
ok.append(check("connection_evidence in {Evidenced, Estimated}", sorted(M.connection_evidence.unique()), ["Estimated", "Evidenced"],
                set(M.connection_evidence) <= {"Evidenced", "Estimated"}))
ok.append(check("no missing value in File 3 columns", int(M[FILE3_COLS].isna().sum().sum()), 0, M[FILE3_COLS].isna().sum().sum() == 0))
ok.append(check("Las Tablas kept out of depots_model", "Las Tablas" in set(M.depot_name), False, "Las Tablas" not in set(M.depot_name)))
ok.append(check("deadhead_km_est total = solver objective", round(A.deadhead_km_est.sum(), 1), round(res_main.fun, 1), abs(A.deadhead_km_est.sum() - res_main.fun) < 1))
print(f"\n{sum(ok)} of {len(ok)} checks PASS")
assert all(ok)
""")

# =====================================================================================
md(r"""
## 10. Does H2 hold?
The numbers below are recomputed from the saved tables, then read in plain words.
""")

code(r"""
v = depots_model.set_index("depot_name")
v["ratio"] = v.peak_mw_managed / v.connection_mw_estimate
v["shortfall_mw"] = v.peak_mw_managed - v.connection_mw_estimate
print(v[["buses_assigned", "night_energy_mwh", "peak_mw_unmanaged", "peak_mw_managed", "connection_mw_estimate",
         "connection_evidence", "ratio", "shortfall_mw", "readiness_status"]].to_string(float_format=lambda x: f"{x:.2f}"))
print(f"\nnetwork managed need {v.peak_mw_managed.sum():.1f} MW vs connections {v.connection_mw_estimate.sum():.1f} MW "
      f"(today's contracts without La Elipa's planned 20 MW: {v.connection_mw_estimate.drop('La Elipa').sum():.1f} MW)")
print(f"network unmanaged need {v.peak_mw_unmanaged.sum():.1f} MW")
print("labels main:", v.readiness_status.to_dict())
print("labels if every bus charged at once (unmanaged vs main connection):",
      {d: readiness(v.loc[d, 'peak_mw_unmanaged'], v.loc[d, 'connection_mw_estimate']) for d in v.index})
print(f"share of duties that fit the range with depot runs: {fit_share:.1%}")
""")

H2 = (
    H2_TEXT_FILE.read_text(encoding="utf-8")
    if H2_TEXT_FILE.exists()
    else "*(H2 reading: filled after the first run.)*"
)
md(H2)

md(r"""
### Hand-over to the roadmap half
Variables ready in memory: `lines` (lines_core plus `depot_name`, `depot_alt_rule`, `deadhead_km_est`, `night_kwh`),
`reg` (depot register), `DEPOT_ORDER`, `depots_model` (File 3 columns except `conversion_year`, plus sensitivities), `conn` (connection hypotheses),
`ep` (energy and power per depot), `readiness()` (Rule 4), `las_tablas_whatif`, `duties_deadhead`, `fleet_total`, `recon` (reserve spread).
The same tables are saved in `analysis/handoff/`. The roadmap half adds `conversion_year` (max electrification year of each depot's lines) and writes File 3.
""")

code(r"""
print("hand-over check:")
for n in ["lines", "reg", "depots_model", "conn", "ep", "las_tablas_whatif", "duties_deadhead", "recon"]:
    print(f"  {n:18s} shape={globals()[n].shape}")
print("  DEPOT_ORDER =", DEPOT_ORDER)
""")

nb = nbformat.v4.new_notebook()
nb.cells = cells
nb.metadata["kernelspec"] = {
    "name": "python3",
    "display_name": "Python 3",
    "language": "python",
}
nb.metadata["language_info"] = {"name": "python"}
DST.parent.mkdir(parents=True, exist_ok=True)
nbformat.write(nb, DST)
print("written", DST, "cells:", len(cells))
