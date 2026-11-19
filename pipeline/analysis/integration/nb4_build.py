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

The simulation is **not** a mandatory output. It uses only the brief's fixed parameters (consumption and range of each bus type,
charger power, charging window and charging efficiency: all read from the settings and printed in section 0) plus a few labelled
assumptions (section 2.1), each of which is tested in section 3.1. Its tables feed the interactive HTML, which displays them as
"modelled".

How it serves our argument:
* **H1 (line):** how many duties would run short of battery with only an overnight depot charge, and on which lines.
* **H2 (depot):** which depots exceed their grid connection, in which charging mode, and from which year.

Evidence tags: **V** verified source, **D** derived from source data, **P** proxy, **A** assumption.

**Saved tables** (folder `pipeline/analysis/handoff/sim/`): `duty_battery.csv`, `depot_hourly_load.csv`, `sim_summary.csv`,
`duty_timeline.json`, `assumption_tests.csv`, and two charts (`chart_depot_night_load.png`, `chart_flagged_duties_by_line.png`).
""")

md(r"""
## 0. Setup
The first cell finds the project folder, loads the settings and prints the brief's fixed values the notebook uses. The project
folder is the folder named in the environment variable `PIPELINE_PROJECT_ROOT` when that is set; on Google Colab, the one folder
on the mounted Drive that holds `pipeline/settings/`; on a computer, the first folder above the current one that holds
`pipeline/settings/`. Every input is a table saved by NB1-NB3 (`analysis/files/` and `analysis/handoff/`); nothing is downloaded.
No brief value and no CO2 factor is typed in this notebook: each one is read from the settings (`load_settings`).
""")

code(r'''
import os, sys, json, math, time
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt

# ---- the project folder and the settings: the same search as the NB2b set-up cell (decisions D-035 and D-036): ----
# ---- no typed path to one person's computer or Drive, and no typed brief value ----
# The project folder is, in this order:
#   1. the folder named in the environment variable PIPELINE_PROJECT_ROOT, when that is set;
#   2. on Google Colab: Drive is mounted, and the mounted Drive is searched for the one folder that holds
#      pipeline/settings/;
#   3. on a computer: the first folder, walking up from the current folder, that holds pipeline/settings/.
# Only the settings are imported from the project, so no package is needed that Colab does not have.
ROOT_VARIABLE = "PIPELINE_PROJECT_ROOT"
DRIVE_MOUNT = "/content/drive"
HOW_TO_NAME = (
    "To name the project folder yourself, run this in a new cell above this one and then run this cell again: "
    f"import os; os.environ['{ROOT_VARIABLE}'] = '<the folder that holds pipeline/>'"
)


def is_project(folder):
    """True when the folder holds pipeline/settings/."""
    return (Path(folder) / "pipeline" / "settings").is_dir()


def search_drive(drive):
    """Return the one folder under `drive` that holds pipeline/settings/; stop with a clear message otherwise."""
    hits = []
    for folder, subfolders, _files in os.walk(drive):
        if is_project(folder):
            hits.append(Path(folder))
            subfolders[:] = []
        else:
            subfolders[:] = sorted(name for name in subfolders if not name.startswith("."))
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise RuntimeError(f"Project folder not found: no folder under {drive} holds 'pipeline/settings/'. {HOW_TO_NAME}")
    raise RuntimeError(
        f"More than one project folder found under {drive}: {', '.join(str(h) for h in hits)}. "
        f"Name the one to use. {HOW_TO_NAME}"
    )


def colab_drive():
    """Return Colab's Drive module when google.colab can be imported (the notebook runs on Colab), else None."""
    try:
        from google.colab import drive
    except ImportError:
        return None
    return drive


named = os.environ.get(ROOT_VARIABLE, "").strip()
if named:
    if not is_project(named):
        raise RuntimeError(f"{ROOT_VARIABLE} is set to '{named}', but that folder does not hold 'pipeline/settings/'. {HOW_TO_NAME}")
    found = Path(named)
elif colab_drive() is not None:
    colab_drive().mount(DRIVE_MOUNT)
    found = search_drive(DRIVE_MOUNT)
else:
    here = Path.cwd().resolve()
    found = next((c for c in [here, *here.parents] if is_project(c)), None)
    assert found is not None, "no folder above the current folder holds 'pipeline/settings/'"
if str(found) not in sys.path:
    sys.path.insert(0, str(found))
from pipeline.settings import load_settings

BASE = Path(found) / "pipeline"
assert BASE.is_dir(), "folder 'pipeline' not found"
SETTINGS = load_settings()
FILES, HANDOFF = BASE / "analysis" / "files", BASE / "analysis" / "handoff"
SIM = HANDOFF / "sim"
SIM.mkdir(parents=True, exist_ok=True)
print("BASE found ->", BASE.name, "| settings loaded:", len(SETTINGS), "entries")
print("pandas", pd.__version__, "| numpy", np.__version__, "| matplotlib", matplotlib.__version__)
print("mandatory files present:", sorted(p.name for p in FILES.glob("File_*.csv")))

# ---- the brief's fixed values (V, brief Section 4.5) and the CO2 factors (V), read from the settings ----
BT = {v["bus_type"]: v for v in SETTINGS["BUS_TYPES"].values()}
KWH_KM = {k: v["kwh_per_km"] for k, v in BT.items()}             # V brief: consumption per bus type, kWh per km
RANGE_KM = {k: v["range_km"] for k, v in BT.items()}             # V brief: range per bus type, km
CHARGER_KW = SETTINGS["CHARGER_KW"]                              # V brief: charger power, kW
CHARGE_HOURS = SETTINGS["CHARGE_HOURS"]                          # V brief: length of the charging window, hours
WINDOW_START, WINDOW_END = SETTINGS["CHARGE_WINDOW"]             # V brief: the charging window, clock times
WINDOW = f"{WINDOW_START}-{WINDOW_END}"
EFF = SETTINGS["GRID_EFF"]                                       # V brief: charging efficiency
SERVICE_DAYS = SETTINGS["SERVICE_DAYS_PER_YEAR"]                 # V brief: equivalent service days a year
EF_ELEC = SETTINGS["ELEC_TCO2_PER_MWH"]                          # V: REE 2025 annual, t CO2e per MWh
EF_CNG = SETTINGS["CNG_KGCO2_PER_KG"] / 1000                     # V: MITECO 2025, t CO2e per kg CNG
print("brief values from the settings: kWh per km", KWH_KM, "| range km", RANGE_KM)
print(f"  charger {CHARGER_KW} kW | charging window {WINDOW} ({CHARGE_HOURS} h) | charging efficiency {EFF} | service days a year {SERVICE_DAYS}")
print(f"CO2 factors from the settings: electricity {EF_ELEC} t CO2e per MWh | CNG {EF_CNG * 1000} kg CO2e per kg ({SETTINGS['CNG_FACTOR_ROW']})")
''')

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
# params.json is the copy of the settings NB1 saved with its tables. The values used here come from the settings (section 0);
# the copy is only compared with them, so a table made with other settings stops the run here.
params = json.loads((HANDOFF / "params.json").read_text(encoding="utf-8"))
SAME = {
    "bus types (consumption, range)": params["BUS_TYPES"] == SETTINGS["BUS_TYPES"],
    "charger, window, efficiency, service days": [params[k] for k in ("CHARGER_KW", "CHARGE_HOURS", "GRID_EFF", "SERVICE_DAYS_PER_YEAR")]
    == [CHARGER_KW, CHARGE_HOURS, EFF, SERVICE_DAYS] and list(params["CHARGE_WINDOW"]) == [WINDOW_START, WINDOW_END],
    "reference date": params["GTFS_DATE"] == SETTINGS["GTFS_DATE"],
    "CO2 factors NB1 resolved from the evidence tables": (params["RESOLVED"]["ELEC_TCO2_PER_MWH"], params["RESOLVED"]["CNG_KGCO2_PER_KG"])
    == (SETTINGS["ELEC_TCO2_PER_MWH"], SETTINGS["CNG_KGCO2_PER_KG"]),
}
print("analysis/handoff/params.json (NB1) agrees with the settings on:", SAME)
assert all(SAME.values()), "params.json and the settings differ: run NB1 again with the current settings"
REF_DATE = pd.to_datetime(SETTINGS["GTFS_DATE"], format="%Y%m%d").strftime("%Y-%m-%d")
fb = pd.read_csv(HANDOFF / "fleet_baseline.csv")
BASE_FLEET = int(fb.n_buses.sum())
BASE_ZE = int(fb.loc[fb.zero_emission.astype(str).str.lower() == "true", "n_buses"].sum())
print("File 2 reference date (GTFS service day, settings):", REF_DATE)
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
             f"File 1 energy_full_bev_mwh_day = daily_bus_km x {KWH_KM['Standard']:.2f} / 1000, all rows with km",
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
        e = (F1.loc[has_km, "daily_bus_km"] * KWH_KM["Standard"] / 1000 - F1.loc[has_km, "energy_full_bev_mwh_day"]).abs()
        check(F1_CHECKS[6], (e <= 0.01).all(), round(float(e.max()), 4), 0, "largest gap, MWh")
        ef = EF_ELEC * 1000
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
# The fixed consumption (KWH_KM), range (RANGE_KM), charger power, window hours and efficiency are the settings values of section 0.
kpb = F2.daily_km / F2.peak_buses
check("File 2 km_per_bus_day = daily_km / peak_buses", (kpb - F2.km_per_bus_day).abs().max() <= 0.01,
      round(float((kpb - F2.km_per_bus_day).abs().max()), 4), 0, "largest gap, km")
ekb = F2.km_per_bus_day * F2.bus_type.map(KWH_KM)
check("File 2 energy_kwh_bus_day = km_per_bus_day x fixed kWh/km", (ekb - F2.energy_kwh_bus_day).abs().max() <= 0.01,
      round(float((ekb - F2.energy_kwh_bus_day).abs().max()), 4), 0, "largest gap, kWh")
fits = F2.km_per_bus_day <= F2.bus_type.map(RANGE_KM)
bad2 = int(((F2.charging_strategy == "Depot") != fits).sum())
check("Rule 2: Depot if and only if km_per_bus_day <= range", bad2 == 0, bad2, 0, "lines breaking the rule")
check("File 2 non-Depot lines are Opportunity or Not_feasible",
      F2.loc[~fits, "charging_strategy"].isin(["Opportunity", "Not_feasible"]).all(), int((~fits).sum()),
      int(F2.loc[~fits, "charging_strategy"].isin(["Opportunity", "Not_feasible"]).sum()))
check("File 2 line_id unique", F2.line_id.is_unique, F2.line_id.nunique(), len(F2))

u = F3.buses_assigned * CHARGER_KW / 1000
check(f"File 3 peak_mw_unmanaged = buses_assigned x {CHARGER_KW} / 1000", (u - F3.peak_mw_unmanaged).abs().max() <= 0.01,
      round(float((u - F3.peak_mw_unmanaged).abs().max()), 4), 0, "largest gap, MW")
mg = F3.night_energy_mwh / (CHARGE_HOURS * EFF)
check(f"File 3 peak_mw_managed = night_energy_mwh / ({CHARGE_HOURS} x {EFF:.2f})", (mg - F3.peak_mw_managed).abs().max() <= 0.01,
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
* In S1 2030, File 4 electricity equals File 3 night energy x the service days a year / the charging efficiency (both from the
  settings), minus the hydrogen line, which is not battery-electric.
""")

code(r"""
# EF_ELEC (V: REE 2025 annual, t CO2e per MWh) and EF_CNG (V: MITECO 2025, t CO2e per kg CNG) are the settings values of section 0.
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
e3 = (F3.night_energy_mwh.sum() - h2_mwh) * SERVICE_DAYS / EFF
check(f"S1 2030 electricity_mwh = (File 3 night MWh - hydrogen line) x {SERVICE_DAYS} / {EFF:.2f}", abs(e30 - e3) <= 5, e30, round(e3, 3),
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
* **Battery.** Usable battery = the brief's fixed range x the brief's fixed consumption of the bus type, both read from the
  settings; the two results are printed below. So a duty runs short exactly when its km exceed the fixed range, as in the
  mandatory screening (D).
* **Drain.** The bus leaves its depot full, drives the pull-out run (NB2 `duties_deadhead.csv`), runs its trips at the fixed
  kWh per km of its line's bus type, then drives back to its depot. A duty whose battery would go below zero is **flagged**,
  keeps running, and its shortfall in kWh is recorded. No terminal charging, no bus swap.
* **Charging.** The charging window, the charger power and the charging efficiency are the brief's fixed values, read from the
  settings and printed in section 0. Grid energy = battery energy / charging efficiency.
  * **Unmanaged:** each bus draws the full charger power (grid side, the charger nameplate, as in File 3) from the start of the
    window, or from its arrival if later, until full. It may run past the end of the window.
  * **Managed:** the depot spreads its energy as evenly as the arrivals allow over the window: at each 15-minute step the depot
    load is the smallest flat rate that still delivers all remaining energy by the end of the window, shared across the buses
    present, each capped at the charger power. A bus that cannot be filled by the end of the window at full charger power
    records the energy it misses.
* **Assumptions (A)**, also in `register/assumptions/nb4-simulation.csv`; each one is tested in section 3.1:
  * Empty runs to and from the depot at 20 km/h, to time the return.
  * A bus is charged to replace what it used, at most its usable battery. Energy beyond the battery (the shortfall) is not charged
    at night; it is the energy a terminal charger or a second bus would have to supply.
  * A bus that returns after the window ends (night lines) cannot use the window. Its energy is reported as charged outside the
    window.
  * The window ends at the same time for every bus, even if its next duty leaves earlier. The number of such buses is printed.
  * The load curve and the managed rule use 15-minute steps.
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
print("fixed brief values (settings):", {k: SETTINGS[k] for k in ["CHARGER_KW", "CHARGE_HOURS", "CHARGE_WINDOW", "GRID_EFF", "SERVICE_DAYS_PER_YEAR"]})
print("Las Tablas what-if (M16) is passed to the HTML unchanged; it is not simulated here.")
""")

code(r'''
# The brief's fixed values (V, brief Section 4.5) are the settings values of section 0. Below: what is derived from them (D)
# and the simulation's own assumptions (A).
USABLE = {k: RANGE_KM[k] * KWH_KM[k] for k in BT}               # D: usable battery = fixed range x fixed consumption, kWh


def clock_sec(hhmm):
    """Seconds after midnight of a clock time written HH:MM."""
    hours, minutes = hhmm.split(":")
    return int(hours) * 3600 + int(minutes) * 60


T0 = clock_sec(WINDOW_START)                                     # V: start of the window, seconds of the service day
WINDOW_END_SEC = clock_sec(WINDOW_END)                           # V: end of the window as a clock time of the next morning
TEND = WINDOW_END_SEC + 86400                                    # the same moment in seconds of the service day (GTFS: above 86400 = past midnight)
assert TEND - T0 == CHARGE_HOURS * 3600, "the charging window in the settings is not CHARGE_HOURS long"
DT = 900                                                         # A: 15-minute steps
AFTER_WINDOW_H = 3                                               # A: the load curve runs 3 h past the window, because unmanaged charging may run past it
GRID_END = TEND + AFTER_WINDOW_H * 3600
NSTEP, NWIN = (GRID_END - T0) // DT, (TEND - T0) // DT
STEP_LABEL = [f"{((T0 + k * DT) // 3600) % 24:02d}:{((T0 + k * DT) % 3600) // 60:02d}" for k in range(NSTEP)]
DEADHEAD_KMH = 20.0                                              # A: empty-run speed to and from the depot
print("usable battery kWh:", USABLE, "| charger", CHARGER_KW, "kW | efficiency", EFF)
print("time grid:", NSTEP, "steps of", DT // 60, "min from", STEP_LABEL[0], "to", STEP_LABEL[-1], "| window steps", NWIN)
''')

md(r"""
### 2.2 One row per duty: energy, lowest battery level, shortfall, return time
Battery use does not depend on the year: a line keeps its File 2 bus type and depot. So we compute each duty once,
then select the electric duties of each scenario and year.
""")

code(r'''
def duty_rows(duties, dead, f2=None, deadhead_kmh=None):
    """One row per duty: energy, lowest battery level, shortfall, and when the bus leaves and is back at its depot.

    duties: a duty table with the columns of duties.csv (duty_id, line_id, km, start_sec, end_sec).
    dead: the depot-run km of the same duties (duty_id, pullout_km, pullin_km), as in duties_deadhead.csv.
    f2: File 2 (bus type and depot of each line); deadhead_kmh: the empty-run speed. Both default to the main case.
    A different duty table (for example after a duty re-cut) is replayed by passing it here and then calling replay()."""
    f2i = (F2 if f2 is None else f2).set_index("line_id")
    kmh = DEADHEAD_KMH if deadhead_kmh is None else deadhead_kmh
    D = duties.merge(dead[["duty_id", "pullout_km", "pullin_km"]], on="duty_id", how="left", validate="1:1")
    D["depot_name"] = D.line_id.map(f2i.depot_name)
    D["bus_type"] = D.line_id.map(f2i.bus_type)
    D["kwh_km"] = D.bus_type.map(KWH_KM)
    D["usable_kwh"] = D.bus_type.map(USABLE)
    D["depot_run_km"] = D.pullout_km + D.pullin_km
    D["energy_kwh"] = D.km * D.kwh_km                              # service km only: comparable with File 3
    D["energy_total_kwh"] = (D.km + D.depot_run_km) * D.kwh_km     # with the runs to and from the depot
    D["min_soc_kwh"] = D.usable_kwh - D.energy_total_kwh           # drain is monotone, so the lowest level is on return
    D["shortfall_kwh"] = (-D.min_soc_kwh).clip(lower=0)
    D["flag"] = np.where(D.shortfall_kwh > 0, "short", "ok")
    D["short_service_only"] = D.energy_kwh > D.usable_kwh
    D["arrive_sec"] = D.end_sec + D.pullin_km / kmh * 3600
    D["leave_sec"] = D.start_sec - D.pullout_km / kmh * 3600
    D["charge_batt_kwh"] = np.minimum(D.energy_total_kwh, D.usable_kwh)
    D["in_window"] = D.arrive_sec < TEND
    return D


f2i = F2.set_index("line_id")
D = duty_rows(duties, dead)
print("duties without a File 2 line:", int(D.depot_name.isna().sum()), "| without depot-run km:", int(D.pullout_km.isna().sum()))
same = (D.line_id.map(alloc.set_index("line_id").depot_name) == D.depot_name).mean()
check("duty depot from File 2 = depot_alloc.csv", same == 1, f"{same:.1%}", "100.0%", "share of duties")
print(D[["km", "depot_run_km", "energy_kwh", "energy_total_kwh", "min_soc_kwh", "shortfall_kwh"]].describe().round(1).to_string())
print()
print("duties short (with depot runs):", int((D.flag == "short").sum()), "| short on service km alone:", int(D.short_service_only.sum()))
check("duties short with depot runs = NB2 duties_deadhead over_range_with_depot_runs",
      int((D.flag == "short").sum()) == int(dead.over_range_with_depot_runs.sum()), int((D.flag == "short").sum()), int(dead.over_range_with_depot_runs.sum()))
check("duties short on service km = NB2 over_range_service_only",
      int(D.short_service_only.sum()) == int(dead.over_range_service_only.sum()), int(D.short_service_only.sum()), int(dead.over_range_service_only.sum()))
print(f"duties returning after {WINDOW_END} (charge outside the window):", int((~D.in_window).sum()), "on lines",
      ", ".join(sorted(D.loc[~D.in_window, "line_id"].unique(), key=lambda s: (len(s), s))))
print(f"duties whose next-day pull-out is before {WINDOW_END} (window really shorter):", int((D.leave_sec < WINDOW_END_SEC).sum()))
''')

md(r"""
### 2.3 Which duties are electric in each scenario and year
""")

code(r'''
YEARS = list(range(2026, 2036))
SCEN = [0, 1]


def electric_duties(D, lys, years=None):
    """The (duty, scenario, year) rows in which the line of the duty is battery-electric in line_year_state.csv."""
    bev = lys[lys.tech == "BEV"][["line_id", "scenario", "year"]]
    E = D[["duty_id", "line_id"]].merge(bev, on="line_id")
    return E[E.year.isin(YEARS if years is None else years)]


E = electric_duties(D, lys)
cnt = E.groupby(["scenario", "year"]).duty_id.size().unstack("scenario").rename(columns={0: "S0 duties", 1: "S1 duties"})
cnt["S0 lines"] = E[E.scenario == 0].groupby("year").line_id.nunique()
cnt["S1 lines"] = E[E.scenario == 1].groupby("year").line_id.nunique()
print("electric duties and lines by year (total duties", len(D), ", lines", D.line_id.nunique(), ")")
print(cnt.fillna(0).astype(int).to_string())
''')

md(r"""
### 2.4 Charging through the night
`charge_depot` takes the buses of one depot (return time, grid energy needed) and returns the depot load per 15-minute step in
both modes, plus the energy each bus misses under managed charging.
""")

code(r'''
def step_labels(dt=None):
    """The clock time at which each step of the load curve starts, for steps of dt seconds."""
    dt = DT if dt is None else dt
    return [f"{((T0 + k * dt) // 3600) % 24:02d}:{((T0 + k * dt) % 3600) // 60:02d}" for k in range((GRID_END - T0) // dt)]


def charge_depot(arrive, need_grid, leave=None, dt=None):
    """arrive: return time (s); need_grid: grid kWh. Only buses back before the window ends. Returns kW per step (unmanaged, managed), unmet kWh.
    leave (optional, sensitivity only): next-day pull-out time (s, same day clock); managed charging must then finish by
    min(window end, pull-out). Without it every bus may charge until the window ends (main case).
    dt (optional, sensitivity only): the step in seconds; the main case uses DT."""
    dt = DT if dt is None else dt
    nstep, nwin = (GRID_END - T0) // dt, (TEND - T0) // dt
    edges = T0 + dt * np.arange(nstep + 1)
    arrive = np.asarray(arrive, float)
    need = np.asarray(need_grid, float).copy()
    nb = len(need)
    un = np.zeros(nstep)
    man = np.zeros(nstep)
    if nb == 0:
        return un, man, need
    # unmanaged: full charger power from max(window start, arrival) until full
    s = np.maximum(arrive, T0)
    e = s + need / CHARGER_KW * 3600
    ov = np.clip(np.minimum(e[:, None], edges[None, 1:]) - np.maximum(s[:, None], edges[None, :-1]), 0, None)
    un = CHARGER_KW * ov.sum(axis=0) / dt
    # managed: flattest depot load that still delivers everything by the window end, per-bus cap = charger power
    avail = np.ceil((np.maximum(arrive, T0) - T0) / dt).astype(int)
    if leave is None:
        dl = np.full(nb, nwin)
    else:
        dl = np.clip(np.floor((np.asarray(leave, float) + 86400 - T0) / dt).astype(int), 0, nwin)
    h = dt / 3600
    # The smallest flat rate is the largest of one ratio per later step j. The energy in that ratio only changes at a step
    # where a bus returns (or, in the sensitivity, leaves), and between two such steps the ratio is largest at one end.
    # So only those steps are tried: the same ratios as trying every step, and the same largest one.
    return_steps = np.unique(np.append(avail[avail < nwin], nwin - 1))
    leave_steps = np.unique(dl[dl < nwin])
    for k in range(nwin):
        present = (avail <= k) & (dl > k) & (need > 1e-9)
        if not present.any():
            continue
        live = (dl > k) & (need > 1e-9)
        # j = k: everything still to deliver by the window end; j > k: the buses that return at step j or later
        rate = need[live].sum() / ((nwin - k) * h)
        for j in return_steps[return_steps > k]:
            rate = max(rate, need[live & (avail >= j)].sum() / ((nwin - j) * h))
        if leave is not None:   # sensitivity: energy that must be in before an earlier pull-out
            for j in leave_steps[leave_steps > k]:
                rate = max(rate, need[live & (dl <= j)].sum() / ((j - k) * h))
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
            w = np.where(act, need / np.maximum(dl - k, 1), 0.0)   # urgency; equals need x const when all leave at the window end
            add = np.minimum(room, R * w / w.sum())
            x += add
            R -= add.sum()
        man[k] = x.sum()
        need = need - x * h
    return un, man, np.clip(need, 0, None)


# quick test: 2 buses back before the window starts needing 350 kWh each, 1 back three hours into it needing 200 kWh
u, m, left = charge_depot([T0 - 2800, T0 - 1800, T0 + 3 * 3600], [350, 350, 200])
print("test unmanaged peak kW", u.max(), "| managed peak kW", round(m.max(), 1), "| flat ideal", round(900 / CHARGE_HOURS, 1),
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
SUMMARY_COLUMNS = ["scenario", "year", "depot_name", "electric_duties", "duties_short", "peak_mw_unmanaged_sim", "peak_mw_managed_sim",
                   "connection_mw_estimate", "over_connection_unmanaged", "over_connection_managed",
                   "battery_mwh_service", "battery_mwh_window", "grid_mwh_unmanaged", "grid_mwh_managed", "shortfall_mwh",
                   "outside_window_mwh", "unmet_managed_mwh", "unmanaged_after_0600_mwh", "connection_mw_committed", "over_committed_managed"]
BATTERY_COLUMNS = ["scenario", "year", "duty_id", "line_id", "depot_name", "bus_type", "km", "energy_kwh", "min_soc_kwh", "shortfall_kwh", "flag",
                   "depot_run_km", "energy_total_kwh", "usable_kwh", "arrive_depot", "in_window", "unmet_managed_kwh"]
LOAD_COLUMNS = ["scenario", "year", "depot_name", "mode", "time_step", "mw", "connection_mw_estimate"]


def conn_committed(d, y):
    if d == "La Elipa":
        return LA_ELIPA_NOW_MW if y < LA_ELIPA_OPEN else conn[d]
    if d == "Sanchinarro" and y >= SANCH_YEAR:
        return max(conn[d], SANCH_MW)
    return conn[d]


def run_case(Dsel, own_pullout=False, dt=None):
    """Dsel: the electric duties of one case. Returns (summary rows, load curve table, per-duty unmet).
    own_pullout and dt are the two sensitivities of charge_depot; the main case uses neither.
    Each column is read once as an array and each depot is a selection of those arrays: no table is filtered per depot."""
    dt = DT if dt is None else dt
    nwin, labels = (TEND - T0) // dt, step_labels(dt)
    depot, in_window, short = Dsel.depot_name.to_numpy(), Dsel.in_window.to_numpy(), Dsel.flag.to_numpy() == "short"
    arrive, leave, charge = Dsel.arrive_sec.to_numpy(), Dsel.leave_sec.to_numpy(), Dsel.charge_batt_kwh.to_numpy()
    energy, shortfall = Dsel.energy_kwh.to_numpy(), Dsel.shortfall_kwh.to_numpy()
    srows, lparts, unmet = [], [], np.zeros(len(Dsel))
    for dep in F3.depot_name:
        x = depot == dep
        w = x & in_window
        un, man, left = charge_depot(arrive[w], charge[w] / EFF, leave=leave[w] if own_pullout else None, dt=dt)
        unmet[w] = left
        srows.append(dict(depot_name=dep, electric_duties=int(x.sum()), duties_short=int(short[x].sum()),
                          peak_mw_unmanaged_sim=round(un.max() / 1000, 3), peak_mw_managed_sim=round(man.max() / 1000, 3),
                          connection_mw_estimate=conn[dep],
                          battery_mwh_service=round(energy[x].sum() / 1000, 3),
                          battery_mwh_window=round(charge[w].sum() / 1000, 3),
                          grid_mwh_unmanaged=round(un.sum() * dt / 3.6e6, 3), grid_mwh_managed=round(man.sum() * dt / 3.6e6, 3),
                          shortfall_mwh=round(shortfall[x].sum() / 1000, 3),
                          outside_window_mwh=round(charge[x & ~in_window].sum() / 1000, 3),
                          unmet_managed_mwh=round(left.sum() / 1000, 3),
                          unmanaged_after_0600_mwh=round(un[nwin:].sum() * dt / 3.6e6, 3)))
        lparts.append(pd.DataFrame({"depot_name": dep, "time_step": labels, "mw_unmanaged": un / 1000, "mw_managed": man / 1000}))
    return srows, pd.concat(lparts, ignore_index=True), pd.Series(unmet, index=Dsel.index)


def replay(D, lys, scenarios=None, years=None, own_pullout=False, dt=None, summary_only=False):
    """The day replay of one duty table: every scenario and year, every depot.

    D: one row per duty, from duty_rows(). lys: line_year_state.csv (which lines are electric in which scenario and year).
    Returns the three replay tables exactly as they are saved: (sim_summary, depot_hourly_load, duty_battery),
    or only the first one with summary_only=True.
    To replay another duty table (a duty re-cut, a depot under works): build D with duty_rows() and call replay(D, lys)."""
    scenarios = SCEN if scenarios is None else scenarios
    years = YEARS if years is None else years
    E = electric_duties(D, lys, years)
    row_of = pd.Index(D.duty_id).get_indexer(E.duty_id)             # the row of D of every electric (duty, scenario, year)
    rows_of = {key: row_of[idx] for key, idx in E.groupby(["scenario", "year"]).indices.items()}
    labels = step_labels(dt)
    summ, loads, batt = [], [], []
    for sc in scenarios:
        for y in years:
            electric = np.zeros(len(D), dtype=bool)
            electric[rows_of.get((sc, y), np.array([], dtype=int))] = True
            Dsel = D[electric]
            s_rows, l_tab, unmet = run_case(Dsel, own_pullout, dt)
            for r in s_rows:
                r.update(scenario=sc, year=y, connection_mw_committed=conn_committed(r["depot_name"], y))
            summ += s_rows
            if not summary_only:
                loads.append(l_tab.assign(scenario=sc, year=y))
                batt.append(Dsel.assign(scenario=sc, year=y, unmet_managed_kwh=unmet.round(3)))

    S = pd.DataFrame(summ)
    S["over_connection_unmanaged"] = S.peak_mw_unmanaged_sim > S.connection_mw_estimate
    S["over_connection_managed"] = S.peak_mw_managed_sim > S.connection_mw_estimate
    S["over_committed_managed"] = S.peak_mw_managed_sim > S.connection_mw_committed
    S = S[SUMMARY_COLUMNS]
    if summary_only:
        return S

    L = pd.concat(loads, ignore_index=True).melt(id_vars=["scenario", "year", "depot_name", "time_step"],
                                                 value_vars=["mw_unmanaged", "mw_managed"], var_name="mode", value_name="mw")
    L["mode"] = L["mode"].str.replace("mw_", "", regex=False)
    L["mw"] = L.mw.round(4)
    L["connection_mw_estimate"] = L.depot_name.map(conn)
    order = {lab: i for i, lab in enumerate(labels)}
    L = L.sort_values(["scenario", "year", "depot_name", "mode", "time_step"], key=lambda c: c.map(order) if c.name == "time_step" else c)
    L = L[LOAD_COLUMNS].reset_index(drop=True)

    DB = pd.concat(batt, ignore_index=True)
    hh = (DB.arrive_sec // 3600).astype(int) % 24
    mm = (DB.arrive_sec % 3600 // 60).astype(int)
    DB["arrive_depot"] = hh.astype(str).str.zfill(2) + ":" + mm.astype(str).str.zfill(2)
    DB = DB[BATTERY_COLUMNS]
    for c in ["km", "energy_kwh", "min_soc_kwh", "shortfall_kwh", "depot_run_km", "energy_total_kwh"]:
        DB[c] = DB[c].round(3)
    return S, L, DB


started = time.perf_counter()
S, L, DB = replay(D, lys)
print(f"day replay: {len(SCEN)} scenarios x {len(YEARS)} years x {len(F3)} depots = {len(S)} cases, {len(DB)} duty rows, "
      f"in {time.perf_counter() - started:.1f} s")
print(S.shape)
print(S[S.year.isin([2026, 2028, 2030, 2035])].to_string(index=False))
''')

code(r"""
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

code(r'''
def timeline_records(D, trips, sidx, dep_list):
    """One record per duty for the map. D: duty_rows(); trips: duty_trips.csv; sidx: shape_id -> index; dep_list: depot names.
    Every column is read once for all duties: no table is searched once per duty."""
    T = trips.sort_values(["duty_id", "dep_sec"]).copy()
    T = T.merge(D[["duty_id", "kwh_km", "usable_kwh", "pullout_km"]], on="duty_id")
    T["used"] = (T.groupby("duty_id").km.cumsum() + T.pullout_km) * T.kwh_km
    T["soc_end"] = (T.usable_kwh - T.used).round(1)
    assert T.duty_id.is_monotonic_increasing, "the trips are not grouped by duty"
    # the trips of a duty are one run of rows: first[i] to last[i]
    first = np.flatnonzero(~T.duty_id.duplicated().to_numpy())
    last = np.append(first[1:], len(T))
    ids = T.duty_id.iloc[first].tolist()
    tr = [list(row) for row in zip(T.shape_id.map(sidx).fillna(-1).astype(int).tolist(), T.dep_sec.astype(int).tolist(),
                                   T.arr_sec.astype(int).tolist(), T.soc_end.astype(float).tolist())]
    Dd = D.set_index("duty_id").loc[ids]
    dep_index = {name: i for i, name in enumerate(dep_list)}
    cols = [Dd[c].tolist() for c in ["line_id", "depot_name", "bus_type", "leave_sec", "start_sec", "end_sec", "arrive_sec", "min_soc_kwh"]]
    return [{"id": did, "l": line, "d": dep_index[depot], "b": "A" if bus == "Articulated" else "S",
             "po": [int(leave), int(start)], "pi": [int(end), int(arrive)], "soc_end": round(float(soc), 1), "tr": tr[a:b]}
            for did, line, depot, bus, leave, start, end, arrive, soc, a, b in zip(ids, *cols, first.tolist(), last.tolist())]


shape_ids = [f["properties"]["shape_id"] for f in shapes["features"]]
sidx = {s: i for i, s in enumerate(shape_ids)}
cov = trips.shape_id.isin(sidx).mean()
check("every duty trip has its shape in route_shapes.geojson", cov == 1, f"{cov:.2%}", "100.00%", "share of trips")
dep_list = list(F3.depot_name)
started = time.perf_counter()
recs = timeline_records(D, trips, sidx, dep_list)
print(f"duty timeline: {len(recs)} duty records built in {time.perf_counter() - started:.1f} s")
TL = {"meta": {"label": "MODELLED (supplementary): M20 day simulation, NB4. Not a mandatory output.",
               "time_unit": "seconds after 00:00 of the service day (values above 86400 run past midnight)",
               "battery": f"kWh remaining; usable = fixed range x fixed kWh/km ({USABLE['Standard']:.0f} Standard, {USABLE['Articulated']:.0f} Articulated); negative = shortfall",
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
''')

# =====================================================================================
md(r"""
## 3. Validation against File 3
**Energy.** File 3 is the full-electric screening case: every assigned line, battery energy before losses. To compare like with
like we run the simulation once with **every line electric** (including line 145, which is hydrogen in File 4). The service
battery energy of the duties should then equal File 3 `night_energy_mwh` to rounding, because duty km add up to File 2
`daily_km` line by line. The energy charged in the window differs, and we break the gap down.

**Power.** The simulated managed peak is compared with File 3 `peak_mw_managed` (= night energy / (window hours x charging efficiency)). The simulated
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
**Sensitivity (supplementary): buses that leave before the window ends.** In the main case every bus may charge until the end
of the window, as the brief's window says. But many duties pull out earlier the next morning. Here managed charging must finish
by each bus's own pull-out (the same duty the next day), still capped at the charger power. S1 2030, every line electric except
the hydrogen line. Section 3.1 repeats this test for every scenario and year.
""")

code(r"""
rows = []
b = D[D.duty_id.isin(E.loc[(E.scenario == 1) & (E.year == 2030), "duty_id"])]
for dep in F3.depot_name:
    W = b[(b.depot_name == dep) & b.in_window]
    _, m0, left0 = charge_depot(W.arrive_sec.values, W.charge_batt_kwh.values / EFF)
    _, m1, left1 = charge_depot(W.arrive_sec.values, W.charge_batt_kwh.values / EFF, leave=W.leave_sec.values)
    rows.append(dict(depot_name=dep, buses_in_window=len(W), buses_leaving_before_0600=int((W.leave_sec < WINDOW_END_SEC).sum()),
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

md(r"""
### 3.1 Tests of the simulation's assumptions
Six assumptions of the day replay were still open in the assumptions register (`register/assumptions/nb4-simulation.csv`).
Each one is tested here by running the whole replay again (2 scenarios x 10 years x 5 depots = 100 cases) with the assumed value
changed, and comparing with the main case of section 2.5. The main case and its saved tables are not changed by these tests.

**What decides the result.** The replay is used for one conclusion at depot level (H2): which depots exceed their File 3
connection under managed charging, and from which year. So an assumption **holds** when, over the whole tested range, none of the
100 cases changes side of its connection under managed charging. If any case changes side, the assumption **does not hold**, and
the cases that change are printed. The change of the managed peak, the change of the unmanaged peak, the unmanaged cases that
change side and the change of the energy that managed charging cannot deliver are printed beside it for information.
The tested ranges are assumptions too (A); each is stated where it is used.

`one_bus_per_duty` does not change a number of the replay, so it is tested on its own facts (section 3.1.6).
All results are saved in `analysis/handoff/sim/assumption_tests.csv`.
""")

code(r'''
CASE = ["scenario", "year", "depot_name"]
MAIN = S.set_index(CASE)
TESTS = []


def compare(assumption, tested_value, S_variant):
    """Compare the summary of one variant of the replay with the main case, record one row and return the cases that change side."""
    Vt = S_variant.set_index(CASE).loc[MAIN.index]
    charged = MAIN.peak_mw_managed_sim > 0
    d_man = Vt.peak_mw_managed_sim - MAIN.peak_mw_managed_sim
    d_un = Vt.peak_mw_unmanaged_sim - MAIN.peak_mw_unmanaged_sim
    pct_man = d_man[charged] / MAIN.peak_mw_managed_sim[charged] * 100
    pct_un = d_un[charged] / MAIN.peak_mw_unmanaged_sim[charged] * 100
    side_man = Vt.over_connection_managed != MAIN.over_connection_managed
    side_un = Vt.over_connection_unmanaged != MAIN.over_connection_unmanaged
    TESTS.append(dict(assumption=assumption, tested_value=tested_value, cases_compared=len(Vt),
                      managed_cases_changing_side=int(side_man.sum()), unmanaged_cases_changing_side=int(side_un.sum()),
                      managed_peak_change_min_pct=round(float(pct_man.min()), 2), managed_peak_change_max_pct=round(float(pct_man.max()), 2),
                      managed_peak_change_max_mw=round(float(d_man.abs().max()), 3),
                      unmanaged_peak_change_min_pct=round(float(pct_un.min()), 2), unmanaged_peak_change_max_pct=round(float(pct_un.max()), 2),
                      unmet_managed_mwh_change=round(float(Vt.unmet_managed_mwh.sum() - MAIN.unmet_managed_mwh.sum()), 3)))
    changed = pd.DataFrame({"managed_mw_main": MAIN.peak_mw_managed_sim, "managed_mw_variant": Vt.peak_mw_managed_sim,
                            "unmanaged_mw_main": MAIN.peak_mw_unmanaged_sim, "unmanaged_mw_variant": Vt.peak_mw_unmanaged_sim,
                            "connection_mw": MAIN.connection_mw_estimate, "managed_changes_side": side_man,
                            "unmanaged_changes_side": side_un})
    return changed[side_man | side_un].reset_index()


def verdict(assumption):
    """Print the rows of one assumption and its result: it holds when no case changes side under managed charging."""
    rows = pd.DataFrame([t for t in TESTS if t["assumption"] == assumption])
    holds = bool((rows.managed_cases_changing_side == 0).all())
    for t in TESTS:
        if t["assumption"] == assumption:
            t["result"] = "tested-holds" if holds else "tested-fails"
    print(rows.drop(columns=["assumption"]).to_string(index=False))
    print(f"RESULT {assumption}: {'HOLDS' if holds else 'DOES NOT HOLD'} "
          f"({int(rows.managed_cases_changing_side.sum())} managed cases change side over {len(rows)} tested values, "
          f"{int(rows.cases_compared.iloc[0])} cases each)")
    return holds


print(f"main case: {len(MAIN)} cases, {int(MAIN.over_connection_managed.sum())} over their connection with managed charging, "
      f"{int(MAIN.over_connection_unmanaged.sum())} with unmanaged charging")
''')

code(r"""
# 3.1.1 depot_run_speed_kmh (A): empty runs to and from the depot at DEADHEAD_KMH. It times the return, so the start of charging.
# Evidence for the range: the timetable gives the speed in service (D, duty_trips.csv). No source gives the speed of EMT's empty
# runs, so the tested range is an assumption (A): from below the speed in service to twice the assumed value.
service_kmh = trips.km.sum() / ((trips.arr_sec - trips.dep_sec).sum() / 3600)
SPEEDS_KMH = [10, 15, 25, 30, 40]
print(f"speed in service from the timetable (D): {service_kmh:.1f} km/h over {len(trips)} trips | assumed empty-run speed (A): "
      f"{DEADHEAD_KMH:.0f} km/h | mean depot run {D.pullin_km.mean():.1f} km, longest {D.pullin_km.max():.1f} km")
started = time.perf_counter()
for v in SPEEDS_KMH:
    Dv = duty_rows(duties, dead, deadhead_kmh=v)
    changed = compare("depot_run_speed_kmh", f"{v} km/h (main case {DEADHEAD_KMH:.0f} km/h)", replay(Dv, lys, summary_only=True))
    print(f"{v} km/h: {int(Dv.in_window.sum())} duties are back before the window ends (main case {int(D.in_window.sum())})")
    if len(changed):
        print(changed.to_string(index=False))
print(f"{len(SPEEDS_KMH)} replays in {time.perf_counter() - started:.1f} s")
HOLDS = {"depot_run_speed_kmh": verdict("depot_run_speed_kmh")}
""")

code(r"""
# 3.1.2 time_step_minutes (A): the load curve and the managed rule use 15-minute steps.
# Tested range (A): 5, 10 and 30 minutes, each of which divides the charging window exactly.
STEPS_S = [300, 600, 1800]
assert all((TEND - T0) % s == 0 for s in STEPS_S), "a tested step does not divide the charging window"
started = time.perf_counter()
for s in STEPS_S:
    changed = compare("time_step_minutes", f"{s // 60} min (main case {DT // 60} min)", replay(D, lys, dt=s, summary_only=True))
    if len(changed):
        print(changed.to_string(index=False))
print(f"{len(STEPS_S)} replays in {time.perf_counter() - started:.1f} s")
HOLDS["time_step_minutes"] = verdict("time_step_minutes")
""")

code(r"""
# 3.1.3 charge_cap_usable_battery (A): a bus recharges at night what it used, at most its usable battery. The energy a short duty
# lacks (the shortfall) is not charged at the depot at night: a terminal charger or a second bus has to supply it.
# Tested against the other way to supply it: a second bus that is also charged at the same depot at night, so the depot delivers
# all the energy the duty used. This is the upper end of the depot night load.
short = D.flag == "short"
print(f"duties short: {int(short.sum())} of {len(D)} | their shortfall: {D.shortfall_kwh.sum() / 1000:.2f} MWh a day, "
      f"{D.shortfall_kwh.sum() / D.energy_total_kwh.sum():.2%} of the energy all duties use")
print("shortfall by depot, MWh a day (every line electric):", (D.groupby("depot_name").shortfall_kwh.sum() / 1000).round(2).to_dict())
Dv = D.assign(charge_batt_kwh=D.energy_total_kwh)
S_nocap = replay(Dv, lys, summary_only=True)
changed = compare("charge_cap_usable_battery", "shortfall also charged at the depot at night (main case: not charged at night)", S_nocap)
if len(changed):
    print("cases that change side of their connection:")
    print(changed.to_string(index=False))
rise = (S_nocap.set_index(CASE).peak_mw_managed_sim - MAIN.peak_mw_managed_sim).groupby("depot_name").max()
print("largest rise of the managed peak by depot, MW:", rise.round(3).to_dict())
HOLDS["charge_cap_usable_battery"] = verdict("charge_cap_usable_battery")
print("The rule only acts on duties that run short. When no duty runs short (the aim of the duty re-cut), the shortfall is zero, "
      "the variant and the main case are the same replay, and this test prints HOLDS.")
if not HOLDS["charge_cap_usable_battery"]:
    print("STATUS: this assumption stays 'tested-fails'. The replay, the rule and the pass rule of this test are not changed here. "
          "The same test is run again, unchanged, when the day replay runs on the re-cut duties (task T-027, after the duty re-cut "
          "of task T-015). If it still does not hold there, it goes back to this topic as a new question.")
""")

code(r"""
# 3.1.4 night_buses_outside_window (A): a bus that returns after the window ends cannot use the window; its energy is reported
# as charged outside the window. First the fact behind the rule: where these buses are during the window.
late = ~D.in_window
on_road = late & (D.leave_sec < TEND) & (D.arrive_sec >= TEND)
print(f"duties back after {WINDOW_END}: {int(late.sum())} on {D.loc[late, 'line_id'].nunique()} lines | of these, out of the depot when the window "
      f"ends: {int(on_road.sum())} | their first departure: {D.loc[late, 'start_sec'].min() / 3600:.2f} h to {D.loc[late, 'start_sec'].max() / 3600:.2f} h, "
      f"their return: {D.loc[late, 'arrive_sec'].min() / 3600:.2f} h to {D.loc[late, 'arrive_sec'].max() / 3600:.2f} h (hours of the service day)")
print(f"their energy: {D.loc[late, 'charge_batt_kwh'].sum() / 1000:.2f} MWh a day, {D.loc[late, 'charge_batt_kwh'].sum() / D.charge_batt_kwh.sum():.2%} of the energy charged")
# Tested against the upper end of the window load: the same energy is charged inside the window from its start, as if a spare
# bus with the same need stood at the depot all night.
Dv = D.copy()
Dv.loc[late, "arrive_sec"] = T0
Dv["in_window"] = True
changed = compare("night_buses_outside_window", "their energy charged inside the window from its start (main case: outside the window)", replay(Dv, lys, summary_only=True))
if len(changed):
    print(changed.to_string(index=False))
HOLDS["night_buses_outside_window"] = verdict("night_buses_outside_window")

# 3.1.5 window_end_0600_for_all (A): managed charging may run until the window ends for every bus, even if its next duty leaves
# earlier. Tested against each bus finishing by its own next pull-out (the same duty the next day), in all 100 cases.
print()
print(f"duties whose next pull-out is before {WINDOW_END}: {int((D.leave_sec < WINDOW_END_SEC).sum())} of {len(D)}")
changed = compare("window_end_0600_for_all", "each bus must finish by its own next pull-out (main case: by the end of the window)", replay(D, lys, own_pullout=True, summary_only=True))
if len(changed):
    print(changed.to_string(index=False))
HOLDS["window_end_0600_for_all"] = verdict("window_end_0600_for_all")
""")

code(r"""
# 3.1.6 one_bus_per_duty (D): each timetable block (duty) is one bus. It changes no number of the replay's energy; it sets how
# many buses charge at once in the unmanaged curve. It holds when all four facts below are true.
Tt = trips.sort_values(["duty_id", "dep_sec"])
overlaps = int((Tt.dep_sec < Tt.groupby("duty_id").arr_sec.shift()).sum())
moves = pd.concat([pd.DataFrame({"t": D.leave_sec, "step": 1}), pd.DataFrame({"t": D.arrive_sec, "step": -1})]).sort_values(["t", "step"])
out_at_once = int(moves.step.cumsum().max())
gap_mwh = float((V.sim_service_mwh - V.file3_night_mwh).abs().max())
facts = [
    ("trips that overlap inside one duty (one bus can drive every duty)", overlaps, 0, overlaps == 0),
    ("duties against the fleet on the baseline date (one bus for every duty)", len(D), BASE_FLEET, len(D) <= BASE_FLEET),
    ("most duties out of the depot at the same moment against the File 2 peak buses", out_at_once, int(F2.peak_buses.sum()), out_at_once <= int(F2.peak_buses.sum())),
    ("largest gap between the duties' service energy and File 3 night energy at a depot, MWh (tolerance 0.01)", round(gap_mwh, 4), 0.01, gap_mwh <= 0.01),
]
for name, measured, limit, ok in facts:
    print(f"{'TRUE ' if ok else 'FALSE'} {name}: {measured} against {limit}")
HOLDS["one_bus_per_duty"] = all(ok for *_, ok in facts)
for name, measured, limit, ok in facts:
    TESTS.append(dict(assumption="one_bus_per_duty", tested_value=name, measured=measured, limit=limit,
                      result="tested-holds" if HOLDS["one_bus_per_duty"] else "tested-fails"))
print(f"RESULT one_bus_per_duty: {'HOLDS' if HOLDS['one_bus_per_duty'] else 'DOES NOT HOLD'}")
# For information: where the count of duties differs from File 2, and what it does to the unmanaged peak.
per_line = pd.DataFrame({"duties": D.groupby("line_id").size(), "peak_buses": F2.set_index("line_id").peak_buses})
more = per_line[per_line.duties > per_line.peak_buses]
print(f"for information: {len(D)} duties against {int(F2.peak_buses.sum())} File 2 peak buses; {len(more)} lines have more duties than peak buses "
      f"(at most {int((more.duties - more.peak_buses).max())} more on a line)")
print("for information: simulated unmanaged peak against File 3 (%), every line electric:",
      ((V.sim_unmanaged_mw / V.file3_unmanaged_mw - 1) * 100).round(1).to_dict())
""")

code(r"""
TEST_COLUMNS = ["assumption", "tested_value", "result", "cases_compared", "managed_cases_changing_side", "unmanaged_cases_changing_side",
                "managed_peak_change_min_pct", "managed_peak_change_max_pct", "managed_peak_change_max_mw",
                "unmanaged_peak_change_min_pct", "unmanaged_peak_change_max_pct", "unmet_managed_mwh_change", "measured", "limit"]
AT = pd.DataFrame(TESTS)[TEST_COLUMNS]
AT.to_csv(SIM / "assumption_tests.csv", index=False, encoding="utf-8")
print("saved", (SIM / "assumption_tests.csv").relative_to(BASE), AT.shape)
show("analysis/handoff/sim/assumption_tests.csv (read back)", pd.read_csv(SIM / "assumption_tests.csv"))
print("result by assumption:")
for name, ok in HOLDS.items():
    print(f"  {'HOLDS        ' if ok else 'DOES NOT HOLD'} {name}")
print(f"{sum(HOLDS.values())} of {len(HOLDS)} tested assumptions hold; {len(HOLDS) - sum(HOLDS.values())} do not.")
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
for mode, col, lab in [("unmanaged", "#c0392b", f"Unmanaged: every bus at {CHARGER_KW} kW from {WINDOW_START} or arrival"),
                       ("managed", "#1f77b4", f"Managed: energy spread over {WINDOW}, max {CHARGER_KW} kW a bus")]:
    y = Lw[Lw["mode"] == mode].set_index("time_step").reindex(STEP_LABEL).mw.values
    ax.step(x, y, where="post", color=col, lw=2, label=lab)
ax.axhline(worst.connection_mw_estimate, color="black", ls="--", lw=1.5, label=f"Connection estimate (File 3): {worst.connection_mw_estimate} MW")
ax.axvspan(0, NWIN, color="#f1c40f", alpha=0.12, label=f"Charging window {WINDOW}")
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
