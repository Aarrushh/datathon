"""Build pipeline/analysis/notebooks/NB4_integration_sim.ipynb (M19 cross-file checks, M20 day simulation).

Run:  pipeline/.venv/Scripts/python.exe -I pipeline/analysis/integration/nb4_build.py
Then from pipeline/analysis/notebooks:
  ../../.venv/Scripts/python.exe -m nbconvert --to notebook --execute --inplace NB4_integration_sim.ipynb --ExecutePreprocessor.timeout=3600
The closing paragraph (section 5) is read from pipeline/scripts/nb4_text.md when that file exists.
The interactive HTML is built elsewhere; this notebook only produces the checked simulation tables.
"""

from pathlib import Path
import nbformat

ROOT = Path(__file__).resolve().parents[3]
DST = ROOT / "pipeline" / "analysis" / "notebooks" / "NB4_integration_sim.ipynb"
TEXT = ROOT / "pipeline" / "scripts" / "nb4_text.md"
OUTLINE = ROOT / "pipeline" / "analysis" / "integration" / "nb4_owner_outline.md"

cells = []


def md(s):
    cells.append(nbformat.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    cells.append(nbformat.v4.new_code_cell(s.strip("\n")))


# The owner's to-do outline (task T-033, decision D-029): the first cell, removed before submission.
md(OUTLINE.read_text(encoding="utf-8"))

# =====================================================================================
md(r"""
# NB4 Integration and day simulation: EMT Madrid
**IE Sustainability Datathon (Kearney x IE). Notebook 4 of 4.**

This notebook does two things.

1. **M19 Cross-file checks.** It reads the four mandatory files exactly as saved and prints every check of the brief's
   Rule 3 (cross-file consistency), the File 2 and File 3 formulas, and the File 4 identities, each as PASS or FAIL with the two
   numbers compared. Checks that need `File_1.csv` print SKIPPED until that file exists.
2. **M20 Day simulation (supplementary, modelled).** It plays every vehicle duty of every electric line through one day,
   for scenarios S0 and S1 and every year 2026-2035: battery level per duty, then the depot load through the night
   in two charging modes (unmanaged and managed) against each depot's connection estimate.

The simulation is **not** a mandatory output. It uses only the brief's fixed parameters (1.30 / 1.85 kWh per km, 300 / 240 km,
100 kW charger, window 23:00-06:00, 90 % efficiency) plus a few labelled assumptions (section 2.1). Its tables feed the
interactive HTML, which displays them as "modelled".

How it serves our argument:
* **H1 (line):** how many duties would run short of battery with only an overnight depot charge, and on which lines.
* **H2 (depot):** which depots exceed their grid connection, in which charging mode, and from which year.

Evidence tags: **V** verified source, **D** derived from source data, **P** proxy, **A** assumption.

**Saved tables** (folder `pipeline/analysis/handoff/sim/`): `duty_battery.csv`, `depot_hourly_load.csv`, `sim_summary.csv`,
`duty_timeline.json`, and two charts (`chart_depot_night_load.png`, `chart_flagged_duties_by_line.png`).
""")

md(r"""
## 0. Setup
The first cell finds the data folder (`BASE`). On Google Colab it mounts Drive and uses `MyDrive/Datathon/pipeline`.
Elsewhere it walks up from the current folder to the folder named `pipeline`. Every input is a table saved by NB1-NB3
(`analysis/files/` and `analysis/handoff/`); no raw download is needed here.
""")

code(r"""
import os, sys, json, math
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt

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
FILES, HANDOFF = BASE / "analysis" / "files", BASE / "analysis" / "handoff"
SIM = HANDOFF / "sim"
SIM.mkdir(parents=True, exist_ok=True)
print("BASE found:", "Google Drive" if ON_COLAB else "local folder", "->", BASE.name)
print("pandas", pd.__version__, "| numpy", np.__version__, "| matplotlib", matplotlib.__version__)
print("mandatory files present:", sorted(p.name for p in FILES.glob("File_*.csv")))
""")

# =====================================================================================
md(r"""
## 1. M19 Cross-file checks
### 1.1 Read the four files exactly as saved
Each file is read from disk with `line_id` kept as text (line ids such as `E1` or `N5` are not numbers).
For each file we print column names, dtypes, row count and the first 10 rows.
""")

code(r"""
def show(name, df):
    print(f"=== {name}: {df.shape[0]} rows x {df.shape[1]} columns")
    print(pd.DataFrame({"column": df.columns, "dtype": [str(t) for t in df.dtypes]}).to_string(index=False))
    print(df.head(10).to_string(index=False))
    print()

F2 = pd.read_csv(FILES / "File_2.csv", dtype={"line_id": str})
F3 = pd.read_csv(FILES / "File_3.csv")
F4 = pd.read_csv(FILES / "File_4.csv")
F1_PATH = FILES / "File_1.csv"
F1 = pd.read_csv(F1_PATH) if F1_PATH.exists() else None
for n, d in [("File_2.csv", F2), ("File_3.csv", F3), ("File_4.csv", F4)]:
    show(n, d)
if F1 is None:
    print("File_1.csv not found yet -> its checks print SKIPPED (the benchmark notebook writes it).")
else:
    show("File_1.csv", F1)
""")

md(r"""
### 1.2 Column names and order against the brief
The brief fixes the columns of each file. A missing, extra or reordered column is a FAIL.
""")

code(r'''
SCHEMA = {
    "File_1.csv": ["city", "operator", "reference_date", "n_bus_lines", "daily_bus_km", "fleet_total", "ze_fleet",
                   "ze_share_pct", "fleet_data_year", "ze_target_year", "charging_model", "energy_full_bev_mwh_day",
                   "grid_co2_g_kwh", "source_urls"],
    "File_2.csv": ["line_id", "daily_km", "peak_buses", "km_per_bus_day", "bus_type", "energy_kwh_bus_day",
                   "charging_strategy", "depot_name", "priority_rank", "electrification_year", "co2_avoided_t_year"],
    "File_3.csv": ["depot_name", "latitude", "longitude", "n_lines_assigned", "buses_assigned", "night_energy_mwh",
                   "peak_mw_unmanaged", "peak_mw_managed", "connection_mw_estimate", "connection_evidence",
                   "readiness_status", "conversion_year"],
    "File_4.csv": ["year", "scenario", "fleet_total", "n_bev", "n_h2", "n_cng", "ze_share_pct", "electricity_mwh",
                   "cng_t", "co2_t", "co2_avoided_t", "capex_meur"],
}
RESULTS = []


def check(name, ok, a, b, note=""):
    """Record and print one check with the two numbers (or values) compared."""
    status = "PASS" if bool(ok) else "FAIL"
    RESULTS.append(dict(check=name, status=status, value_a=str(a), value_b=str(b), note=note))
    print(f"{status:7s} {name}: {a} vs {b}" + (f"  ({note})" if note else ""))


def skip(name, why="File_1.csv not available yet"):
    RESULTS.append(dict(check=name, status="SKIPPED", value_a="", value_b="", note=why))
    print(f"SKIPPED {name}  ({why})")


for fname, df in [("File_2.csv", F2), ("File_3.csv", F3), ("File_4.csv", F4), ("File_1.csv", F1)]:
    if df is None:
        skip(f"{fname} columns match the brief")
        continue
    check(f"{fname} columns match the brief (names and order)", list(df.columns) == SCHEMA[fname],
          len(df.columns), len(SCHEMA[fname]), "column counts; names compared one by one")
''')

md(r"""
### 1.3 Rule 3: cross-file consistency
The brief (Section 5.2, Rule 3): File 3 `n_lines_assigned`, `buses_assigned`, `night_energy_mwh` and `conversion_year` must be
reproducible from File 2 under the standard formula; every File 2 depot appears in File 3; `priority_rank` is consistent with
`electrification_year`; and the Madrid row of File 1 matches File 2 and the 31 Dec 2025 baseline used for File 4.
""")

code(r"""
params = json.loads((HANDOFF / "params.json").read_text(encoding="utf-8"))
REF_DATE = pd.to_datetime(params["GTFS_DATE"], format="%Y%m%d").strftime("%Y-%m-%d")
fb = pd.read_csv(HANDOFF / "fleet_baseline.csv")
BASE_FLEET = int(fb.n_buses.sum())
BASE_ZE = int(fb.loc[fb.zero_emission.astype(str).str.lower() == "true", "n_buses"].sum())
print("File 2 reference date (GTFS service day, params.json):", REF_DATE)
print("31 Dec 2025 baseline (fleet_baseline.csv):", BASE_FLEET, "buses,", BASE_ZE, "zero-emission")
print(fb[["technology", "size", "n_buses", "zero_emission"]].to_string(index=False))
print()

g = F2.groupby("depot_name")
rep = pd.DataFrame({
    "n_lines": g.size(),
    "buses": g.peak_buses.sum(),
    "night_mwh": (F2.peak_buses * F2.energy_kwh_bus_day / 1000).groupby(F2.depot_name).sum(),
    "conv_year": g.electrification_year.max(),
})
f3 = F3.set_index("depot_name")
for d in F3.depot_name:
    r = rep.loc[d] if d in rep.index else None
    check(f"{d}: n_lines_assigned = count of File 2 lines", r is not None and int(r.n_lines) == int(f3.loc[d, "n_lines_assigned"]),
          int(f3.loc[d, "n_lines_assigned"]), None if r is None else int(r.n_lines))
    check(f"{d}: buses_assigned = sum of File 2 peak_buses", r is not None and int(r.buses) == int(f3.loc[d, "buses_assigned"]),
          int(f3.loc[d, "buses_assigned"]), None if r is None else int(r.buses))
    check(f"{d}: night_energy_mwh = sum(peak_buses x energy_kwh_bus_day)/1000", r is not None and abs(r.night_mwh - f3.loc[d, "night_energy_mwh"]) <= 0.01,
          f3.loc[d, "night_energy_mwh"], None if r is None else round(r.night_mwh, 3), "tolerance 0.01 MWh")
    check(f"{d}: conversion_year = max electrification_year of its lines", r is not None and int(r.conv_year) == int(f3.loc[d, "conversion_year"]),
          int(f3.loc[d, "conversion_year"]), None if r is None else int(r.conv_year))

missing = sorted(set(F2.depot_name) - set(F3.depot_name))
check("every File 2 depot_name appears in File 3", len(missing) == 0, F2.depot_name.nunique(), F3.depot_name.isin(F2.depot_name).sum(),
      "distinct File 2 depots vs File 3 depots used; missing: " + (", ".join(missing) or "none"))

ranked = F2.sort_values("priority_rank")
n = len(F2)
check("priority_rank is unique and runs 1..N", sorted(F2.priority_rank.tolist()) == list(range(1, n + 1)), F2.priority_rank.nunique(), n)
dec = int((ranked.electrification_year.diff().fillna(0) < 0).sum())
check("priority_rank consistent with electrification_year (better rank never later)", dec == 0, dec, 0,
      "number of rank steps where the year goes down")
check("File 2 electrification_year within 2025-2030", F2.electrification_year.between(2025, 2030).all(),
      f"{F2.electrification_year.min()}-{F2.electrification_year.max()}", "2025-2030")
check("File 3 conversion_year within 2025-2030", F3.conversion_year.between(2025, 2030).all(),
      f"{F3.conversion_year.min()}-{F3.conversion_year.max()}", "2025-2030")
""")

code(r"""
# Madrid row of File 1 (benchmark notebook). Each check prints SKIPPED while File_1.csv does not exist.
F1_CHECKS = ["Madrid daily_bus_km = sum(File 2 daily_km)", "Madrid n_bus_lines = count(File 2 rows)",
             "Madrid fleet_total = 31 Dec 2025 baseline", "Madrid ze_fleet = 31 Dec 2025 baseline",
             "Madrid reference_date = File 2 reference date", "File 1 ze_share_pct = ze_fleet / fleet_total x 100 (1 dp), all rows",
             "File 1 energy_full_bev_mwh_day = daily_bus_km x 1.30 / 1000, all rows with km",
             "Madrid grid_co2_g_kwh = fixed 2025 factor", "File 1 source_urls filled on every row", "File 1 has Madrid plus at least 3 capitals"]
if F1 is None:
    for c in F1_CHECKS:
        skip(c)
else:
    mad = F1[F1.city.astype(str).str.strip().str.lower() == "madrid"]
    if len(mad) != 1:
        check("File 1 has exactly one Madrid row", False, len(mad), 1)
    else:
        m = mad.iloc[0]
        check(F1_CHECKS[0], abs(float(m.daily_bus_km) - F2.daily_km.sum()) <= 0.5, float(m.daily_bus_km), round(F2.daily_km.sum(), 2), "tolerance 0.5 km")
        check(F1_CHECKS[1], int(m.n_bus_lines) == len(F2), int(m.n_bus_lines), len(F2))
        check(F1_CHECKS[2], int(m.fleet_total) == BASE_FLEET, int(m.fleet_total), BASE_FLEET)
        check(F1_CHECKS[3], int(m.ze_fleet) == BASE_ZE, int(m.ze_fleet), BASE_ZE)
        f1_date = pd.to_datetime(str(m.reference_date)).strftime("%Y-%m-%d")
        check(F1_CHECKS[4], f1_date == REF_DATE, f1_date, REF_DATE)
        share = (F1.ze_fleet / F1.fleet_total * 100).round(1)
        bad = int(((share - F1.ze_share_pct).abs() > 0.051).sum())
        check(F1_CHECKS[5], bad == 0, bad, 0, "rows that differ by more than rounding")
        has_km = F1.daily_bus_km.notna()
        e = (F1.loc[has_km, "daily_bus_km"] * 1.30 / 1000 - F1.loc[has_km, "energy_full_bev_mwh_day"]).abs()
        check(F1_CHECKS[6], (e <= 0.01).all(), round(float(e.max()), 4), 0, "largest gap, MWh")
        ef = params["RESOLVED"]["ELEC_TCO2_PER_MWH"] * 1000
        check(F1_CHECKS[7], abs(float(m.grid_co2_g_kwh) - ef) <= 0.5, float(m.grid_co2_g_kwh), round(ef, 2), "g CO2 per kWh, tolerance 0.5")
        filled = F1.source_urls.fillna("").astype(str).str.strip().ne("").sum()
        check(F1_CHECKS[8], filled == len(F1), filled, len(F1))
        check(F1_CHECKS[9], len(F1) >= 4, len(F1), 4)
""")

md(r"""
### 1.4 File 2 and File 3 formulas (brief Section 5.2 and Rules 2 and 4)
These are not cross-file checks, but a file that breaks its own formula is "internally inconsistent", which the brief penalises.
""")

code(r"""
KWH = {"Standard": 1.30, "Articulated": 1.85}          # V brief, fixed
RANGE = {"Standard": 300, "Articulated": 240}          # V brief, fixed
kpb = F2.daily_km / F2.peak_buses
check("File 2 km_per_bus_day = daily_km / peak_buses", (kpb - F2.km_per_bus_day).abs().max() <= 0.01,
      round(float((kpb - F2.km_per_bus_day).abs().max()), 4), 0, "largest gap, km")
ekb = F2.km_per_bus_day * F2.bus_type.map(KWH)
check("File 2 energy_kwh_bus_day = km_per_bus_day x fixed kWh/km", (ekb - F2.energy_kwh_bus_day).abs().max() <= 0.01,
      round(float((ekb - F2.energy_kwh_bus_day).abs().max()), 4), 0, "largest gap, kWh")
fits = F2.km_per_bus_day <= F2.bus_type.map(RANGE)
bad2 = int(((F2.charging_strategy == "Depot") != fits).sum())
check("Rule 2: Depot if and only if km_per_bus_day <= range", bad2 == 0, bad2, 0, "lines breaking the rule")
check("File 2 non-Depot lines are Opportunity or Not_feasible",
      F2.loc[~fits, "charging_strategy"].isin(["Opportunity", "Not_feasible"]).all(), int((~fits).sum()),
      int(F2.loc[~fits, "charging_strategy"].isin(["Opportunity", "Not_feasible"]).sum()))
check("File 2 line_id unique", F2.line_id.is_unique, F2.line_id.nunique(), len(F2))

u = F3.buses_assigned * 100 / 1000
check("File 3 peak_mw_unmanaged = buses_assigned x 100 / 1000", (u - F3.peak_mw_unmanaged).abs().max() <= 0.01,
      round(float((u - F3.peak_mw_unmanaged).abs().max()), 4), 0, "largest gap, MW")
mg = F3.night_energy_mwh / (7 * 0.90)
check("File 3 peak_mw_managed = night_energy_mwh / (7 x 0.90)", (mg - F3.peak_mw_managed).abs().max() <= 0.01,
      round(float((mg - F3.peak_mw_managed).abs().max()), 4), 0, "largest gap, MW")
ratio = F3.peak_mw_managed / F3.connection_mw_estimate
rule4 = np.where(ratio <= 1, "Ready", np.where(ratio <= 1.5, "Upgrade", "Critical"))
bad4 = int((rule4 != F3.readiness_status).sum())
check("Rule 4: readiness_status from managed peak vs connection", bad4 == 0, bad4, 0, "depots with a different label")
check("File 3 connection_evidence is Evidenced or Estimated", F3.connection_evidence.isin(["Evidenced", "Estimated"]).all(),
      F3.connection_evidence.isin(["Evidenced", "Estimated"]).sum(), len(F3))
check("File 3 has the five brief depots", set(F3.depot_name) == {"Carabanchel", "Fuencarral", "La Elipa", "Entrevías", "Sanchinarro"},
      len(F3), 5)
""")

md(r"""
### 1.5 File 4 identities
* 20 rows: 2026-2035 x scenario 0 and 1, each once.
* `n_bev + n_h2 + n_cng = fleet_total`; `ze_share_pct = (n_bev + n_h2) / fleet_total x 100`, one decimal.
* S1 reaches 100 % by 2030 and keeps it to 2035.
* `co2_t` = CNG tonnes x MITECO factor + electricity MWh x REE 2025 factor (hydrogen zero tailpipe; no upstream H2 emissions are included).
* `co2_t + co2_avoided_t` = the counterfactual, which is the same every year because fleet size and service km are held constant (NB2).
* In S1 2030, File 4 electricity equals File 3 night energy x 365 / 0.90, minus the hydrogen line, which is not battery-electric.
""")

code(r"""
EF_ELEC = params["RESOLVED"]["ELEC_TCO2_PER_MWH"]       # V: REE 2025 annual, t CO2e per MWh
EF_CNG = params["RESOLVED"]["CNG_KGCO2_PER_KG"] / 1000  # V: MITECO 2025, t CO2e per kg CNG
keys = sorted(zip(F4.year, F4.scenario))
want = sorted((y, s) for y in range(2026, 2036) for s in (0, 1))
check("File 4 rows are 2026-2035 x scenario {0,1}, each once", keys == want, len(F4), 20)
d = (F4.n_bev + F4.n_h2 + F4.n_cng - F4.fleet_total).abs().max()
check("n_bev + n_h2 + n_cng = fleet_total (all rows)", d == 0, int(d), 0, "largest gap, buses")
zs = ((F4.n_bev + F4.n_h2) / F4.fleet_total * 100).round(1)
d = (zs - F4.ze_share_pct).abs().max()
check("ze_share_pct = (n_bev + n_h2) / fleet_total x 100, 1 dp", d <= 0.051, round(float(d), 3), 0, "largest gap, points")
s1 = F4[(F4.scenario == 1) & (F4.year >= 2030)]
check("S1 ze_share_pct = 100 in 2030-2035", (s1.ze_share_pct == 100).all(), s1.ze_share_pct.min(), 100.0, "lowest value")
co2 = F4.cng_t * 1000 * EF_CNG + F4.electricity_mwh * EF_ELEC
d = (co2 - F4.co2_t).abs().max()
check("co2_t = cng_t x CNG factor + electricity_mwh x 2025 grid factor", d <= 0.5, round(float(d), 3), 0, "largest gap, t")
cf = F4.co2_t + F4.co2_avoided_t
eby = pd.read_csv(HANDOFF / "energy_by_year.csv")
cf25 = float(eby.loc[(eby.year == 2025) & (eby.scenario == 0), "co2_t"].iloc[0])
check("co2_t + co2_avoided_t = 2025-share counterfactual (constant)", (cf - cf25).abs().max() <= 0.5,
      round(float(cf.max()), 1), round(cf25, 1), "largest row vs 2025 emissions (energy_by_year.csv)")
z = F4[F4.n_cng == 0]
check("cng_t = 0 whenever n_cng = 0", (z.cng_t == 0).all(), float(z.cng_t.max()) if len(z) else 0.0, 0.0)
check("capex_meur >= 0 (all rows)", (F4.capex_meur >= 0).all(), float(F4.capex_meur.min()), 0.0, "lowest value")
check("fleet_total 2026 = 31 Dec 2025 baseline in both scenarios (fleet held constant, NB2 assumption)",
      (F4.loc[F4.year == 2026, "fleet_total"] == BASE_FLEET).all(), F4.loc[F4.year == 2026, "fleet_total"].tolist(), BASE_FLEET)
h2_lines = ["145"]  # V (NB2): line 145 runs the 10 hydrogen buses
h2_mwh = float((F2.loc[F2.line_id.isin(h2_lines), "peak_buses"] * F2.loc[F2.line_id.isin(h2_lines), "energy_kwh_bus_day"]).sum() / 1000)
e30 = float(F4.loc[(F4.scenario == 1) & (F4.year == 2030), "electricity_mwh"].iloc[0])
e3 = (F3.night_energy_mwh.sum() - h2_mwh) * 365 / 0.90
check("S1 2030 electricity_mwh = (File 3 night MWh - hydrogen line) x 365 / 0.90", abs(e30 - e3) <= 5, e30, round(e3, 3),
      f"hydrogen line 145 = {h2_mwh:.3f} MWh a day; tolerance 5 MWh a year (File 3 rounding)")
""")

code(r"""
CHK = pd.DataFrame(RESULTS)
print(CHK.status.value_counts().to_string())
print()
fails = CHK[CHK.status == "FAIL"]
print("FAIL rows:" if len(fails) else "No FAIL rows.")
if len(fails):
    print(fails.to_string(index=False))
CHK.to_csv(SIM / "m19_checks.csv", index=False)
print("saved", (SIM / "m19_checks.csv").relative_to(BASE), CHK.shape)
""")

# =====================================================================================
md(r"""
## 2. M20 Day simulation (supplementary, modelled)
### 2.1 Rules of the simulation
* **Who is simulated.** In a given scenario and year, a duty is simulated if its line is `BEV` in `line_year_state.csv`
  (NB2). Hydrogen and CNG lines are not. One duty is one vehicle block from the timetable (NB1), served by one bus.
* **Battery.** Usable battery = fixed range x fixed consumption: 300 x 1.30 = **390 kWh** (Standard), 240 x 1.85 = **444 kWh**
  (Articulated). So a duty runs short exactly when its km exceed the fixed range, as in the mandatory screening (D).
* **Drain.** The bus leaves its depot full, drives the pull-out run (NB2 `duties_deadhead.csv`), runs its trips at the fixed
  kWh per km of its line's bus type, then drives back to its depot. A duty whose battery would go below zero is **flagged**,
  keeps running, and its shortfall in kWh is recorded. No terminal charging, no bus swap.
* **Charging window** 23:00-06:00 (7 h), grid energy = battery energy / 0.90, charger 100 kW.
  * **Unmanaged:** each bus draws 100 kW (grid side, the charger nameplate, as in File 3) from 23:00, or from its arrival if later,
    until full. It may run past 06:00.
  * **Managed:** the depot spreads its energy as evenly as the arrivals allow over the window: at each 15-minute step the depot
    load is the smallest flat rate that still delivers all remaining energy by 06:00, shared across the buses present, each capped
    at 100 kW. A bus that cannot be filled by 06:00 at 100 kW records the energy it misses.
* **Assumptions (A)**, also in `register/assumptions/nb4-simulation.csv`:
  * Empty runs to and from the depot at 20 km/h, to time the return.
  * A bus is charged to replace what it used, at most its usable battery. Energy beyond the battery (the shortfall) is not charged
    at night; it is the energy a terminal charger or a second bus would have to supply.
  * A bus that returns after 06:00 (night lines) cannot use the window. Its energy is reported as charged outside the window.
  * The window ends at 06:00 for every bus, even if its next duty leaves earlier. The number of such buses is printed.
  * Connection: File 3 `connection_mw_estimate`. As a supplementary column we also show the connection after committed works only
    (Sanchinarro 8 MW from 2027; La Elipa 0.04 MW until its new 20 MW depot opens in 2029; NB2), without our reinforcement.
""")

code(r"""
def load(name, **kw):
    p = HANDOFF / name
    df = pd.read_csv(p, **kw)
    print(f"{p.relative_to(BASE)}: shape {df.shape}\n  columns: {list(df.columns)}")
    return df

duties = load("duties.csv", dtype={"line_id": str})
trips = load("duty_trips.csv", dtype={"line_id": str, "shape_id": str})
dead = load("duties_deadhead.csv", dtype={"line_id": str})
lys = load("line_year_state.csv", dtype={"line_id": str})
alloc = load("depot_alloc.csv", dtype={"line_id": str})
dmod = load("depots_model.csv")
ltw = load("las_tablas_whatif.csv")
shapes_path = HANDOFF / "route_shapes.geojson"
shapes = json.loads(shapes_path.read_text(encoding="utf-8"))
print(f"{shapes_path.relative_to(BASE)}: {len(shapes['features'])} line shapes; properties {list(shapes['features'][0]['properties'])}")
print("params.json fixed values:", {k: params[k] for k in ["CHARGER_KW", "CHARGE_HOURS", "CHARGE_WINDOW", "GRID_EFF", "SERVICE_DAYS_PER_YEAR"]})
print("Las Tablas what-if (M16) is passed to the HTML unchanged; it is not simulated here.")
""")

code(r"""
# Fixed brief parameters (V, brief Section 4.5) read from params.json, plus the simulation's own assumptions (A).
BT = {v["bus_type"]: v for v in params["BUS_TYPES"].values()}
KWH_KM = {k: v["kwh_per_km"] for k, v in BT.items()}
RANGE_KM = {k: v["range_km"] for k, v in BT.items()}
USABLE = {k: RANGE_KM[k] * KWH_KM[k] for k in BT}               # D: 390 / 444 kWh
CHARGER_KW = params["CHARGER_KW"]                                # V: 100 kW
EFF = params["GRID_EFF"]                                         # V: 0.90
T0, TEND = 23 * 3600, 30 * 3600                                  # V: window 23:00-06:00 (GTFS seconds; 30 h = 06:00 next day)
DT = 900                                                         # A: 15-minute steps
GRID_END = 33 * 3600                                             # 09:00 next day: unmanaged charging may run past 06:00
NSTEP, NWIN = (GRID_END - T0) // DT, (TEND - T0) // DT
STEP_LABEL = [f"{((T0 + k * DT) // 3600) % 24:02d}:{((T0 + k * DT) % 3600) // 60:02d}" for k in range(NSTEP)]
DEADHEAD_KMH = 20.0                                              # A: empty-run speed to and from the depot
print("usable battery kWh:", USABLE, "| charger", CHARGER_KW, "kW | efficiency", EFF)
print("time grid:", NSTEP, "steps of", DT // 60, "min from", STEP_LABEL[0], "to", STEP_LABEL[-1], "| window steps", NWIN)
""")

md(r"""
### 2.2 One row per duty: energy, lowest battery level, shortfall, return time
Battery use does not depend on the year: a line keeps its File 2 bus type and depot. So we compute each duty once,
then select the electric duties of each scenario and year.
""")

code(r"""
f2i = F2.set_index("line_id")
D = duties.merge(dead[["duty_id", "pullout_km", "pullin_km"]], on="duty_id", how="left", validate="1:1")
D["depot_name"] = D.line_id.map(f2i.depot_name)
D["bus_type"] = D.line_id.map(f2i.bus_type)
print("duties without a File 2 line:", int(D.depot_name.isna().sum()), "| without depot-run km:", int(D.pullout_km.isna().sum()))
same = (D.line_id.map(alloc.set_index("line_id").depot_name) == D.depot_name).mean()
check("duty depot from File 2 = depot_alloc.csv", same == 1, f"{same:.1%}", "100.0%", "share of duties")
D["kwh_km"] = D.bus_type.map(KWH_KM)
D["usable_kwh"] = D.bus_type.map(USABLE)
D["depot_run_km"] = D.pullout_km + D.pullin_km
D["energy_kwh"] = D.km * D.kwh_km                              # service km only: comparable with File 3
D["energy_total_kwh"] = (D.km + D.depot_run_km) * D.kwh_km     # with the runs to and from the depot
D["min_soc_kwh"] = D.usable_kwh - D.energy_total_kwh           # drain is monotone, so the lowest level is on return
D["shortfall_kwh"] = (-D.min_soc_kwh).clip(lower=0)
D["flag"] = np.where(D.shortfall_kwh > 0, "short", "ok")
D["short_service_only"] = D.energy_kwh > D.usable_kwh
D["arrive_sec"] = D.end_sec + D.pullin_km / DEADHEAD_KMH * 3600
D["leave_sec"] = D.start_sec - D.pullout_km / DEADHEAD_KMH * 3600
D["charge_batt_kwh"] = np.minimum(D.energy_total_kwh, D.usable_kwh)
D["in_window"] = D.arrive_sec < TEND
print(D[["km", "depot_run_km", "energy_kwh", "energy_total_kwh", "min_soc_kwh", "shortfall_kwh"]].describe().round(1).to_string())
print()
print("duties short (with depot runs):", int((D.flag == "short").sum()), "| short on service km alone:", int(D.short_service_only.sum()))
check("duties short with depot runs = NB2 duties_deadhead over_range_with_depot_runs",
      int((D.flag == "short").sum()) == int(dead.over_range_with_depot_runs.sum()), int((D.flag == "short").sum()), int(dead.over_range_with_depot_runs.sum()))
check("duties short on service km = NB2 over_range_service_only",
      int(D.short_service_only.sum()) == int(dead.over_range_service_only.sum()), int(D.short_service_only.sum()), int(dead.over_range_service_only.sum()))
print("duties returning after 06:00 (charge outside the window):", int((~D.in_window).sum()), "on lines",
      ", ".join(sorted(D.loc[~D.in_window, "line_id"].unique(), key=lambda s: (len(s), s))))
print("duties whose next-day pull-out is before 06:00 (window really shorter):", int((D.leave_sec < 6 * 3600).sum()))
""")

md(r"""
### 2.3 Which duties are electric in each scenario and year
""")

code(r"""
YEARS = list(range(2026, 2036))
SCEN = [0, 1]
bev = lys[lys.tech == "BEV"][["line_id", "scenario", "year"]]
E = D[["duty_id", "line_id"]].merge(bev, on="line_id")
E = E[E.year.isin(YEARS)]
cnt = E.groupby(["scenario", "year"]).duty_id.size().unstack("scenario").rename(columns={0: "S0 duties", 1: "S1 duties"})
cnt["S0 lines"] = E[E.scenario == 0].groupby("year").line_id.nunique()
cnt["S1 lines"] = E[E.scenario == 1].groupby("year").line_id.nunique()
print("electric duties and lines by year (total duties", len(D), ", lines", D.line_id.nunique(), ")")
print(cnt.fillna(0).astype(int).to_string())
""")

md(r"""
### 2.4 Charging through the night
`charge_depot` takes the buses of one depot (return time, grid energy needed) and returns the depot load per 15-minute step in
both modes, plus the energy each bus misses under managed charging.
""")

code(r'''
EDGES = T0 + DT * np.arange(NSTEP + 1)


def charge_depot(arrive, need_grid, leave=None):
    """arrive: return time (s); need_grid: grid kWh. Only buses back before 06:00. Returns kW per step (unmanaged, managed), unmet kWh.
    leave (optional, sensitivity only): next-day pull-out time (s, same day clock); managed charging must then finish by
    min(06:00, pull-out). Without it every bus may charge until 06:00 (main case)."""
    arrive = np.asarray(arrive, float)
    need = np.asarray(need_grid, float).copy()
    nb = len(need)
    un = np.zeros(NSTEP)
    man = np.zeros(NSTEP)
    if nb == 0:
        return un, man, need
    # unmanaged: 100 kW from max(23:00, arrival) until full
    s = np.maximum(arrive, T0)
    e = s + need / CHARGER_KW * 3600
    ov = np.clip(np.minimum(e[:, None], EDGES[None, 1:]) - np.maximum(s[:, None], EDGES[None, :-1]), 0, None)
    un = CHARGER_KW * ov.sum(axis=0) / DT
    # managed: flattest depot load that still delivers everything by 06:00, per-bus cap 100 kW
    avail = np.ceil((np.maximum(arrive, T0) - T0) / DT).astype(int)
    if leave is None:
        dl = np.full(nb, NWIN)
    else:
        dl = np.clip(np.floor((np.asarray(leave, float) + 86400 - T0) / DT).astype(int), 0, NWIN)
    h = DT / 3600
    for k in range(NWIN):
        present = (avail <= k) & (dl > k) & (need > 1e-9)
        if not present.any():
            continue
        live = (dl > k) & (need > 1e-9)
        # smallest flat rate from now on: j = k, everything still to deliver by 06:00; j > k, buses that return at step j or later
        rate = max((need[live].sum() if j == k else need[live & (avail >= j)].sum()) / ((NWIN - j) * h) for j in range(k, NWIN))
        if leave is not None:   # sensitivity: energy that must be in before an earlier pull-out
            rate = max([rate] + [need[live & (dl <= j)].sum() / ((j - k) * h) for j in range(k + 1, NWIN)])
        cap = np.where(present, np.minimum(CHARGER_KW, need / h), 0.0)
        must = np.where(present, np.clip((need - CHARGER_KW * (dl - k - 1) * h) / h, 0, None), 0.0)
        must = np.minimum(must, cap)
        P = min(max(rate, must.sum()), cap.sum())
        x = must.copy()
        R = P - x.sum()
        for _ in range(20):
            room = cap - x
            act = room > 1e-9
            if R <= 1e-9 or not act.any():
                break
            w = np.where(act, need / np.maximum(dl - k, 1), 0.0)   # urgency; equals need x const when all leave at 06:00
            add = np.minimum(room, R * w / w.sum())
            x += add
            R -= add.sum()
        man[k] = x.sum()
        need = need - x * h
    return un, man, np.clip(need, 0, None)


# quick test: 2 buses back before 23:00 needing 350 kWh each, 1 back at 02:00 needing 200 kWh
u, m, left = charge_depot([80000, 81000, 93600], [350, 350, 200])
print("test unmanaged peak kW", u.max(), "| managed peak kW", round(m.max(), 1), "| flat ideal", round(900 / 7, 1),
      "| energy kWh un/man", round(u.sum() * DT / 3600, 1), round(m.sum() * DT / 3600, 1), "| unmet", left.round(2))
''')

md(r"""
### 2.5 Run S0 and S1 for 2026-2035
For every scenario, year and depot: electric duties, duties short, battery and grid energy, both load curves, the peak of each,
and a comparison with the connection. Depots with no electric duty in a year get a zero row so every combination exists.
""")

code(r'''
conn = F3.set_index("depot_name").connection_mw_estimate.astype(float)
LA_ELIPA_NOW_MW, LA_ELIPA_OPEN, SANCH_MW, SANCH_YEAR = 0.04, 2029, 8.0, 2027   # V/D from NB2 (connection timeline, committed works)


def conn_committed(d, y):
    if d == "La Elipa":
        return LA_ELIPA_NOW_MW if y < LA_ELIPA_OPEN else conn[d]
    if d == "Sanchinarro" and y >= SANCH_YEAR:
        return max(conn[d], SANCH_MW)
    return conn[d]


def run_case(Dsel):
    """Dsel: the electric duties of one case. Returns (summary rows, load rows, per-duty unmet)."""
    srows, lrows, unmet = [], [], pd.Series(0.0, index=Dsel.index)
    for dep in F3.depot_name:
        X = Dsel[Dsel.depot_name == dep]
        W = X[X.in_window]
        un, man, left = charge_depot(W.arrive_sec.values, W.charge_batt_kwh.values / EFF)
        unmet.loc[W.index] = left
        srows.append(dict(depot_name=dep, electric_duties=len(X), duties_short=int((X.flag == "short").sum()),
                          peak_mw_unmanaged_sim=round(un.max() / 1000, 3), peak_mw_managed_sim=round(man.max() / 1000, 3),
                          connection_mw_estimate=conn[dep],
                          battery_mwh_service=round(X.energy_kwh.sum() / 1000, 3),
                          battery_mwh_window=round(W.charge_batt_kwh.sum() / 1000, 3),
                          grid_mwh_unmanaged=round(un.sum() * DT / 3.6e6, 3), grid_mwh_managed=round(man.sum() * DT / 3.6e6, 3),
                          shortfall_mwh=round(X.shortfall_kwh.sum() / 1000, 3),
                          outside_window_mwh=round(X.loc[~X.in_window, "charge_batt_kwh"].sum() / 1000, 3),
                          unmet_managed_mwh=round(left.sum() / 1000, 3),
                          unmanaged_after_0600_mwh=round(un[NWIN:].sum() * DT / 3.6e6, 3)))
        for k in range(NSTEP):
            lrows.append(dict(depot_name=dep, time_step=STEP_LABEL[k], mw_unmanaged=un[k] / 1000, mw_managed=man[k] / 1000))
    return srows, lrows, unmet


summ, loads, batt = [], [], []
for sc in SCEN:
    for y in YEARS:
        ids = set(E.loc[(E.scenario == sc) & (E.year == y), "duty_id"])
        Dsel = D[D.duty_id.isin(ids)]
        s_rows, l_rows, unmet = run_case(Dsel)
        for r in s_rows:
            r.update(scenario=sc, year=y, connection_mw_committed=conn_committed(r["depot_name"], y))
        for r in l_rows:
            r.update(scenario=sc, year=y)
        summ += s_rows
        loads += l_rows
        b = Dsel.assign(scenario=sc, year=y, unmet_managed_kwh=unmet.round(3))
        batt.append(b)
    print(f"S{sc} done: {len(summ)} summary rows so far")

S = pd.DataFrame(summ)
S["over_connection_unmanaged"] = S.peak_mw_unmanaged_sim > S.connection_mw_estimate
S["over_connection_managed"] = S.peak_mw_managed_sim > S.connection_mw_estimate
S["over_committed_managed"] = S.peak_mw_managed_sim > S.connection_mw_committed
S = S[["scenario", "year", "depot_name", "electric_duties", "duties_short", "peak_mw_unmanaged_sim", "peak_mw_managed_sim",
       "connection_mw_estimate", "over_connection_unmanaged", "over_connection_managed",
       "battery_mwh_service", "battery_mwh_window", "grid_mwh_unmanaged", "grid_mwh_managed", "shortfall_mwh",
       "outside_window_mwh", "unmet_managed_mwh", "unmanaged_after_0600_mwh", "connection_mw_committed", "over_committed_managed"]]
print(S.shape)
print(S[S.year.isin([2026, 2028, 2030, 2035])].to_string(index=False))
''')

code(r"""
L = pd.DataFrame(loads).melt(id_vars=["scenario", "year", "depot_name", "time_step"], value_vars=["mw_unmanaged", "mw_managed"],
                             var_name="mode", value_name="mw")
L["mode"] = L["mode"].str.replace("mw_", "", regex=False)
L["mw"] = L.mw.round(4)
L["connection_mw_estimate"] = L.depot_name.map(conn)
order = {lab: i for i, lab in enumerate(STEP_LABEL)}
L = L.sort_values(["scenario", "year", "depot_name", "mode", "time_step"], key=lambda c: c.map(order) if c.name == "time_step" else c)
L = L[["scenario", "year", "depot_name", "mode", "time_step", "mw", "connection_mw_estimate"]].reset_index(drop=True)

DB = pd.concat(batt, ignore_index=True)
DB["arrive_depot"] = [f"{int(t // 3600) % 24:02d}:{int(t % 3600 // 60):02d}" for t in DB.arrive_sec]
DB = DB[["scenario", "year", "duty_id", "line_id", "depot_name", "bus_type", "km", "energy_kwh", "min_soc_kwh", "shortfall_kwh", "flag",
         "depot_run_km", "energy_total_kwh", "usable_kwh", "arrive_depot", "in_window", "unmet_managed_kwh"]]
for c in ["km", "energy_kwh", "min_soc_kwh", "shortfall_kwh", "depot_run_km", "energy_total_kwh"]:
    DB[c] = DB[c].round(3)

DB.to_csv(SIM / "duty_battery.csv", index=False, encoding="utf-8")
L.to_csv(SIM / "depot_hourly_load.csv", index=False, encoding="utf-8")
S.to_csv(SIM / "sim_summary.csv", index=False, encoding="utf-8")
for n, df in [("duty_battery.csv", DB), ("depot_hourly_load.csv", L), ("sim_summary.csv", S)]:
    print(f"saved {(SIM / n).relative_to(BASE)}: {df.shape}")
check("depot_hourly_load has 2 scenarios x 10 years x 5 depots x 2 modes x all steps", len(L) == 2 * 10 * 5 * 2 * NSTEP, len(L), 2 * 10 * 5 * 2 * NSTEP)
check("sim_summary has 2 x 10 x 5 rows", len(S) == 100, len(S), 100)
""")

md(r"""
### 2.6 Duty timeline for the map (`duty_timeline.json`)
One record per duty: depot, bus type, pull-out and pull-in times, and per trip the shape it follows (index into
`route_shapes.geojson`), departure and arrival in seconds from midnight of the service day, and the battery level (kWh)
at the end of the trip. The map moves the dot along the shape between departure and arrival. Battery levels do not depend on
the year; the map shows them only for lines that are `BEV` in `line_year_state.csv` for the chosen scenario and year.
""")

code(r"""
shape_ids = [f["properties"]["shape_id"] for f in shapes["features"]]
sidx = {s: i for i, s in enumerate(shape_ids)}
T = trips.sort_values(["duty_id", "dep_sec"]).copy()
cov = T.shape_id.isin(sidx).mean()
check("every duty trip has its shape in route_shapes.geojson", cov == 1, f"{cov:.2%}", "100.00%", "share of trips")
T = T.merge(D[["duty_id", "kwh_km", "usable_kwh", "pullout_km"]], on="duty_id")
T["used"] = (T.groupby("duty_id").km.cumsum() + T.pullout_km) * T.kwh_km
T["soc_end"] = (T.usable_kwh - T.used).round(1)
dep_list = list(F3.depot_name)
recs = []
for did, g in T.groupby("duty_id", sort=True):
    r = D.loc[D.duty_id == did].iloc[0]
    recs.append({"id": did, "l": r.line_id, "d": dep_list.index(r.depot_name), "b": "A" if r.bus_type == "Articulated" else "S",
                 "po": [int(r.leave_sec), int(r.start_sec)], "pi": [int(r.end_sec), int(r.arrive_sec)],
                 "soc_end": round(float(r.min_soc_kwh), 1),
                 "tr": [[sidx.get(s, -1), int(a), int(b), float(c)] for s, a, b, c in zip(g.shape_id, g.dep_sec, g.arr_sec, g.soc_end)]})
TL = {"meta": {"label": "MODELLED (supplementary): M20 day simulation, NB4. Not a mandatory output.",
               "time_unit": "seconds after 00:00 of the service day (values above 86400 run past midnight)",
               "battery": "kWh remaining; usable = fixed range x fixed kWh/km (390 Standard, 444 Articulated); negative = shortfall",
               "fields": {"l": "line_id", "d": "index into depots", "b": "bus type S/A", "po": "[leave depot, first departure]",
                          "pi": "[last arrival, back at depot]", "soc_end": "kWh on return to depot",
                          "tr": "[shape index, departure, arrival, kWh at end of trip]"},
               "depots": [{"name": n, "lat": float(f3.loc[n, "latitude"]), "lon": float(f3.loc[n, "longitude"])} for n in dep_list],
               "shapes": shape_ids, "usable_kwh": USABLE, "deadhead_kmh": DEADHEAD_KMH},
      "duties": recs}
p = SIM / "duty_timeline.json"
p.write_text(json.dumps(TL, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
mb = p.stat().st_size / 1e6
print(f"saved {p.relative_to(BASE)}: {len(recs)} duties, {sum(len(r['tr']) for r in recs)} trips, {mb:.2f} MB")
check("duty_timeline.json under 15 MB", mb < 15, round(mb, 2), 15)
check("duty_timeline.json has every duty", len(recs) == len(D), len(recs), len(D))
""")

# =====================================================================================
md(r"""
## 3. Validation against File 3
**Energy.** File 3 is the full-electric screening case: every assigned line, battery energy before losses. To compare like with
like we run the simulation once with **every line electric** (including line 145, which is hydrogen in File 4). The service
battery energy of the duties should then equal File 3 `night_energy_mwh` to rounding, because duty km add up to File 2
`daily_km` line by line. The energy charged in the window differs, and we break the gap down.

**Power.** The simulated managed peak is compared with File 3 `peak_mw_managed` (= night energy / (7 x 0.90)). The simulated
unmanaged peak counts duties charging at once, which need not equal peak buses.
""")

code(r"""
s_all, l_all, _ = run_case(D)
A = pd.DataFrame(s_all).set_index("depot_name")
A["duties"] = D.groupby("depot_name").size()
V = pd.DataFrame({
    "file3_night_mwh": f3.night_energy_mwh,
    "sim_service_mwh": A.battery_mwh_service,
    "plus_depot_runs_mwh": (D.groupby("depot_name").energy_total_kwh.sum() / 1000 - A.battery_mwh_service).round(3),
    "minus_shortfall_mwh": -A.shortfall_mwh,
    "minus_outside_window_mwh": -A.outside_window_mwh,
    "sim_window_mwh": A.battery_mwh_window,
    "file3_managed_mw": f3.peak_mw_managed,
    "sim_managed_mw": A.peak_mw_managed_sim,
    "file3_buses": f3.buses_assigned,
    "duties": A.duties,
    "file3_unmanaged_mw": f3.peak_mw_unmanaged,
    "sim_unmanaged_mw": A.peak_mw_unmanaged_sim,
    "unmet_managed_mwh": A.unmet_managed_mwh,
})
print(V.to_string())
print()
for d in V.index:
    check(f"{d}: simulated service battery MWh = File 3 night_energy_mwh", abs(V.loc[d, "sim_service_mwh"] - V.loc[d, "file3_night_mwh"]) <= 0.01,
          V.loc[d, "sim_service_mwh"], V.loc[d, "file3_night_mwh"], "all lines electric; tolerance 0.01 MWh")
recon = V.sim_service_mwh + V.plus_depot_runs_mwh + V.minus_shortfall_mwh + V.minus_outside_window_mwh - V.sim_window_mwh
check("window energy = service + depot runs - shortfall - outside window (all depots)", recon.abs().max() <= 0.01,
      round(float(recon.abs().max()), 4), 0, "largest gap, MWh")
gap = (V.sim_managed_mw / V.file3_managed_mw - 1) * 100
print("\nmanaged peak, simulation vs File 3 (%):", gap.round(1).to_dict())
print("window energy vs File 3 night energy (%):", ((V.sim_window_mwh / V.file3_night_mwh - 1) * 100).round(1).to_dict())
""")

code(r"""
# Same comparison in S1 2030, the first year S1 is fully zero-emission (line 145 is hydrogen, so it is not charged).
s30 = S[(S.scenario == 1) & (S.year == 2030)].set_index("depot_name")
h2_dep = F2.set_index("line_id").loc["145", "depot_name"]
c = pd.DataFrame({"file3_night_mwh": f3.night_energy_mwh, "S1_2030_service_mwh": s30.battery_mwh_service,
                  "file3_managed_mw": f3.peak_mw_managed, "S1_2030_managed_mw": s30.peak_mw_managed_sim,
                  "connection_mw": s30.connection_mw_estimate, "S1_2030_unmanaged_mw": s30.peak_mw_unmanaged_sim})
c["gap_mwh"] = (c.S1_2030_service_mwh - c.file3_night_mwh).round(3)
print(c.to_string())
print(f"\nhydrogen line 145 sits at {h2_dep}: its File 3 energy is {h2_mwh:.3f} MWh a day, so the S1 2030 gap there should be -{h2_mwh:.3f}.")
check(f"S1 2030 {h2_dep} gap = minus the hydrogen line", abs(c.loc[h2_dep, "gap_mwh"] + h2_mwh) <= 0.01, c.loc[h2_dep, "gap_mwh"], round(-h2_mwh, 3))
others = c.drop(index=h2_dep).gap_mwh.abs().max()
check("S1 2030 other depots: simulated service MWh = File 3", others <= 0.01, others, 0, "largest gap, MWh")
""")

md(r"""
**Sensitivity (supplementary): buses that leave before 06:00.** In the main case every bus may charge until 06:00, as the
brief's window says. But many duties pull out before 06:00 the next morning. Here managed charging must finish by each bus's own
pull-out (the same duty the next day), still capped at 100 kW. S1 2030, every line electric except the hydrogen line.
""")

code(r"""
rows = []
b = D[D.duty_id.isin(E.loc[(E.scenario == 1) & (E.year == 2030), "duty_id"])]
for dep in F3.depot_name:
    W = b[(b.depot_name == dep) & b.in_window]
    _, m0, left0 = charge_depot(W.arrive_sec.values, W.charge_batt_kwh.values / EFF)
    _, m1, left1 = charge_depot(W.arrive_sec.values, W.charge_batt_kwh.values / EFF, leave=W.leave_sec.values)
    rows.append(dict(depot_name=dep, buses_in_window=len(W), buses_leaving_before_0600=int((W.leave_sec < 6 * 3600).sum()),
                     managed_mw_window_0600=round(m0.max() / 1000, 3), managed_mw_own_pullout=round(m1.max() / 1000, 3),
                     connection_mw=conn[dep], unmet_mwh_0600=round(left0.sum() / 1000, 3), unmet_mwh_own_pullout=round(left1.sum() / 1000, 3)))
SENS = pd.DataFrame(rows)
SENS["increase_pct"] = ((SENS.managed_mw_own_pullout / SENS.managed_mw_window_0600 - 1) * 100).round(1)
lab = lambda r: "Ready" if r <= 1 else ("Upgrade" if r <= 1.5 else "Critical")
SENS["label_0600"] = [lab(a / c) for a, c in zip(SENS.managed_mw_window_0600, SENS.connection_mw)]
SENS["label_own_pullout"] = [lab(a / c) for a, c in zip(SENS.managed_mw_own_pullout, SENS.connection_mw)]
print(SENS.to_string(index=False))
SENS.to_csv(SIM / "sens_pullout_deadline_S1_2030.csv", index=False)
print("saved", (SIM / "sens_pullout_deadline_S1_2030.csv").relative_to(BASE), SENS.shape)
""")

# =====================================================================================
md(r"""
## 4. Two charts
1. The depot load through the night for the **most constrained depot in S1 2030** (highest managed peak relative to its connection),
   both modes, with the connection line.
2. The number of **flagged duties by line** in S1 2030 (every line electric except the hydrogen line).
""")

code(r"""
s30 = S[(S.scenario == 1) & (S.year == 2030)].copy()
s30["ratio_managed"] = s30.peak_mw_managed_sim / s30.connection_mw_estimate
worst = s30.sort_values("ratio_managed", ascending=False).iloc[0]
print(s30[["depot_name", "peak_mw_unmanaged_sim", "peak_mw_managed_sim", "connection_mw_estimate", "ratio_managed"]].round(2).to_string(index=False))
print("most constrained depot in S1 2030:", worst.depot_name)
Lw = L[(L.scenario == 1) & (L.year == 2030) & (L.depot_name == worst.depot_name)]
fig, ax = plt.subplots(figsize=(10, 4.5))
x = np.arange(NSTEP)
for mode, col, lab in [("unmanaged", "#c0392b", "Unmanaged: every bus at 100 kW from 23:00 or arrival"),
                       ("managed", "#1f77b4", "Managed: energy spread over 23:00-06:00, max 100 kW a bus")]:
    y = Lw[Lw["mode"] == mode].set_index("time_step").reindex(STEP_LABEL).mw.values
    ax.step(x, y, where="post", color=col, lw=2, label=lab)
ax.axhline(worst.connection_mw_estimate, color="black", ls="--", lw=1.5, label=f"Connection estimate (File 3): {worst.connection_mw_estimate} MW")
ax.axvspan(0, NWIN, color="#f1c40f", alpha=0.12, label="Charging window 23:00-06:00")
ax.set_xticks(x[::4]); ax.set_xticklabels(STEP_LABEL[::4])
ax.set_ylabel("Depot grid load (MW)"); ax.set_xlabel("Time of night")
ax.set_title(f"{worst.depot_name}, S1 2030: depot load through the night (modelled, supplementary)")
ax.legend(loc="upper right", fontsize=8); ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(SIM / "chart_depot_night_load.png", dpi=150)
plt.show()
print("saved", (SIM / "chart_depot_night_load.png").relative_to(BASE))
""")

code(r"""
b30 = DB[(DB.scenario == 1) & (DB.year == 2030)]
fl = b30[b30.flag == "short"].groupby(["line_id", "bus_type"]).agg(duties_short=("duty_id", "size"), shortfall_kwh=("shortfall_kwh", "sum")).reset_index()
fl["duties"] = fl.line_id.map(b30.groupby("line_id").size())
fl["strategy"] = fl.line_id.map(f2i.charging_strategy)
fl = fl.sort_values(["duties_short", "shortfall_kwh"], ascending=True)
print(f"S1 2030: {len(b30)} electric duties, {int((b30.flag == 'short').sum())} short, on {fl.line_id.nunique()} lines")
print(fl.sort_values("duties_short", ascending=False).to_string(index=False))
fig, ax = plt.subplots(figsize=(8, max(4, 0.28 * len(fl))))
cols = ["#e67e22" if b == "Articulated" else "#7f8c8d" for b in fl.bus_type]
ax.barh([f"{l} *" if s == "Opportunity" else str(l) for l, s in zip(fl.line_id, fl.strategy)], fl.duties_short, color=cols)
for i, (n, t) in enumerate(zip(fl.duties_short, fl.duties)):
    ax.text(n + 0.05, i, f"{n} of {t}", va="center", fontsize=7)
ax.set_xlabel("Duties that run short of battery (overnight charge only, with depot runs)")
ax.set_ylabel("Line")
ax.set_title("Flagged duties by line, S1 2030 (modelled, supplementary)\ngrey = Standard bus, orange = Articulated, * = Opportunity line in File 2")
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(SIM / "chart_flagged_duties_by_line.png", dpi=150)
plt.show()
print("saved", (SIM / "chart_flagged_duties_by_line.png").relative_to(BASE))
""")

# =====================================================================================
md(r"""
## 5. What the simulation adds to H1 and H2
The numbers below are computed from the tables above; the paragraph that follows reads them.
""")

code(r"""
tot, short = len(b30), int((b30.flag == "short").sum())
print(f"H1: S1 2030, {short} of {tot} electric duties ({short / tot:.1%}) run short with depot runs; "
      f"{int(D[D.duty_id.isin(b30.duty_id)].short_service_only.sum())} on service km alone.")
print(f"    lines with at least one short duty: {fl.line_id.nunique()} of {b30.line_id.nunique()}; total shortfall "
      f"{b30.shortfall_kwh.sum() / 1000:.2f} MWh a day = {b30.shortfall_kwh.sum() / b30.energy_total_kwh.sum():.2%} of the energy used")
top = fl.sort_values("duties_short", ascending=False).head(8)
print("    most affected lines:", ", ".join(f"{l} ({n})" for l, n in zip(top.line_id, top.duties_short)))
by_s = fl.groupby("strategy").agg(lines=("line_id", "size"), duties_short=("duties_short", "sum"), shortfall_kwh=("shortfall_kwh", "sum"))
print("    split by File 2 charging_strategy (Rule 2 vehicle-block sensitivity):")
print(by_s.round(1).to_string())
print(f"    lines {', '.join(sorted(fl.loc[fl.strategy == 'Depot', 'line_id'], key=lambda s: (len(s), s)))} are Depot in File 2 but have at least one short duty")
print()
first = []
for sc in SCEN:
    for dep in F3.depot_name:
        X = S[(S.scenario == sc) & (S.depot_name == dep)].sort_values("year")
        row = {"scenario": f"S{sc}", "depot": dep}
        for mode in ["unmanaged", "managed"]:
            yrs = X.loc[X[f"over_connection_{mode}"], "year"]
            row[f"first_year_over_{mode}"] = int(yrs.min()) if len(yrs) else None
            row[f"peak_{mode}_2030"] = float(X.loc[X.year == 2030, f"peak_mw_{mode}_sim"].iloc[0])
        yrs = X.loc[X.over_committed_managed, "year"]
        row["first_year_over_committed_managed"] = int(yrs.min()) if len(yrs) else None
        row["connection_mw"] = conn[dep]
        first.append(row)
FY = pd.DataFrame(first)
for c in [c for c in FY.columns if c.startswith("first_year")]:
    FY[c] = FY[c].astype("Int64")
print("H2: first year each depot's simulated peak exceeds its File 3 connection (blank = never in 2026-2035)")
print(FY.to_string(index=False))
FY.to_csv(SIM / "first_year_over_connection.csv", index=False)
print("saved", (SIM / "first_year_over_connection.csv").relative_to(BASE), FY.shape)
""")

if TEXT.exists():
    md(TEXT.read_text(encoding="utf-8"))
else:
    md("*(Paragraph to be written after the first run.)*")

# =====================================================================================
md(r"""
## 6. Read the simulation tables back from disk
The mandatory files are not written here (NB2 and NB3 write them; section 1 read them back). These cells read the saved
simulation tables back and print columns, dtypes, row count and the first 10 rows, then the final check count.
""")

code(r"""
for n in ["duty_battery.csv", "depot_hourly_load.csv", "sim_summary.csv"]:
    df = pd.read_csv(SIM / n, dtype={"line_id": str} if n == "duty_battery.csv" else None)
    show(f"analysis/handoff/sim/{n}", df)
tl = json.loads((SIM / "duty_timeline.json").read_text(encoding="utf-8"))
print("duty_timeline.json:", len(tl["duties"]), "duties | meta keys", list(tl["meta"]), "| first record:")
print(json.dumps(tl["duties"][0])[:400])
""")

code(r"""
CHK = pd.DataFrame(RESULTS)
CHK.to_csv(SIM / "m19_checks.csv", index=False)
print("all checks in this notebook (M19 + M20):")
print(CHK.status.value_counts().to_string())
print("FAIL:", int((CHK.status == "FAIL").sum()), "| SKIPPED:", int((CHK.status == "SKIPPED").sum()))
""")

nb = nbformat.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
    "language_info": {"name": "python"},
}
DST.parent.mkdir(parents=True, exist_ok=True)
nbformat.write(nb, str(DST))
print("wrote", DST, len(cells), "cells")
