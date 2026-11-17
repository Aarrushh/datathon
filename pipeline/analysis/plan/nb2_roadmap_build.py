"""Build pipeline/analysis/notebooks/NB2b_roadmap.ipynb (roadmap: T8, M11-M15, Files 2-4).

The depots are their own notebook, NB2a_depots.ipynb, written by pipeline/analysis/depots/nb2_depots_build.py
(decision D-031). NB2b runs on its own after NB2a: its set-up cell loads what the roadmap cells need from
the handoff tables NB2a saves, and re-creates by code copied from NB2a what is in no saved table.
The two notebooks never import from each other.
Run:  pipeline/.venv/Scripts/python.exe -I pipeline/analysis/plan/nb2_roadmap_build.py
Then from pipeline/analysis/notebooks, after NB2a_depots.ipynb has been executed:
  ../../.venv/Scripts/python.exe -m nbconvert --to notebook --execute --inplace NB2b_roadmap.ipynb --ExecutePreprocessor.timeout=3600
"""

from pathlib import Path
import nbformat

ROOT = Path(__file__).resolve().parents[3]
DST = ROOT / "pipeline" / "analysis" / "notebooks" / "NB2b_roadmap.ipynb"
TEXT = (
    ROOT / "pipeline" / "analysis" / "plan" / "nb2_roadmap_text.md"
)  # reading paragraphs written after a first run
OUTLINE = ROOT / "pipeline" / "analysis" / "plan" / "nb2_roadmap_owner_outline.md"
OUTLINE_MARK = "## OWNER TO-DO OUTLINE (remove before submission)"
ROADMAP_PART = "### Roadmap part"

nb = nbformat.v4.new_notebook()

texts = {}
if TEXT.exists():
    key = None
    for line in TEXT.read_text(encoding="utf-8").splitlines():
        if line.startswith("@@ "):
            key = line[3:].strip()
            texts[key] = []
        elif key:
            texts[key].append(line)
    texts = {k: "\n".join(v).strip("\n") for k, v in texts.items()}


def md(s):
    nb.cells.append(nbformat.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    nb.cells.append(nbformat.v4.new_code_cell(s.strip("\n")))


def md_text(key, fallback):
    md(texts.get(key, fallback))


# The owner's to-do outline (task T-033, decision D-029): the first cell. It holds the roadmap part; the
# depot part is the first cell of NB2a (decision D-031). It is removed before submission.
outline = OUTLINE.read_text(encoding="utf-8")
assert outline.startswith(OUTLINE_MARK), "the outline has lost its first line"
assert ROADMAP_PART in outline, "the roadmap part has lost its heading"
md(outline)

# The set-up cell (decisions D-031 and D-035): NB2b shares no memory with NB2a. Every block in it that is
# marked "copied from NB2a" is copied from pipeline/analysis/depots/nb2_depots_build.py without a change.
# The brief values and the detour factor come from load_settings. The cell finds the project folder itself,
# on a computer and on Google Colab, and imports only the settings (decision D-036).
code(r'''
# ======================================================================================================
# NB2b SET-UP CELL. Run NB2a_depots.ipynb first.
# NB2b shares no memory with NB2a. This cell loads what the roadmap cells below need from the handoff
# tables NB2a saves (analysis/handoff/depot_alloc.csv and depots_model.csv) and from the tables NB1 saves.
# A value that is in no saved table is re-created here by code copied from NB2a, without a change; each
# block names the NB2a section it is copied from. Change such a value in NB2a and here together.
# The brief values and the detour factor are read from the settings, not typed (decision D-035).
# ======================================================================================================
import os, sys, json, math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds

# ---- the project folder and the settings (decisions D-035 and D-036: no typed path to one person's ----
# ---- computer or Drive, and no typed brief value) ----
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
RAW, RESEARCH, HANDOFF = BASE / "evidence" / "data_raw", BASE / "evidence" / "tables", BASE / "analysis" / "handoff"
print("BASE found ->", BASE.name, "| settings loaded:", len(SETTINGS), "entries")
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


# ---- as NB2a section 0.1, with the brief values and the detour factor read from the settings ----
# P (analysis/handoff/params.json, written by NB1) is still loaded: it holds the resolved factors and totals.
P = json.loads((HANDOFF / "params.json").read_text(encoding="utf-8"))
print("loaded analysis/handoff/params.json  keys:", len(P))
BT = {v["bus_type"]: v for v in SETTINGS["BUS_TYPES"].values()}
KWH_PER_KM = {k: v["kwh_per_km"] for k, v in BT.items()}            # V brief
RANGE_KM   = {k: v["range_km"] for k, v in BT.items()}              # V brief
CHARGER_KW, CHARGE_HOURS, GRID_EFF = SETTINGS["CHARGER_KW"], SETTINGS["CHARGE_HOURS"], SETTINGS["GRID_EFF"]   # V brief
assert BT == {v["bus_type"]: v for v in P["BUS_TYPES"].values()}, "settings and params.json differ on the bus types"
assert (CHARGER_KW, CHARGE_HOURS, GRID_EFF) == (P["CHARGER_KW"], P["CHARGE_HOURS"], P["GRID_EFF"]), "settings and params.json differ"
DEPOT_ORDER  = ["Carabanchel", "Fuencarral", "La Elipa", "Entrevías", "Sanchinarro"]  # V brief: the five File 3 rows
DETOUR       = SETTINGS["DEPOT_RUN_DETOUR"]   # A: road km per straight-line km for depot runs (the value NB2a uses)
CAP_TOL      = 0.10   # A: a depot may take up to 10 % more than its 2021 share of line peak buses (tested 5 %, 20 %, no cap)
LA_ELIPA_BACK = 2029                                # D/A: works awarded 30 Sep 2026, 32 months -> about mid-2029

# ---- the tables NB1 and the depot research save (read as in NB2a section 0.2) ----
lines = load(HANDOFF / "lines_core.csv", dtype={"line_id": str, "route_id": str})
fleet_base = load(HANDOFF / "fleet_baseline.csv")
dep_raw = load(RESEARCH / "depots.csv")

# ---- the tables NB2a saves ----
depot_alloc = load(HANDOFF / "depot_alloc.csv", dtype={"line_id": str})
depots_model = load(HANDOFF / "depots_model.csv")
assert list(depot_alloc.line_id) == list(lines.line_id), "depot_alloc.csv and lines_core.csv do not hold the same lines in the same order"
assert list(depots_model.depot_name) == DEPOT_ORDER, "depots_model.csv does not hold the five File 3 depots in order"
lines["depot_name"] = depot_alloc.depot_name.values
lines["depot_alt_rule"] = depot_alloc.depot_alt_rule.values

# ---- copied from NB2a section 1: the depot register ----
reg = dep_raw[dep_raw.depot_name.isin(DEPOT_ORDER)].set_index("depot_name").loc[DEPOT_ORDER].reset_index()
reg = reg[["depot_name", "status", "latitude", "longitude", "buses_2021", "lines_2021"]].copy()
reg["buses_2021"] = reg.buses_2021.astype(int)
reg["lines_2021"] = reg.lines_2021.astype(int)
reg["share_2021"] = reg.buses_2021 / reg.buses_2021.sum()
reg["status"] = reg.status.str.slice(0, 70)


# ---- copied from NB2a section 2: the allocation model and the total of line peak buses ----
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

# ---- copied from NB2a section 4: the physical fleet ----
fleet_total = int(fleet_base.n_buses.sum())


# ---- copied from NB2a section 6: the readiness rule and the names of the connection hypotheses ----
def readiness(need, conn):
    if pd.isna(conn):
        return "not_assessed"
    if need <= conn:
        return "Ready"
    if need <= 1.5 * conn:
        return "Upgrade"
    return "Critical"


HYP = {"main (contract P6)": "connection_mw_estimate", "23-24 h period": "connection_mw_23h",
       "chargers x 0.58": "connection_mw_chargers", "contract + grid node": "connection_mw_gridnode",
       "low": "connection_mw_low", "high": "connection_mw_high", "announced 2030": "connection_mw_announced_2030"}

# ---- copied from NB2a section 7.1: the four-depot allocation (column depot_four_sites, in no saved table) ----
four = [d for d in DEPOT_ORDER if d != "La Elipa"]
reg4 = reg.set_index("depot_name").loc[four].reset_index()
sh4 = reg4.buses_2021.values.astype(float)
sh4[four.index("Fuencarral")] += reg.set_index("depot_name").loc["La Elipa", "buses_2021"]
sh4 = sh4 / sh4.sum()
KM4 = per_bus_empty_km(lines, reg4)
j4, r4 = assign(KM4 * PEAK[:, None], PEAK, sh4 * TOTAL_PEAK * (1 + CAP_TOL))
lines["depot_four_sites"] = np.array(four)[j4]

# ---- copied from NB2a section 9: the File 3 columns that NB2a fills ----
FILE3_COLS = ["depot_name", "latitude", "longitude", "n_lines_assigned", "buses_assigned", "night_energy_mwh",
              "peak_mw_unmanaged", "peak_mw_managed", "connection_mw_estimate", "connection_evidence", "readiness_status"]

print()
print("set-up check:")
for n in ["lines", "depots_model", "depot_alloc", "reg"]:
    print(f"  {n:18s} shape={globals()[n].shape}")
print("  DEPOT_ORDER =", DEPOT_ORDER)
print("  total peak buses:", int(TOTAL_PEAK), "| fleet total:", fleet_total, "| La Elipa back:", LA_ELIPA_BACK)
print("  four-depot allocation (peak buses):",
      lines.groupby("depot_four_sites").peak_buses.sum().reindex(four).astype(int).to_dict())
''')

# =====================================================================================
md(r"""
# Part 2. Roadmap: ranking, years, fleet, energy, CO2 and capex
This half tests the city step of our argument (**H3: 100 % zero-emission by 2030 is a question of cost and timing, not technology**).
It reuses the tables of part 1 in memory (`lines`, `depots_model`, `readiness()`, `DEPOT_ORDER`, `fleet_total`) and writes Files 2, 3 and 4.

| Step | Model | What it does here |
|---|---|---|
| 11 | T8 Unit costs | Charger, depot works and grid costs per unit, each with its source class |
| 12 | M11 Rank and years | Depot-led priority rank 1..N and S1 electrification year per line; conversion year per depot |
| 13 | M12 Fleet ledger | Year-end stock, purchases and retirements, S0 and S1, 2026-2035; line state per year |
| 14 | M13 Energy, fuel, CO2 | Service km by technology and size, grid MWh, CNG tonnes, CO2 and CO2 avoided |
| 15 | M14 Capex | Buses, chargers, depot works, grid; cost of acceleration; value of CNG buses retired early |
| 16 | M15 Stress tests | One-at-a-time sweeps, 1,000 random draws, depot-led against city-wide ranking (supplementary) |
| 17 | Files 2-4 | Written, read back from disk, cross-file checks |

**Mandatory outputs use only the brief's fixed parameters** (1.30 / 1.85 kWh/km, 300 / 240 km, 100 kW, 7 h, 90 %, 0.45 / 0.65 kg/km,
615,000 / 800,000 EUR, 365 days, REE 2025 electricity factor, MITECO CNG factor). Unit costs for chargers, works and grid are not fixed by
the brief; they are sourced (classes below). Everything in section 16 is **supplementary**.
""")

# ---------------- 11. Unit costs ----------------
md(r"""
## 11. Unit costs (T8)
All costs are in euros, treated as **constant 2025 euros, ex VAT, undiscounted**, as the brief asks for `capex_meur`.
Bus prices are the brief's fixed values. The other unit costs come from `evidence/tables/unit_costs.csv`, where every row carries its URL and quote.
Older figures (2021-2024) are used without escalation and some sources do not state VAT; both are flagged as assumptions.

* **Charger:** one 100 kW charging position per added electric bus (the brief's rule). Central cost = Carabanchel phase-3 equipment per position (D).
* **Depot works:** only at depots whose readiness is Upgrade or Critical, per position added there. Central = Carabanchel phase-3 civil works per position (D).
* **Grid reinforcement:** only at Upgrade or Critical depots, per MW of shortfall against the connection. No Spanish price per MW exists
  (above 250 kW the applicant pays the actual works, RD 1048/2013). Central = 150,000 EUR per MW (P, Fraunhofer ISI).
  A cross-check from EMT's own Sanchinarro and Carabanchel contracts gives about 128,000 EUR per MW (D).
""")

code(r"""
uc = load(RESEARCH / "unit_costs.csv")

def uc_row(prefix):
    r = uc[uc["item"].astype(str).str.startswith(prefix)]
    assert len(r) == 1, prefix
    return r.iloc[0]

PICK = [
    ("charger_per_position", "Charger and pantograph equipment per charging position", "central charger cost"),
    ("charger_low", "Depot charger, plug-in, installed (Entrevias", "charger sweep, low"),
    ("charger_high", "Pantograph installation booked in the 2025 accounts", "charger sweep, high"),
    ("works_per_position", "Depot civil works per charging position", "central works cost (Upgrade/Critical depots)"),
    ("allin_carabanchel", "Depot electrification, all-in, per charging position (Carabanchel", "cross-check"),
    ("allin_sanchinarro", "Depot electrification, all-in including grid connection", "cross-check; grid per MW"),
    ("tender_sanchinarro", "Depot electrification, tender estimate, per charging position (Sanchinarro", "works high = this - charger"),
    ("grid_per_mw", "Grid connection fee per MW", "central grid cost per MW (proxy)"),
    ("grid_feder_grant", "Grid connection reinforcement, EMT's own", "grid low = grant / 15 MW"),
    ("cng_bus", "New CNG bus, standard 12 m (EMT award 2021", "value of CNG buses retired early"),
    ("h2_bus", "New hydrogen fuel-cell bus, standard 12 m (EMT tender December 2022", "not used: no new hydrogen"),
]
rows = [{"name": n, "eur": float(uc_row(p)["value_eur"]), "class": uc_row(p)["class"],
         "unit": uc_row(p)["unit"], "year": str(uc_row(p)["year"]), "use": use} for n, p, use in PICK]
v = {r["name"]: r["eur"] for r in rows}
rows += [
    {"name": "works_high", "eur": v["tender_sanchinarro"] - v["charger_per_position"], "class": "D", "unit": "EUR per position",
     "year": "2026", "use": "works sweep, high"},
    {"name": "grid_low", "eur": v["grid_feder_grant"] / 15, "class": "P", "unit": "EUR per MW", "year": "not_shown",
     "use": "grid sweep, low (grant floor)"},
    {"name": "grid_check_emt", "eur": (v["allin_sanchinarro"] - v["allin_carabanchel"]) * 114 / 13, "class": "D", "unit": "EUR per MW",
     "year": "2026", "use": "cross-check: Sanchinarro minus Carabanchel all-in, x114 positions / 13 MW"},
    {"name": "grid_high", "eur": 2 * v["grid_per_mw"], "class": "A", "unit": "EUR per MW", "year": "-", "use": "grid sweep, high (2 x central)"},
]
T8 = pd.DataFrame(rows).set_index("name")
print(T8.to_string(float_format=lambda v: f"{v:,.0f}"))

PRICE = {k: v["price_eur"] for k, v in BT.items()}            # V brief: 615,000 / 800,000 EUR ex VAT
CNG_KG_KM = {k: v["cng_kg_per_km"] for k, v in BT.items()}     # V brief: 0.45 / 0.65 kg per km
CHARGER_EUR = T8.eur.charger_per_position                      # D
WORKS_EUR = T8.eur.works_per_position                          # D
GRID_EUR_MW = T8.eur.grid_per_mw                               # P
CNG_BUS_EUR = T8.eur.cng_bus                                   # D (2021 award, 2021 euros)
print(f"\nbus prices (brief): {PRICE} | CNG kg/km (brief): {CNG_KG_KM}")
print(f"central: charger {CHARGER_EUR:,.0f} EUR/position | works {WORKS_EUR:,.0f} EUR/position | grid {GRID_EUR_MW:,.0f} EUR/MW | CNG bus {CNG_BUS_EUR:,.0f} EUR")
""")

# ---------------- 12. M11 ----------------
md(r"""
## 12. Priority rank and electrification years (M11)
**Settings.** The fleet total stays at the 31 Dec 2025 level, 2,210 buses (D): EMT publishes no fleet-size plan for 2026-2035
(the 2,100 of a 2024 planning sheet is already exceeded; the mayor's "2,000 buses" counts buses in service, not the fleet).
Each line needs `peak_buses x 2,210 / 2,000 = 1.105` buses (D: the reserve ratio of the baseline fleet).

**When can a depot take electric buses?** Each depot has a connection timeline:

| Depot | Today | Committed works | Our reinforcement |
|---|---|---|---|
| Carabanchel | 17.3 MW (contract) | none needed | none (Ready) |
| Sanchinarro | 3.235 MW | 8 MW main connection in the works awarded Mar 2026, 12 months: from 2027 (V) | rest by `REINFORCE_YEAR` |
| Fuencarral | 7.75 MW | none | by `REINFORCE_YEAR` |
| Entrevías | 2.65 MW | none | by `REINFORCE_YEAR` |
| La Elipa | 0.04 MW, no buses | new depot with a 20 MW substation, from mid-2029 (D: award 30 Sep 2026 + 32 months) | none (Ready from 2029) |

`REINFORCE_YEAR = 2028` (A): two years from a 2026 decision, the same span as Sanchinarro (tender Jan 2026, 12 months of works).
Before its reinforcement a depot can electrify lines only up to the share of its full night energy that today's connection covers.

**Depot order (agreed rule: depot-led).** Ready first; among equals, lower enabling cost per bus. Readiness is read in the year the
depot can actually take the buses: Carabanchel is Ready now; the three Critical depots become ready when reinforced (2028);
La Elipa is Ready on its planned 20 MW but only from 2029, so it goes last. Enabling cost per bus = (grid shortfall MW x cost per MW
+ works per position x positions) / buses still to convert, for Upgrade/Critical depots; zero for Ready depots.

**Inside a depot** lines are ranked by CO2 avoided per euro of capex (the line's File 2 CO2 over its buses, chargers, works and share of grid cost),
then by range margin, then by daily passengers. Lines already fully zero-emission at the baseline (46, from `ze_at_baseline`, line-level evidence)
take ranks 1-46 and year 2025.
""")

code(r'''
YEARS = list(range(2026, 2036))       # File 4 years
S1_YEARS = list(range(2026, 2031))    # years a line may convert in S1
EF_ELEC = P["RESOLVED"]["ELEC_TCO2_PER_MWH"]          # V: REE 2025 annual, t CO2e per MWh (held constant)
EF_CNG = P["RESOLVED"]["CNG_KGCO2_PER_KG"] / 1000     # V: MITECO 2025, t CO2e per kg CNG (tank-to-wheel)
DAYS = P["SERVICE_DAYS_PER_YEAR"]                     # V brief: 365
FLEET_TOTAL = int(fleet_total)                        # D: 2,210 on 31 Dec 2025, held constant
R_BASE = FLEET_TOTAL / TOTAL_PEAK                     # D: 1.105 buses per peak bus
SERVICE_LIFE = 15                                     # A: years a bus stays in the fleet (EMT retired CNG at a median 14.9 years in 2026)
REINFORCE_YEAR = 2028                                 # A: Critical depots reinforced and usable from this year
SANCH_8MW, SANCH_8MW_YEAR = 8.0, 2027                 # V: 8 MW main connection in the Sanchinarro works (12 months, awarded Mar 2026)
LA_ELIPA_NOW_MW = 0.04                                # V: 'today 0.04 MW provisional' (depots_model connection_basis)
SITE_OPEN = {"La Elipa": LA_ELIPA_BACK}               # D: new La Elipa depot from 2029
H2_LINES = ["145"]                                    # V: line 145 runs the 10 hydrogen buses
DM = depots_model.set_index("depot_name")
print("EF electricity", round(EF_ELEC, 6), "t/MWh | EF CNG", EF_CNG * 1000, "kg CO2e per kg | days", DAYS)
print("fleet total", FLEET_TOTAL, "| buses per peak bus", round(R_BASE, 4), "| service life", SERVICE_LIFE,
      "| reinforcement year", REINFORCE_YEAR, "| La Elipa opens", LA_ELIPA_BACK)

CFG0 = dict(alloc="depot_name", hyp="connection_mw_estimate", R=R_BASE, size=None, kwh_mult=1.0,
            charger=CHARGER_EUR, works=WORKS_EUR, grid=GRID_EUR_MW, E=REINFORCE_YEAR, life=SERVICE_LIFE,
            ranking="depot", fleet=FLEET_TOTAL)


def hyp_series(col):
    """Today's connection MW per depot under one hypothesis (part 1, section 6). Missing values fall back to the main estimate."""
    return DM[col].astype(float).fillna(DM.connection_mw_estimate.astype(float))


def conn_path(d, h, y):
    """MW available at depot d by the end of year y, before our reinforcement (committed works included)."""
    if d == "La Elipa":
        return LA_ELIPA_NOW_MW if y < LA_ELIPA_BACK else h
    if d == "Sanchinarro" and y >= SANCH_8MW_YEAR:
        return max(h, SANCH_8MW)
    return h


def prepare_lines(cfg):
    """Line table with energy and CO2 recomputed from the bus type (identical to NB1 in the main case)."""
    X = lines[["line_id", "line_type", "daily_km", "peak_buses", "km_per_bus_day", "bus_type", "charging_strategy",
               "daily_passengers", "ze_at_baseline"]].copy()
    X["peak_buses"] = X.peak_buses.astype(int)
    X["depot"] = lines[cfg["alloc"]].values
    if cfg["size"] is not None:
        X["bus_type"] = cfg["size"](X)
    X["kwh_km"] = X.bus_type.map(KWH_PER_KM) * cfg["kwh_mult"]
    X["energy_kwh_bus_day"] = X.km_per_bus_day * X.kwh_km
    X["night_kwh"] = X.peak_buses * X.energy_kwh_bus_day
    X["co2_line"] = X.daily_km * DAYS * (X.bus_type.map(CNG_KG_KM) * EF_CNG - X.kwh_km / GRID_EFF * EF_ELEC / 1000)
    X["base_tech"] = np.where(X.line_id.isin(H2_LINES), "H2", np.where(X.ze_at_baseline.astype(bool), "BEV", "CNG"))
    X["is_base"] = X.base_tech != "CNG"
    X["margin_km"] = X.bus_type.map(RANGE_KM) - X.km_per_bus_day
    X["buses_need"] = X.peak_buses * cfg["R"]
    X["pax"] = X.daily_passengers.fillna(0)
    return X


def depot_frame(X, cfg, hyp):
    g = X.groupby("depot").agg(n_lines=("line_id", "size"), buses=("peak_buses", "sum"), night_kwh=("night_kwh", "sum"))
    g["base_ze_kwh"] = X[X.is_base].groupby("depot").night_kwh.sum().reindex(g.index).fillna(0)
    g["nonze_buses"] = X[~X.is_base].groupby("depot").peak_buses.sum().reindex(g.index).fillna(0)
    g["managed_full"] = g.night_kwh / 1000 / (CHARGE_HOURS * GRID_EFF)
    g["conn_now"] = [conn_path(d, hyp[d], 2026) for d in g.index]
    g["conn_2030"] = [conn_path(d, hyp[d], 2030) for d in g.index]
    g["label"] = [readiness(m, c) for m, c in zip(g.managed_full, g.conn_2030)]
    g["needs_works"] = g.label != "Ready"
    g["site_open"] = [SITE_OPEN.get(d, 2026) for d in g.index]
    g["ready_year"] = np.where(g.needs_works, np.maximum(cfg["E"], g.site_open), g.site_open)
    g["gap_mw"] = np.where(g.needs_works, (g.managed_full - g.conn_2030).clip(lower=0), 0.0)
    pos = g.nonze_buses * cfg["R"]
    g["enable_eur"] = g.gap_mw * cfg["grid"] + np.where(g.needs_works, pos * cfg["works"], 0.0)
    g["enable_eur_per_bus"] = (g.enable_eur / pos.where(pos > 0)).fillna(0.0)
    if cfg["ranking"] == "depot_static":      # File 3 label only, no timing (tested in section 16)
        order = g.assign(r=g.label.map({"Ready": 0, "Upgrade": 1, "Critical": 2})).sort_values(["r", "enable_eur_per_bus"]).index.tolist()
    else:
        order = g.sort_values(["ready_year", "enable_eur_per_bus"]).index.tolist()
    return g, order


def rank_lines(X, dep, order, cfg):
    X = X.copy()
    pos_cost = cfg["charger"] + np.where(X.depot.map(dep.needs_works).astype(bool), cfg["works"], 0.0)
    grid_share = X.night_kwh / X.depot.map(dep.night_kwh) * X.depot.map(dep.gap_mw) * cfg["grid"]
    X["line_capex_eur"] = X.buses_need * (X.bus_type.map(PRICE) + pos_cost) + grid_share
    X["co2_per_meur"] = X.co2_line / X.line_capex_eur * 1e6
    X["depot_pos"] = X.depot.map({d: i for i, d in enumerate(order)})
    if cfg["ranking"] in ("depot", "depot_static"):
        X = X.sort_values(["is_base", "depot_pos", "co2_per_meur", "margin_km", "pax"],
                          ascending=[False, True, False, False, False], kind="mergesort")
    else:   # city-wide: CO2 per euro over all lines, depots ignored
        X = X.sort_values(["is_base", "co2_per_meur", "margin_km", "pax"], ascending=[False, False, False, False], kind="mergesort")
    X["priority_rank"] = np.arange(1, len(X) + 1)
    return X


hyp0 = hyp_series(CFG0["hyp"])
X0 = prepare_lines(CFG0)
dif = (X0.co2_line - lines.co2_avoided_t_year).abs().max()
print(f"check: co2 per line recomputed vs NB1 co2_avoided_t_year, max difference {dif:.4f} t -> {'PASS' if dif < 0.01 else 'FAIL'}")
dep0, order0 = depot_frame(X0, CFG0, hyp0)
show = dep0[["n_lines", "buses", "nonze_buses", "managed_full", "conn_now", "conn_2030", "label", "site_open", "ready_year",
             "gap_mw", "enable_eur", "enable_eur_per_bus"]].loc[order0]
print("\ndepot order (depot-led):", " > ".join(order0))
print(show.to_string(float_format=lambda v: f"{v:,.2f}"))
''')

code(r"""
X0 = rank_lines(X0, dep0, order0, CFG0)
print("ranked lines:", len(X0), "| baseline zero-emission lines (ranks 1-%d):" % X0.is_base.sum(), int(X0.is_base.sum()),
      "| of which hydrogen:", list(X0.loc[X0.base_tech == "H2", "line_id"]))
print("\nfirst three ranks after the baseline in each depot:")
first = X0[~X0.is_base].groupby("depot", sort=False).head(3)
print(first[["priority_rank", "line_id", "depot", "bus_type", "peak_buses", "co2_line", "line_capex_eur", "co2_per_meur", "margin_km", "pax"]]
      .to_string(index=False, float_format=lambda v: f"{v:,.1f}"))
print("\nCO2 per M EUR of capex, by depot (t CO2 a year per M EUR):")
print(X0[~X0.is_base].groupby("depot").co2_per_meur.describe()[["count", "min", "50%", "max"]].loc[order0].round(1).to_string())
""")

md(r"""
**Years.** Ranks are fixed first; years then cut the ranked list into five consecutive blocks (2026, ..., 2030), so a better rank never
gets a later year. The cut points are chosen by dynamic programming to make the yearly bus requirement as even as possible
(least sum of squared gaps to 1/5 of the total), subject to the depot timeline above: a line can take year *y* only if its depot can
power all its converted lines in *y*. Lines labelled Opportunity (six) get a year like the others; there is no Not_feasible line.
""")

code(r'''
def headroom(dep, d, y, hyp):
    """Share of depot d's full-electric night energy it can power by the end of year y."""
    if y < dep.site_open[d]:
        return 0.0
    if dep.needs_works[d] and y >= dep.ready_year[d]:
        return 1.0
    return min(1.0, conn_path(d, hyp[d], y) / dep.managed_full[d])


def assign_years(X, dep, hyp):
    X = X.copy()
    S = X[~X.is_base]
    n = len(S)
    B = np.concatenate([[0.0], np.cumsum(S.buses_need.values)])
    T = B[-1] / len(S1_YEARS)
    tot = S.depot.map(dep.night_kwh).values
    cum = S.groupby("depot").night_kwh.cumsum().values / tot + S.depot.map(dep.base_ze_kwh).values / tot
    nextbad = {}
    for y in S1_YEARS:
        ok = np.array([c <= headroom(dep, d, y, hyp) + 1e-9 for c, d in zip(cum, S.depot)])
        nbad = np.full(n + 1, n)
        for i in range(n - 1, -1, -1):
            nbad[i] = i if not ok[i] else nbad[i + 1]
        nextbad[y] = nbad
    f = np.full((len(S1_YEARS) + 1, n + 1), np.inf)
    arg = np.zeros((len(S1_YEARS) + 1, n + 1), dtype=int)
    f[0, 0] = 0.0
    for t, y in enumerate(S1_YEARS, start=1):
        nbad, prev = nextbad[y], f[t - 1]
        for k in range(n + 1):
            js = np.arange(k + 1)
            okj = (prev[: k + 1] < np.inf) & (nbad[: k + 1] >= k)
            if not okj.any():
                continue
            c = prev[: k + 1] + (B[k] - B[: k + 1] - T) ** 2
            c = np.where(okj, c, np.inf)
            j = int(np.argmin(c))
            f[t, k], arg[t, k] = c[j], js[j]
    assert np.isfinite(f[-1, n]), "no feasible year assignment"
    yrs, k = np.zeros(n, dtype=int), n
    for t in range(len(S1_YEARS), 0, -1):
        j = arg[t, k]
        yrs[j:k] = S1_YEARS[t - 1]
        k = j
    X["electrification_year"] = 2025
    X.loc[S.index, "electrification_year"] = yrs
    return X


X0 = assign_years(X0, dep0, hyp0)
yr = X0.pivot_table(index="depot", columns="electrification_year", values="buses_need", aggfunc="sum", fill_value=0).loc[order0]
print("buses needed (peak x 1.105) by depot and S1 year:")
print(yr.round(0).astype(int).to_string())
print("\ntotal per year:", yr.sum().round(0).astype(int).to_dict(), "| even target per year:",
      round(X0.loc[~X0.is_base, "buses_need"].sum() / 5, 1))
print("lines per year:", X0.electrification_year.value_counts().sort_index().to_dict())
mono = X0.sort_values("priority_rank").electrification_year.is_monotonic_increasing
print("check: a better rank never has a later year ->", "PASS" if mono else "FAIL")
conv0 = X0.groupby("depot").electrification_year.max().loc[order0]
print("depot conversion_year (latest year of its lines):", conv0.to_dict())
print("\nper depot, energy share electrified by year end vs what the connection allows (S1):")
for d in order0:
    sub = X0[X0.depot == d]
    row = []
    for y in S1_YEARS:
        sh = sub.loc[sub.electrification_year <= y, "night_kwh"].sum() / dep0.night_kwh[d]
        row.append(f"{y}: {sh:5.1%} / {headroom(dep0, d, y, hyp0):5.1%}")
    print(f"  {d:12s}", " | ".join(row))
''')

# ---------------- 13. M12 ----------------
md(r"""
## 13. Fleet ledger (M12)
**Baseline, 31 Dec 2025** (both scenarios start here, D from EMT's vehicle register; the city's 2026 service charter prints the same 2,210):
2,210 buses = 452 battery-electric + 10 hydrogen + 1,748 CNG. There is no hybrid or diesel bus in the baseline
(the register's 13 CNG "other" buses are counted as CNG; the 44 electric "other" midibuses as battery-electric), so `n_bev + n_h2 + n_cng = fleet_total` holds without a fourth class.

**Rules used in both scenarios**
* Fleet total constant at 2,210 (no sourced fleet-size plan; see section 12). Every new zero-emission bus replaces one CNG bus.
* CNG buses retire **oldest first**, by entry year (`evidence/tables/fleet_age_profile_2025.csv`). Service life **15 years** (A; EMT's 2026 retirements had a median age of 14.9).
* Battery-electric buses that reach 15 years are replaced like for like (2033-2035: the 2018-2020 cohorts), in both scenarios.
* The 10 hydrogen buses stay to 2035 (they entered in 2025). No new hydrogen bus is bought (no tender, budget or second phase found).
* No CNG bus is bought: EMT's stated policy since August 2023 is electric or hydrogen only (V). So S0 needs no CNG price.

**S0, plan-based.** Unadjusted pace from the fleet history: (462 - 76) / 5 = **77.2 zero-emission buses a year** (2021-2025).
Adjusted pace (argued from `announced_plans.csv`):
* 2026: **70** (EMT 2026 budget, V; "about 70 by year end" in the trade press, V). Contract split: 50 standard, 20 articulated (D).
* 2027: **65** (EMT 2027 budget, V; it reaches "almost 600" zero-emission buses). 55 standard, 10 articulated (D).
* 2028-2035: the 2021-2025 pace again, 77.2 a year (A): nothing is ordered after 2027 and there is no grant on the 2026 order.
* **Renewal floor:** if more CNG buses reach 15 years in a year than the pace replaces, S0 buys enough electric buses to replace them (A),
  because EMT buys no CNG. This binds from 2033, when the large 2017-2020 CNG cohorts age out.

**S1, accelerated.** Every line converts in its File 2 year. The CNG buses retired and the electric buses bought each year follow the
buses those lines need, scaled so that all 1,748 CNG buses are gone by 31 Dec 2030.
""")

code(r"""
age = load(RESEARCH / "fleet_age_profile_2025.csv")
hist = load(HANDOFF / "fleet_history.csv")
CNG_COH = dict(zip(age.entry_year, age.cng))
BEV_COH = dict(zip(age.entry_year, age.electric))
H2_COH = dict(zip(age.entry_year, age.hydrogen))
b25 = hist.set_index("year").loc[2025]
print("\n31 Dec 2025 baseline (fleet history):", {k: int(b25[k]) for k in ["fleet_total", "n_bev", "n_h2", "n_cng"]},
      "| ze_share_pct", b25.ze_share_pct)
print("cohort sums: CNG", sum(CNG_COH.values()), "| BEV", sum(BEV_COH.values()), "| H2", sum(H2_COH.values()))
assert (sum(CNG_COH.values()), sum(BEV_COH.values()), sum(H2_COH.values())) == (b25.n_cng, b25.n_bev, b25.n_h2)
assert sum(CNG_COH.values()) + sum(BEV_COH.values()) + sum(H2_COH.values()) == FLEET_TOTAL
ZE0, CNG0 = int(b25.n_bev + b25.n_h2), int(b25.n_cng)

S0_PACE_UNADJ = (hist.set_index("year").ze_total[2025] - hist.set_index("year").ze_total[2020]) / 5
def cum_round(total, weights):
    w = np.asarray(weights, dtype=float)
    c = np.round(total * np.cumsum(w) / w.sum()).astype(int)
    return np.diff(np.concatenate([[0], c]))
unadj = {y: int(v) for y, v in zip(YEARS, cum_round(S0_PACE_UNADJ * len(YEARS), np.ones(len(YEARS))))}
S0_PACE = {**unadj, 2026: 70, 2027: 65}
S0_ART = {2026: 20, 2027: 10}       # D: 30 articulated buses for line 34, end 2026 to mid-January 2027
print(f"\nS0 unadjusted pace (2021-2025): {S0_PACE_UNADJ:.1f} a year -> integers {unadj}")
print("S0 adjusted pace before the renewal floor:", S0_PACE)


def fleet_ledger(scn, cfg, s1_add=None, s1_ret=None, pace=None, floor=True):
    life = cfg["life"]
    cng, bev, h2 = dict(CNG_COH), dict(BEV_COH), dict(H2_COH)
    rows = []
    for y in YEARS:
        n_cng = sum(cng.values())
        due_cng = sum(v for e, v in cng.items() if e <= y - life)
        if scn == 0:
            ze_add = min(n_cng, max(pace[y], due_cng) if floor else pace[y])
            ret_c = ze_add
        else:
            ze_add, ret_c = int(s1_add[y]), int(s1_ret[y])
        left, early, early_val, ages = ret_c, 0, 0.0, []
        for e in sorted(cng):
            take = min(cng[e], left)
            if take:
                a = y - e
                ages += [a] * take
                if a < life:
                    early += take
                    early_val += take * CNG_BUS_EUR * (life - a) / life
                cng[e] -= take
                left -= take
        assert left == 0
        due_b = [e for e in bev if e <= y - life]
        ret_b = sum(bev[e] for e in due_b)
        for e in due_b:
            bev[e] = 0
        bev[y] = bev.get(y, 0) + ze_add + ret_b
        n_bev, n_h2, n_cng = sum(bev.values()), sum(h2.values()), sum(cng.values())
        rows.append(dict(year=y, scenario=scn, ze_added=ze_add, bev_replaced=ret_b, bev_bought=ze_add + ret_b,
                         cng_retired=ret_c, cng_due=due_cng, cng_retired_early=early, early_value_eur=early_val,
                         mean_age_retired=np.mean(ages) if ages else np.nan,
                         n_bev=n_bev, n_h2=n_h2, n_cng=n_cng, fleet_total=n_bev + n_h2 + n_cng))
    return pd.DataFrame(rows)


def s1_schedule(X, cfg):
    by = X[~X.is_base].groupby("electrification_year").buses_need.sum().reindex(S1_YEARS).fillna(0)
    add = {y: int(v) for y, v in zip(S1_YEARS, cum_round(cfg["fleet"] - ZE0, by.values))}
    ret = {y: int(v) for y, v in zip(S1_YEARS, cum_round(CNG0, by.values))}
    for y in YEARS[5:]:
        add[y], ret[y] = 0, 0
    return add, ret


s0_unadj = fleet_ledger(0, CFG0, pace=unadj, floor=False)
led0 = fleet_ledger(0, CFG0, pace=S0_PACE)
s1_add0, s1_ret0 = s1_schedule(X0, CFG0)
led1 = fleet_ledger(1, CFG0, s1_add0, s1_ret0)
cols = ["year", "ze_added", "bev_replaced", "bev_bought", "cng_due", "cng_retired", "cng_retired_early", "mean_age_retired",
        "n_bev", "n_h2", "n_cng", "fleet_total"]
for name, L in [("S0 UNADJUSTED (77.2 a year, no renewal floor) - shown, not used", s0_unadj),
                ("S0 ADJUSTED (used in File 4)", led0), ("S1 (used in File 4)", led1)]:
    L = L.assign(ze_share_pct=(100 * (L.n_bev + L.n_h2) / L.fleet_total).round(1))
    print(f"\n== {name}")
    print(L[cols + ["ze_share_pct"]].to_string(index=False, float_format=lambda v: f"{v:.1f}"))
print("\nS1 check: CNG retired each year >= CNG due by age ->",
      "PASS" if (led1.cng_retired >= led1.cng_due.where(led1.n_cng.shift(fill_value=CNG0) > 0, 0)).all() else "FAIL (some due buses stay)")
""")

code(r'''
def line_states(X, scn, led=None):
    """Technology of each line at each year end, 2025-2035."""
    Xs = X.sort_values("priority_rank")
    out = []
    if scn == 0:
        stock = dict(zip(led.year, led.n_bev + led.n_h2))
        stock[2025] = ZE0
        cumneed = Xs.buses_need.cumsum().values
    for y in [2025] + YEARS:
        if scn == 1:
            ze = Xs.is_base.values | (Xs.electrification_year.values <= y)
        else:
            ze = Xs.is_base.values | (cumneed <= stock[y] + 0.5)
        tech = np.where(ze, np.where(Xs.base_tech.values == "H2", "H2", "BEV"), "CNG")
        out.append(pd.DataFrame({"line_id": Xs.line_id.values, "scenario": scn, "year": y, "tech": tech}))
    return pd.concat(out, ignore_index=True)


st0, st1 = line_states(X0, 0, led0), line_states(X0, 1)
lys = pd.concat([st0, st1], ignore_index=True)
for s, st in [(0, st0), (1, st1)]:
    c = st.groupby(["year", "tech"]).size().unstack(fill_value=0)
    print(f"S{s}: lines by technology at year end\n", c.T.to_string())
s0_first = st0[st0.tech != "CNG"].groupby("line_id").year.min()
late = X0[~X0.is_base].assign(s0_year=lambda d: d.line_id.map(s0_first))
print("\nS0: non-baseline lines converted by 2035:", int(late.s0_year.notna().sum()), "of", len(late),
      "| depots reached:", late.dropna(subset=["s0_year"]).groupby("depot").s0_year.min().astype(int).to_dict())
lys.to_csv(HANDOFF / "line_year_state.csv", index=False, encoding="utf-8")
print("saved analysis/handoff/line_year_state.csv shape", lys.shape, "columns", list(lys.columns))
''')

# ---------------- 14. M13 ----------------
md(r"""
## 14. Energy, fuel and CO2 (M13)
Service km come from the line states: each line's reference-day km x 365 (the brief's annualisation) goes to the technology the line has that year,
with the line's bus size. So the Standard / Articulated km mix is the File 2 `bus_type` mix (articulated lines carry 3.6 % of km).

* `electricity_mwh` = battery-electric km x kWh/km (1.30 or 1.85) / 0.90 / 1000: **grid-input** energy. Battery energy is the same without the / 0.90.
* `cng_t` = CNG km x 0.45 or 0.65 kg/km / 1000.
* `co2_t` = `cng_t` x 2.787 t CO2e per t (MITECO 2025, tank-to-wheel) + `electricity_mwh` x 0.1084 t per MWh (REE 2025). Hydrogen: zero tailpipe;
  hydrogen production is not added (the brief's mandatory treatment; same in both scenarios).
* `co2_avoided_t` = counterfactual - `co2_t`. Counterfactual: the scenario's fleet and service km that year with the zero-emission share of fleet
  and of km held at 31 Dec 2025, same factors. Fleet and km are constant here, so the counterfactual is the 2025 line state priced each year.
""")

code(r"""
def energy_table(st, X):
    m = st.merge(X[["line_id", "daily_km", "bus_type", "kwh_km"]], on="line_id", how="left")
    m["km"] = m.daily_km * DAYS
    m["batt_mwh"] = np.where(m.tech == "BEV", m.km * m.kwh_km / 1000, 0.0)
    m["cng_kg"] = np.where(m.tech == "CNG", m.km * m.bus_type.map(CNG_KG_KM), 0.0)
    g = m.groupby("year")
    E = pd.DataFrame({"km_total": g.km.sum(),
                      "km_ze": m.km.where(m.tech != "CNG", 0).groupby(m.year).sum(),
                      "battery_mwh": g.batt_mwh.sum(), "cng_t": g.cng_kg.sum() / 1000})
    E["electricity_mwh"] = E.battery_mwh / GRID_EFF
    E["co2_t"] = E.cng_t * 1000 * EF_CNG + E.electricity_mwh * EF_ELEC
    E["co2_avoided_t"] = E.co2_t.loc[2025] - E.co2_t
    E["ze_km_share_pct"] = 100 * E.km_ze / E.km_total
    km = m.pivot_table(index="year", columns=["tech", "bus_type"], values="km", aggfunc="sum", fill_value=0) / 1e6
    km.columns = [f"{a}_{b[:3]}_Mkm" for a, b in km.columns]
    return E, km


en0, km0 = energy_table(st0, X0)
en1, km1 = energy_table(st1, X0)
print("31 Dec 2025 state: zero-emission share of service km", round(en0.ze_km_share_pct[2025], 2), "% vs of fleet",
      round(100 * ZE0 / FLEET_TOTAL, 2), "%")
print("counterfactual CO2 (2025 shares, every year):", round(en0.co2_t[2025], 1), "t")
for s, E, K in [(0, en0, km0), (1, en1, km1)]:
    print(f"\n== S{s}: service km by technology and bus size (million km)")
    print(K.round(2).to_string())
    print(E[["km_total", "ze_km_share_pct", "battery_mwh", "electricity_mwh", "cng_t", "co2_t", "co2_avoided_t"]]
          .to_string(float_format=lambda v: f"{v:,.1f}"))
""")

md(r"""
**S0: line states against a plain fleet-share split.** The brief accepts allocating S0 km in proportion to fleet shares.
We use line states (the same rank order, a line converting once the electric stock covers its buses). The comparison below shows how much the choice matters.
""")

code(r"""
tot_km = en0.km_total.loc[2025]
art_km_share = (X0.daily_km * (X0.bus_type == "Articulated")).sum() / X0.daily_km.sum()
fs = []
for y in YEARS:
    r = led0.set_index("year").loc[y]
    ze = (r.n_bev + r.n_h2) / r.fleet_total
    h2 = r.n_h2 / r.fleet_total
    km_bev, km_cng = tot_km * (ze - h2), tot_km * (1 - ze)
    kwh = (1 - art_km_share) * KWH_PER_KM["Standard"] + art_km_share * KWH_PER_KM["Articulated"]
    kg = (1 - art_km_share) * CNG_KG_KM["Standard"] + art_km_share * CNG_KG_KM["Articulated"]
    el, cg = km_bev * kwh / GRID_EFF / 1000, km_cng * kg / 1000
    fs.append(dict(year=y, fleet_ze_pct=100 * ze, line_ze_km_pct=en0.ze_km_share_pct[y], co2_fleet_split=cg * 1000 * EF_CNG + el * EF_ELEC,
                   co2_line_states=en0.co2_t[y]))
fs = pd.DataFrame(fs)
fs["diff_pct"] = 100 * (fs.co2_line_states / fs.co2_fleet_split - 1)
print(f"articulated share of km (File 2 mix): {art_km_share:.2%}")
print(fs.to_string(index=False, float_format=lambda v: f"{v:,.1f}"))
""")

# ---------------- 15. M14 ----------------
md(r"""
## 15. Capex (M14)
Per year and scenario, constant 2025 euros, ex VAT, undiscounted:
* **Buses:** every bus bought at the brief's prices (615,000 standard, 800,000 articulated). Size of the new buses = size mix of the lines converted that year
  (S0 2026-2027: the contracted split). Like-for-like replacements of old electric buses are priced as standard (A). No CNG or hydrogen bus is bought.
* **Chargers:** one 100 kW position per added electric bus, in the year the bus arrives.
* **Depot works:** at Upgrade/Critical depots only, per position for the buses of the lines converting there, booked the year **before** the line's year (2026 at the earliest).
* **Grid:** at Upgrade/Critical depots only. Each year the managed MW of the depot's converted lines is compared with the connection
  (committed works included); each new MW of shortfall is priced and booked the year before it is needed.

The La Elipa rebuild (112.1 M EUR, awarded 30 Sep 2026) and the committed Sanchinarro (12.6 M) and Carabanchel articulated (9.5 M estimate) works
happen in both scenarios; they are printed below but kept out of `capex_meur` except through the unit costs above, so the S1-S0 premium is unaffected.
Terminal chargers for the six Opportunity lines are not priced (no sourced unit cost for 360 kW terminal chargers; open).
""")

code(r"""
def capex_table(scn, led, st, X, dep, cfg, hyp):
    Xi = X.set_index("line_id")
    tech = st.pivot(index="line_id", columns="year", values="tech")
    ze = tech.ne("CNG")
    first = ze.idxmax(axis=1).where(ze.any(axis=1))
    first = first[~Xi.is_base.reindex(first.index).astype(bool)]
    new = Xi.loc[first.dropna().index].assign(year=first.dropna().astype(int))
    L = led.set_index("year")
    rows = []
    for y in YEARS:
        nw = new[new.year == y]
        share = (nw.buses_need * (nw.bus_type == "Articulated")).sum() / nw.buses_need.sum() if len(nw) else 0.0
        add = int(L.ze_added[y])
        art = S0_ART[y] if (scn == 0 and y in S0_ART) else int(round(add * share))
        std = add - art + int(L.bev_replaced[y])
        rows.append(dict(year=y, buy_std=std, buy_art=art, bus_eur=std * PRICE["Standard"] + art * PRICE["Articulated"],
                         chargers=add, charger_eur=add * cfg["charger"]))
    C = pd.DataFrame(rows).set_index("year")
    C["works_eur"], C["grid_eur"], C["works_depots"], C["grid_mw"] = 0.0, 0.0, "", 0.0
    wk = new[new.depot.map(dep.needs_works).astype(bool)]
    for _, r in wk.iterrows():
        yb = max(2026, r.year - 1)
        if yb in C.index:
            C.loc[yb, "works_eur"] += r.buses_need * cfg["works"]
            if r.depot not in C.loc[yb, "works_depots"]:
                C.loc[yb, "works_depots"] += r.depot + ";"
    for d in dep.index[dep.needs_works]:
        sub = X[X.depot == d]
        run_max = 0.0
        for y in [2025] + YEARS:
            on = sub.line_id.isin(tech.index[ze[y]])
            need = dep.managed_full[d] * sub.night_kwh[on.values].sum() / dep.night_kwh[d]
            gap = max(0.0, need - conn_path(d, hyp[d], y))
            if gap > run_max + 1e-9:
                yb = max(2026, y - 1)
                C.loc[yb, "grid_mw"] += gap - run_max
                C.loc[yb, "grid_eur"] += (gap - run_max) * cfg["grid"]
                if d not in C.loc[yb, "works_depots"]:
                    C.loc[yb, "works_depots"] += d + ";"
                run_max = gap
    C["capex_meur"] = (C.bus_eur + C.charger_eur + C.works_eur + C.grid_eur) / 1e6
    C["n_depots_works"] = C.works_depots.str.count(";")
    return C


cx0 = capex_table(0, led0, st0, X0, dep0, CFG0, hyp0)
cx1 = capex_table(1, led1, st1, X0, dep0, CFG0, hyp0)
for s, C in [(0, cx0), (1, cx1)]:
    show = C.assign(bus_meur=C.bus_eur / 1e6, charger_meur=C.charger_eur / 1e6, works_meur=C.works_eur / 1e6, grid_meur=C.grid_eur / 1e6)
    print(f"\n== S{s} capex components (M EUR)")
    print(show[["buy_std", "buy_art", "bus_meur", "chargers", "charger_meur", "works_meur", "grid_mw", "grid_meur", "capex_meur", "works_depots"]]
          .to_string(float_format=lambda v: f"{v:,.2f}"))
    print(f"total 2026-2035: {C.capex_meur.sum():,.1f} M EUR | buses bought {int(C.buy_std.sum() + C.buy_art.sum())}")
committed = {"La Elipa new depot (award 30 Sep 2026)": 112.119303, "Sanchinarro 114 pantographs (award Mar 2026)": 12.58141359,
             "Carabanchel 27 articulated points (tender estimate)": 9.53450701}
print("\ncommitted projects in both scenarios, not in capex_meur (M EUR):", committed)
""")

md(r"""
**Cost of acceleration.** The premium is the extra cumulative capex of S1 over S0 (2026-2035) divided by the extra cumulative CO2 avoided.
Part of the premium is timing: S1 buys in 2026-2030 buses that S0 would buy after 2035 anyway. The value of CNG buses retired before 15 years
is their straight-line residual value at the 2021 award price (291,346 EUR, D; 2021 euros, A).
""")

code(r"""
def summarize(led0, led1, cx0, cx1, en0, en1, X, label=""):
    c0, c1 = cx0.capex_meur.sum(), cx1.capex_meur.sum()
    a0, a1 = en0.co2_avoided_t.loc[YEARS].sum(), en1.co2_avoided_t.loc[YEARS].sum()
    return dict(capex_s0_meur=c0, capex_s1_meur=c1, extra_capex_meur=c1 - c0, avoided_s0_kt=a0 / 1e3, avoided_s1_kt=a1 / 1e3,
                extra_avoided_kt=(a1 - a0) / 1e3, premium_eur_per_t=(c1 - c0) * 1e6 / (a1 - a0),
                s1_eur_per_t=c1 * 1e6 / a1, early_cng_s0=int(led0.cng_retired_early.sum()), early_cng_s1=int(led1.cng_retired_early.sum()),
                early_value_s0_meur=led0.early_value_eur.sum() / 1e6, early_value_s1_meur=led1.early_value_eur.sum() / 1e6,
                s1_capex_by_2028_meur=cx1.loc[2026:2028, "capex_meur"].sum(),
                s1_max_buses_year=int(led1.ze_added.max()), s1_min_buses_year=int(led1.set_index("year").ze_added.loc[S1_YEARS].min()),
                s1_max_depots_works_same_year=int(cx1.n_depots_works.max()),
                ze_2030_s0=float(100 * (led0.set_index("year").loc[2030, ["n_bev", "n_h2"]].sum()) / FLEET_TOTAL),
                ze_2035_s0=float(100 * (led0.set_index("year").loc[2035, ["n_bev", "n_h2"]].sum()) / FLEET_TOTAL))


SUM0 = summarize(led0, led1, cx0, cx1, en0, en1, X0)
for k, v in SUM0.items():
    print(f"  {k:32s} {v:,.2f}" if isinstance(v, float) else f"  {k:32s} {v}")
print(f"\nacceleration premium: {SUM0['extra_capex_meur']:,.1f} M EUR more capex buys {SUM0['extra_avoided_kt']:,.1f} kt more CO2 avoided"
      f" -> {SUM0['premium_eur_per_t']:,.0f} EUR per extra tonne")
print(f"CNG buses retired before 15 years: S0 {SUM0['early_cng_s0']} (residual {SUM0['early_value_s0_meur']:.1f} M EUR) | "
      f"S1 {SUM0['early_cng_s1']} (residual {SUM0['early_value_s1_meur']:.1f} M EUR)")
early = led1[led1.cng_retired_early > 0][["year", "cng_retired", "cng_retired_early", "mean_age_retired", "early_value_eur"]]
print(early.assign(early_value_meur=early.early_value_eur / 1e6).drop(columns="early_value_eur").to_string(index=False, float_format=lambda v: f"{v:.1f}"))
""")

md(r"""
**Earliest credible year for 100 %.** Three limits, each from evidence:
1. **Deliveries.** 2026 and 2027 are fixed by the existing orders and budgets (70 and 65 buses). Any bus beyond that needs a tender in 2027.
   The most buses EMT has ever taken into the fleet in one year is the benchmark for what its workshops, depots and suppliers can absorb.
2. **Depot power.** Critical depots cannot take their full electric fleet before reinforcement (2028 in our main case); La Elipa reopens in mid-2029.
3. **Money.** S1 needs roughly the yearly capex below, against the 47.7 M EUR EMT budgeted for buses in 2026 (V).
""")

code(r"""
entries = (age.cng + age.electric + age.hydrogen).set_axis(age.entry_year)
max_rate, max_year = int(entries.max()), int(entries.idxmax())
print("buses entering the fleet per year (register cohorts still in the fleet):", entries.to_dict())
print(f"highest single year: {max_year} with {max_rate} buses (a lower bound: some buses of that year have already left)")
need_after_2027 = CNG0 - 70 - 65
rows = []
for rate in [max_rate, 300, 250, 200, int(round(S0_PACE_UNADJ * 2))]:
    yrs_needed = math.ceil(need_after_2027 / rate)
    rows.append(dict(rate_per_year_from_2028=rate, years_needed=yrs_needed, year_100pct=2027 + yrs_needed,
                     capex_per_year_meur=round(rate * (PRICE["Standard"] + CHARGER_EUR) / 1e6, 1)))
er = pd.DataFrame(rows)
print(f"CNG buses left after the 2026-2027 orders: {need_after_2027}")
print(er.to_string(index=False))
print("S1 as modelled needs per year:", led1.set_index("year").ze_added.loc[S1_YEARS].to_dict(),
      "| S1 capex per year (M EUR):", cx1.capex_meur.loc[S1_YEARS].round(1).to_dict())
no_early = max(e for e, v in CNG_COH.items() if v > 0) + SERVICE_LIFE
print(f"without early retirement the last CNG bus (entered {no_early - SERVICE_LIFE}) leaves in {no_early}")
EARLIEST = int(er.loc[0, "year_100pct"])
print(f"\nearliest credible year (deliveries at EMT's best year from 2028, depots reinforced by 2028, La Elipa 2029): {EARLIEST}")
""")

# ---------------- 16. M15 ----------------
md(r"""
## 16. Stress tests and ranges (M15, supplementary: none of this changes Files 2-4)
`run(cfg)` repeats sections 12-15 for one set of settings. Each sweep changes one input and keeps the rest at the main case.
* **Depot allocation rule:** main (capped least empty running), nearest depot without cap, four depots (La Elipa never reopens).
* **Connection hypothesis:** the seven of part 1 (contract P6, 23-24 h period, chargers x 0.58, contract + grid node, low, high, announced 2030).
* **Reserve ratio:** buses per peak bus 1.05, 1.105 (main), 1.15, 1.20. In S1 the fleet becomes `2,000 x ratio`, so the number of buses to buy changes.
* **Bus size:** main (5 articulated lines), line 34 only (the only official evidence), all standard.
* **Charger cost:** 26,333 / 38,983 (main) / 83,324 EUR per position.
* Also, because they set the timing: reinforcement year (2028, 2029, 2030) and service life (12, 15, 18 years).
""")

code(r"""
import time

def run(cfg, fixed=None):
    hyp = hyp_series(cfg["hyp"])
    X = prepare_lines(cfg)
    dep, order = depot_frame(X, cfg, hyp)
    X = rank_lines(X, dep, order, cfg)
    if fixed is None:
        X = assign_years(X, dep, hyp)
    else:
        X = X.drop(columns="priority_rank").merge(fixed, on="line_id").sort_values("priority_rank")
    add, ret = s1_schedule(X, cfg)
    l0, l1 = fleet_ledger(0, cfg, pace=S0_PACE), fleet_ledger(1, cfg, add, ret)
    s0, s1 = line_states(X, 0, l0), line_states(X, 1)
    e0, _ = energy_table(s0, X)
    e1, _ = energy_table(s1, X)
    c0, c1 = capex_table(0, l0, s0, X, dep, cfg, hyp), capex_table(1, l1, s1, X, dep, cfg, hyp)
    m = summarize(l0, l1, c0, c1, e0, e1, X)
    m["order"] = " > ".join(o[:5] for o in order)
    m["labels"] = " ".join(f"{d[:4]}:{dep.label[d][0]}" for d in dep.index)
    m["managed_mw"] = dep.managed_full.to_dict()
    m["conversion_year"] = X.groupby("depot").electrification_year.max().to_dict()
    m["s1_buses_by_year"] = [int(add[y]) for y in S1_YEARS]
    return m, dict(X=X, dep=dep, led0=l0, led1=l1, cx0=c0, cx1=c1, en0=e0, en1=e1)

t = time.time()
M0, R0 = run(CFG0)
print(f"run(CFG0) in {time.time() - t:.1f} s; reproduces the main case:",
      "PASS" if abs(M0["capex_s1_meur"] - SUM0["capex_s1_meur"]) < 1e-6 and abs(M0["avoided_s1_kt"] - SUM0["avoided_s1_kt"]) < 1e-9 else "FAIL")

SIZE = {"main (5 articulated lines)": None,
        "line 34 only": lambda X: pd.Series(np.where(X.line_id == "34", "Articulated", "Standard"), index=X.index),
        "all standard": lambda X: pd.Series("Standard", index=X.index)}
SWEEPS = [("allocation", v, dict(alloc=c)) for v, c in [("main", "depot_name"), ("nearest, no cap", "depot_alt_rule"), ("four depots", "depot_four_sites")]]
SWEEPS += [("connection", k, dict(hyp=c)) for k, c in HYP.items()]
SWEEPS += [("reserve ratio", f"{r:.3f}", dict(R=r, fleet=int(round(TOTAL_PEAK * r)))) for r in [1.05, R_BASE, 1.15, 1.20]]
SWEEPS += [("bus size", k, dict(size=f)) for k, f in SIZE.items()]
SWEEPS += [("charger cost", f"{c:,.0f}", dict(charger=c)) for c in [T8.eur.charger_low, CHARGER_EUR, T8.eur.charger_high]]
SWEEPS += [("reinforcement year", str(e), dict(E=e)) for e in [2028, 2029, 2030]]
SWEEPS += [("service life", str(l), dict(life=l)) for l in [12, 15, 18]]
rows = []
for grp, val, ch in SWEEPS:
    m, _ = run({**CFG0, **ch})
    rows.append(dict(sweep=grp, value=val, labels=m["labels"], order=m["order"],
                     s1_buses=m["s1_buses_by_year"], s1_capex_meur=m["capex_s1_meur"], s0_capex_meur=m["capex_s0_meur"],
                     premium_eur_t=m["premium_eur_per_t"], s1_avoided_kt=m["avoided_s1_kt"], s0_ze_2030=m["ze_2030_s0"],
                     max_depots_works=m["s1_max_depots_works_same_year"], early_cng_s1=m["early_cng_s1"]))
sweep = pd.DataFrame(rows)
with pd.option_context("display.max_colwidth", 80, "display.width", 250):
    print(sweep.to_string(index=False, float_format=lambda v: f"{v:,.1f}"))
""")

md(r"""
**1,000 random draws** over the uncertain proxies, holding the main plan's ranks and years fixed (bands for the recommended plan).
Distributions (all supplementary; classes in the assumptions register):

| Input | Distribution | Basis |
|---|---|---|
| Connection MW, each depot | uniform(low, high) of part 1 | P |
| Allocation rule | main with p = 0.8, nearest with p = 0.2 | A |
| Lines 27, 70, 136, 141 articulated | each Bernoulli(0.5); line 34 stays articulated | A (weak evidence, Gate B) |
| Energy per km, both sizes | x triangular(0.90, 1.00, 1.20) | A (winter heating, ageing) |
| Buses per peak bus | uniform(1.05, 1.15) | A |
| Charger EUR per position | triangular(26,333, 38,983, 83,324) | D |
| Works EUR per position | triangular(56,780, 56,780, 112,636) | D |
| Grid EUR per MW | triangular(58,537, 150,000, 300,000) | P / A |
""")

code(r"""
rng = np.random.default_rng(20261115)
N_DRAWS = 1000
FIXED = X0[["line_id", "priority_rank", "electrification_year"]]
lo, hi = DM.connection_mw_low.astype(float), DM.connection_mw_high.astype(float)
WEAK = ["27", "70", "136", "141"]
draw_rows, mw_rows, lab_rows = [], [], []
t = time.time()
for i in range(N_DRAWS):
    conn_draw = {d: rng.uniform(lo[d], hi[d]) for d in DM.index}
    DM["connection_mw_draw"] = pd.Series(conn_draw)
    art = {l: rng.random() < 0.5 for l in WEAK}
    size_f = lambda X, art=art: pd.Series(np.where(X.line_id.isin([l for l, a in art.items() if a] + ["34"]), "Articulated", "Standard"), index=X.index)
    R = rng.uniform(1.05, 1.15)
    cfg = {**CFG0, "hyp": "connection_mw_draw", "alloc": "depot_alt_rule" if rng.random() < 0.2 else "depot_name",
           "size": size_f, "kwh_mult": rng.triangular(0.90, 1.00, 1.20), "R": R, "fleet": int(round(TOTAL_PEAK * R)),
           "charger": rng.triangular(T8.eur.charger_low, CHARGER_EUR, T8.eur.charger_high),
           "works": rng.triangular(WORKS_EUR, WORKS_EUR + 1e-6, T8.eur.works_high),
           "grid": rng.triangular(T8.eur.grid_low, GRID_EUR_MW, T8.eur.grid_high)}
    m, o = run(cfg, fixed=FIXED)
    draw_rows.append(dict(draw=i, s1_capex_meur=m["capex_s1_meur"], s1_avoided_kt=m["avoided_s1_kt"], premium_eur_t=m["premium_eur_per_t"]))
    mw_rows.append(m["managed_mw"])
    lab_rows.append(o["dep"].label.to_dict())
DM = DM.drop(columns="connection_mw_draw")
print(f"{N_DRAWS} draws in {time.time() - t:.0f} s")
D = pd.DataFrame(draw_rows)
MW = pd.DataFrame(mw_rows)[DEPOT_ORDER]
LAB = pd.DataFrame(lab_rows)[DEPOT_ORDER]
q = lambda s: pd.Series({"low (p5)": s.quantile(0.05), "central (p50)": s.quantile(0.5), "high (p95)": s.quantile(0.95)})
bands = pd.concat([MW.apply(q).T.add_prefix("managed MW ").T, D[["s1_capex_meur", "s1_avoided_kt", "premium_eur_t"]].apply(q)], axis=1)
print("\nbands (main case for reference: managed MW", {d: round(v, 2) for d, v in M0["managed_mw"].items()},
      f"| S1 capex {M0['capex_s1_meur']:,.0f} M EUR | S1 avoided {M0['avoided_s1_kt']:,.0f} kt | premium {M0['premium_eur_per_t']:,.0f} EUR/t)")
print(bands.T.to_string(float_format=lambda v: f"{v:,.1f}"))
lab_freq = LAB.apply(lambda s: s.value_counts(normalize=True)).fillna(0).reindex(["Ready", "Upgrade", "Critical"]).fillna(0)
print("\nreadiness label frequency over the draws (File 3 main label in brackets):")
print(lab_freq.rename(columns={d: f"{d} [{DM.readiness_status[d]}]" for d in DEPOT_ORDER}).to_string(float_format=lambda v: f"{v:.0%}"))
mc_out = pd.concat([bands.T, lab_freq.T.add_prefix("share_")], axis=0)
""")

md(r"""
**Depot-led against city-wide ranking.** The city-wide order sorts all lines by CO2 avoided per euro and ignores depots.
Both use the same year rule and depot timeline. We compare the bus profile, capex timing, depots under works in the same year and CO2 avoided.
A third variant, "depot static", orders depots by the File 3 label only (Ready first, so La Elipa second), without timing.
""")

code(r"""
cmp_rows = []
for rk in ["depot", "city", "depot_static"]:
    m, o = run({**CFG0, "ranking": rk})
    cx = o["cx1"]
    cmp_rows.append(dict(ranking=rk, order=m["order"], s1_buses_by_year=m["s1_buses_by_year"],
                         std_buses_year=float(np.std(m["s1_buses_by_year"])),
                         capex_2026_2028_meur=m["s1_capex_by_2028_meur"], s1_capex_meur=m["capex_s1_meur"],
                         max_depots_works_same_year=m["s1_max_depots_works_same_year"],
                         depot_years_with_works=int((cx.n_depots_works > 0).sum()),
                         s1_avoided_kt=m["avoided_s1_kt"], avoided_2026_2028_kt=o["en1"].co2_avoided_t.loc[2026:2028].sum() / 1e3,
                         conversion_year=m["conversion_year"]))
rank_cmp = pd.DataFrame(cmp_rows)
with pd.option_context("display.max_colwidth", 120, "display.width", 250):
    print(rank_cmp.T.to_string())
""")

md_text(
    "m15_reading",
    r"""
**Reading of the stress tests.** (Filled after the first run.)
""",
)

# ---------------- 17. Files ----------------
md(r"""
## 17. Write Files 2, 3 and 4
* **File 2**: one row per line (234), sorted by `priority_rank`. All columns except `depot_name`, `priority_rank` and `electrification_year` are NB1's values.
* **File 3**: the five depots of part 1 plus `conversion_year` = latest `electrification_year` of the depot's lines.
* **File 4**: 20 rows, 2026-2035 x scenario 0 and 1. Fleet at year end; energy, emissions and capex for the whole year.
""")

code(r"""
FILES = BASE / "analysis" / "files"
FILES.mkdir(exist_ok=True)
F2_COLS = ["line_id", "daily_km", "peak_buses", "km_per_bus_day", "bus_type", "energy_kwh_bus_day", "charging_strategy",
           "depot_name", "priority_rank", "electrification_year", "co2_avoided_t_year"]
F3_COLS = FILE3_COLS + ["conversion_year"]
F4_COLS = ["year", "scenario", "fleet_total", "n_bev", "n_h2", "n_cng", "ze_share_pct", "electricity_mwh", "cng_t", "co2_t",
           "co2_avoided_t", "capex_meur"]

f2 = lines[["line_id", "daily_km", "peak_buses", "km_per_bus_day", "bus_type", "energy_kwh_bus_day", "charging_strategy",
            "depot_name", "co2_avoided_t_year"]].merge(X0[["line_id", "priority_rank", "electrification_year"]], on="line_id")
f2["peak_buses"] = f2.peak_buses.astype(int)
f2["priority_rank"] = f2.priority_rank.astype(int)
f2["electrification_year"] = f2.electrification_year.astype(int)
f2 = f2.sort_values("priority_rank")[F2_COLS]

f3 = depots_model[FILE3_COLS].copy()
f3["conversion_year"] = f3.depot_name.map(f2.groupby("depot_name").electrification_year.max()).astype(int)
f3 = f3[F3_COLS]

rows = []
for s, L, E, C in [(0, led0, en0, cx0), (1, led1, en1, cx1)]:
    Li = L.set_index("year")
    for y in YEARS:
        fl = int(Li.n_bev[y] + Li.n_h2[y] + Li.n_cng[y])
        rows.append(dict(year=y, scenario=s, fleet_total=fl, n_bev=int(Li.n_bev[y]), n_h2=int(Li.n_h2[y]), n_cng=int(Li.n_cng[y]),
                         ze_share_pct=round(100 * (Li.n_bev[y] + Li.n_h2[y]) / fl, 1),
                         electricity_mwh=round(E.electricity_mwh[y], 3), cng_t=round(E.cng_t[y], 3), co2_t=round(E.co2_t[y], 3),
                         co2_avoided_t=round(E.co2_avoided_t[y], 3), capex_meur=round(C.capex_meur[y], 3)))
f4 = pd.DataFrame(rows)[F4_COLS]

for name, df in [("File_2.csv", f2), ("File_3.csv", f3), ("File_4.csv", f4)]:
    df.to_csv(FILES / name, index=False, encoding="utf-8")
    print(f"saved analysis/files/{name} shape={df.shape}")

# supplementary tables for NB4 and the report
ledger_out = pd.concat([led0.merge(cx0.reset_index(), on="year"), led1.merge(cx1.reset_index(), on="year")], ignore_index=True)
ledger_out.to_csv(HANDOFF / "fleet_ledger_capex.csv", index=False, encoding="utf-8")
energy_out = pd.concat([en0.assign(scenario=0).join(km0), en1.assign(scenario=1).join(km1)]).reset_index()
energy_out.to_csv(HANDOFF / "energy_by_year.csv", index=False, encoding="utf-8")
sweep.astype({"s1_buses": str}).to_csv(HANDOFF / "roadmap_sweeps.csv", index=False, encoding="utf-8")
mc_out.to_csv(HANDOFF / "roadmap_mc_bands.csv", encoding="utf-8")
rank_cmp.astype(str).to_csv(HANDOFF / "ranking_comparison.csv", index=False, encoding="utf-8")
for n in ["fleet_ledger_capex.csv", "energy_by_year.csv", "roadmap_sweeps.csv", "roadmap_mc_bands.csv", "ranking_comparison.csv"]:
    print("saved handoff/" + n, pd.read_csv(HANDOFF / n).shape)
""")

md(r"""
### 17.1 Read the three files back from disk
""")

code(r"""
F2 = pd.read_csv(FILES / "File_2.csv", dtype={"line_id": str})
F3 = pd.read_csv(FILES / "File_3.csv")
F4 = pd.read_csv(FILES / "File_4.csv")
for name, df, cols in [("File_2.csv", F2, F2_COLS), ("File_3.csv", F3, F3_COLS), ("File_4.csv", F4, F4_COLS)]:
    print(f"== analysis/files/{name}: {len(df)} rows | columns match the brief: {list(df.columns) == cols}")
    print(df.dtypes.to_string())
    print(df.head(10).to_string(index=False))
    print()
""")

code(r"""
res = []
def chk(name, a, b, ok):
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {a} vs {b}")
    res.append(bool(ok))

g = F2.groupby("depot_name")
rep = pd.DataFrame({"n": g.size(), "buses": g.peak_buses.sum(), "mwh": (F2.peak_buses * F2.energy_kwh_bus_day).groupby(F2.depot_name).sum() / 1000,
                    "conv": g.electrification_year.max()})
F3i = F3.set_index("depot_name")
for d in F3i.index:
    chk(f"File 3 n_lines_assigned {d}", int(F3i.n_lines_assigned[d]), int(rep.n.get(d, 0)), F3i.n_lines_assigned[d] == rep.n.get(d, 0))
    chk(f"File 3 buses_assigned {d}", int(F3i.buses_assigned[d]), int(rep.buses.get(d, 0)), F3i.buses_assigned[d] == rep.buses.get(d, 0))
    chk(f"File 3 night_energy_mwh {d}", round(F3i.night_energy_mwh[d], 3), round(rep.mwh.get(d, 0), 3), abs(F3i.night_energy_mwh[d] - rep.mwh.get(d, 0)) < 0.01)
    chk(f"File 3 conversion_year {d}", int(F3i.conversion_year[d]), int(rep.conv.get(d, 0)), F3i.conversion_year[d] == rep.conv.get(d, 0))
chk("every File 2 depot_name is in File 3", sorted(set(F2.depot_name)), sorted(set(F3.depot_name)), set(F2.depot_name) <= set(F3.depot_name))
chk("File 3 peak_mw_unmanaged = buses x 100 / 1000", round(F3.peak_mw_unmanaged.sum(), 3), round(F3.buses_assigned.sum() * 0.1, 3),
    np.allclose(F3.peak_mw_unmanaged, F3.buses_assigned * CHARGER_KW / 1000))
chk("File 3 peak_mw_managed = MWh / (7 x 0.90)", round(F3.peak_mw_managed.sum(), 3), round((F3.night_energy_mwh / 6.3).sum(), 3),
    np.allclose(F3.peak_mw_managed, F3.night_energy_mwh / (CHARGE_HOURS * GRID_EFF), atol=0.002))
chk("File 3 readiness follows Rule 4", list(F3.readiness_status), [readiness(n, c) for n, c in zip(F3.peak_mw_managed, F3.connection_mw_estimate)],
    list(F3.readiness_status) == [readiness(n, c) for n, c in zip(F3.peak_mw_managed, F3.connection_mw_estimate)])
chk("priority_rank unique and 1..N", f"{F2.priority_rank.min()}..{F2.priority_rank.max()} ({F2.priority_rank.nunique()} unique)", f"1..{len(F2)}",
    sorted(F2.priority_rank) == list(range(1, len(F2) + 1)))
s = F2.sort_values("priority_rank")
bad = int((s.electrification_year.diff().fillna(0) < 0).sum())
chk("priority_rank consistent with electrification_year (no better rank with a later year)", f"{bad} violations", 0, bad == 0)
chk("electrification_year within 2025-2030", f"{F2.electrification_year.min()}-{F2.electrification_year.max()}", "2025-2030",
    F2.electrification_year.between(2025, 2030).all())
ok25 = set(F2.loc[F2.electrification_year == 2025, "line_id"]) == set(lines.loc[lines.ze_at_baseline.astype(bool), "line_id"])
chk("year 2025 only for lines zero-emission at the baseline", int((F2.electrification_year == 2025).sum()), int(lines.ze_at_baseline.astype(bool).sum()), ok25)
chk("File 4 has 20 rows, years 2026-2035, scenarios 0 and 1", len(F4), 20,
    len(F4) == 20 and set(F4.year) == set(YEARS) and F4.groupby("scenario").size().to_dict() == {0: 10, 1: 10})
ident = (F4.n_bev + F4.n_h2 + F4.n_cng == F4.fleet_total)
chk("n_bev + n_h2 + n_cng = fleet_total in every row", int(ident.sum()), len(F4), ident.all())
share = (100 * (F4.n_bev + F4.n_h2) / F4.fleet_total).round(1)
chk("ze_share_pct = 100 x (n_bev + n_h2) / fleet_total, one decimal", float((F4.ze_share_pct - share).abs().max()), 0.0,
    (F4.ze_share_pct - share).abs().max() < 1e-9)
s1 = F4[(F4.scenario == 1) & (F4.year >= 2030)]
chk("S1 ze_share_pct = 100 for 2030-2035", list(s1.ze_share_pct), [100.0] * 6, (s1.ze_share_pct == 100).all())
chk("S1 n_cng = 0 for 2030-2035", list(s1.n_cng), [0] * 6, (s1.n_cng == 0).all())
start0 = (int(led0.n_bev[0] - led0.ze_added[0]), int(led0.n_cng[0] + led0.cng_retired[0]))
start1 = (int(led1.n_bev[0] - led1.ze_added[0]), int(led1.n_cng[0] + led1.cng_retired[0]))
chk("both scenarios start from the same 31 Dec 2025 stock (n_bev, n_cng before 2026 flows)", start0, start1,
    start0 == start1 == (int(b25.n_bev), int(b25.n_cng)))
chk("n_h2 constant at the baseline in both scenarios", sorted(set(F4.n_h2)), [int(b25.n_h2)], set(F4.n_h2) == {int(b25.n_h2)})
chk("Madrid File 1 inputs: sum(File 2 daily_km), count(File 2)", f"{F2.daily_km.sum():,.3f} km, {len(F2)} lines",
    f"{P['RESOLVED']['daily_km_total']:,.3f} km, {P['RESOLVED']['n_lines']} lines",
    abs(F2.daily_km.sum() - P["RESOLVED"]["daily_km_total"]) < 0.01 and len(F2) == P["RESOLVED"]["n_lines"])
print(f"\n{sum(res)} of {len(res)} checks PASS")
print("\n31 Dec 2025 baseline (start of both scenarios, = File 1 Madrid fleet_total and ze_fleet):")
print(f"  fleet_total {int(b25.fleet_total)} | n_bev {int(b25.n_bev)} | n_h2 {int(b25.n_h2)} | n_cng {int(b25.n_cng)} | ze_fleet {ZE0} | "
      f"ze_share_pct {100 * ZE0 / b25.fleet_total:.1f}")
assert all(res)
""")

# ---------------- 18. H3 ----------------
md(r"""
## 18. Does H3 hold, and what do we recommend?
The key numbers, recomputed from the saved files.
""")

code(r"""
f4i = F4.set_index(["scenario", "year"])
print("ze_share_pct by year:")
print(F4.pivot(index="year", columns="scenario", values="ze_share_pct").to_string())
c0, c1 = F4[F4.scenario == 0].capex_meur.sum(), F4[F4.scenario == 1].capex_meur.sum()
a0, a1 = F4[F4.scenario == 0].co2_avoided_t.sum(), F4[F4.scenario == 1].co2_avoided_t.sum()
print(f"\ncumulative capex 2026-2035: S0 {c0:,.1f} | S1 {c1:,.1f} | extra {c1 - c0:,.1f} M EUR")
print(f"cumulative CO2 avoided 2026-2035: S0 {a0 / 1e3:,.1f} | S1 {a1 / 1e3:,.1f} | extra {(a1 - a0) / 1e3:,.1f} kt")
print(f"premium: {(c1 - c0) * 1e6 / (a1 - a0):,.0f} EUR per extra tonne | S1 capex per tonne avoided: {c1 * 1e6 / a1:,.0f} EUR")
print(f"CO2 in 2030: S0 {f4i.co2_t[(0, 2030)]:,.0f} t | S1 {f4i.co2_t[(1, 2030)]:,.0f} t (-{100 * (1 - f4i.co2_t[(1, 2030)] / en0.co2_t[2025]):.0f}% vs 2025)")
print(f"S1 buses a year 2026-2030: {led1.set_index('year').ze_added.loc[S1_YEARS].tolist()} vs {S0_PACE_UNADJ:.1f} historical "
      f"({led1.set_index('year').ze_added.loc[S1_YEARS].mean() / S0_PACE_UNADJ:.1f} times)")
print(f"earliest credible year: {EARLIEST} | S0 reaches {SUM0['ze_2030_s0']:.1f}% in 2030 and {SUM0['ze_2035_s0']:.1f}% in 2035")
print(f"value of CNG buses retired early: S1 {SUM0['early_value_s1_meur']:.1f} M EUR ({SUM0['early_cng_s1']} buses) vs S0 {SUM0['early_value_s0_meur']:.1f} M EUR")
""")

md_text(
    "h3_reading",
    r"""
### H3 reading
(Filled after the first run.)
""",
)

md_text(
    "recommendation",
    r"""
### Recommended path
(Filled after the first run.)
""",
)

nb.metadata["kernelspec"] = {
    "name": "python3",
    "display_name": "Python 3",
    "language": "python",
}
nb.metadata["language_info"] = {"name": "python"}
DST.parent.mkdir(parents=True, exist_ok=True)
nbformat.write(nb, DST)
print("written", DST, "cells:", len(nb.cells))
