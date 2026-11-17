"""Build pipeline/analysis/notebooks/NB1_lines_fleet.ipynb from the team notebook EMT_lines_buses1.ipynb.

The original notebook in the project root is only read, never changed.
Cells that still work are copied (some with small, asserted text replacements);
new cells are added for the Gate B tasks (T1-T6, T10, M1-M7).
Run:  pipeline/.venv/Scripts/python.exe -I pipeline/analysis/lines/nb1_build.py
"""

from pathlib import Path
import nbformat

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "EMT_lines_buses1.ipynb"
DST = ROOT / "pipeline" / "analysis" / "notebooks" / "NB1_lines_fleet.ipynb"
OUTLINE = ROOT / "pipeline" / "analysis" / "lines" / "nb1_owner_outline.md"

orig = nbformat.read(SRC, as_version=4)
O = [c.source for c in orig.cells]
assert len(O) == 24, len(O)

cells = []


def md(s):
    cells.append(nbformat.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    cells.append(nbformat.v4.new_code_cell(s.strip("\n")))


def patched(src, *pairs):
    for old, new in pairs:
        assert old in src, f"pattern not found: {old[:60]}"
        src = src.replace(old, new)
    return src


# The owner's to-do outline (task T-033, decision D-029): the first cell, removed before submission.
md(OUTLINE.read_text(encoding="utf-8"))

# ---------------------------------------------------------------------------------
md(r"""
# NB1 Lines and fleet: EMT Madrid line-by-line dataset
**IE Sustainability Datathon (Kearney x IE). Notebook 1 of 4.**

This notebook extends the team notebook `EMT_lines_buses1.ipynb` (kept unchanged in the project root).
It builds **one row per EMT line active on the Madrid reference date** and the fleet baseline, and hands them to NB2-NB4.

| Model | What it does here |
|---|---|
| M1 Service km per line | reference-day trips x shape distance, summed by line |
| M2 Peak buses | maximum buses across the hour bands of the official supply file (never the sum) |
| M3 Vehicle duties | trips chained by `block_id`; duty km mean and max |
| M4 Bus size per line | researched articulated lines, then a demand-based proxy for the rest of the articulated stock |
| M5 Energy and strategy | km per bus, kWh per bus, Depot / Opportunity / Not_feasible |
| M6 CO2 avoided | CNG minus electricity emissions over 365 days |
| M7 Checks and tests | reconciliation with EMT figures, vehicle-block sensitivity, a statistical test, the H1 verdict |

Also: fleet on 31 Dec 2025 by technology, size and age (T5); zero-emission stock 2020-2025 (T6); ridership by line (T4); route shapes for the map (T10).

**Fixed brief parameters** (mandatory outputs use only these): 1.30 / 1.85 kWh per km; 300 / 240 km range; 100 kW charger; 23:00-06:00 window;
90 % charging efficiency; CNG 0.45 / 0.65 kg per km; 615,000 / 800,000 EUR per bus; 365 days; 2025 Spanish annual electricity factor.

Evidence tags used throughout: **V** verified source, **D** derived from source data, **P** proxy, **A** assumption.

**Outputs** (folder `pipeline/analysis/handoff/`): `lines_core.csv`, `duties.csv`, `duty_trips.csv`, `route_shapes.geojson`, `fleet_baseline.csv`, `fleet_history.csv`, `params.json`,
plus the full working table `nb1_lines_full.csv`, `nb1_exceptions.csv`, `nb1_action_items.csv`, `nb1_fleet_by_model.csv`.
""")

md(r"""
## 0. Settings: every city-specific input and assumption lives here
The first code cell finds the data folder (`BASE`): on Google Colab it mounts Drive and uses `MyDrive/Datathon/pipeline`; elsewhere it walks up
from the current folder to the folder named `pipeline`. Everything else is a setting. To run the same code for another city, change this cell only.
The cell saves the settings to `analysis/handoff/params.json`.
""")

code(r"""
# ---- 0a. locate the data folder ----------------------------------------------------
import os, sys, json
from pathlib import Path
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
HANDOFF.mkdir(parents=True, exist_ok=True)
print("BASE found:", "Google Drive" if ON_COLAB else "local folder", "->", BASE.name)
print("subfolders:", sorted(p.name for p in BASE.iterdir() if p.is_dir()))

# ---- 0b. city and reference day ---------------------------------------------------------
CITY, OPERATOR = "Madrid", "EMT Madrid"
GTFS_DATE   = "20261118"     # Wed 18 Nov 2026: regular working Wednesday inside the feed validity (evidence/tables/reference_day.md)
SUPPLY_DATE = "2026-09-30"   # Wed 30 Sep 2026: latest published regular winter Wednesday of the supply data (P stand-in, documented)
SUPPLY_DATE_RULE = ("latest date in the supply file with the same weekday as GTFS_DATE and, in EMT's operation calendar, "
                    "day type LA, season IV and no 'BBB' flag")
BASELINE_DATE = "2025-12-31"           # fleet baseline used by File 1 and File 4
HISTORY_YEARS = list(range(2020, 2026))  # year-ends for the zero-emission history (S0 pace)

# ---- 0c. raw files: local copy under evidence/data_raw -> public URL used only if the copy is missing --
RAW_FILES = {
    "gtfs":      ("emt_gtfs/transitemt.zip", "https://servicios.emtmadrid.es:8443/gtfs/transitemt.zip"),
    "supply":    ("emt_supply/2026busoferta.zip", "https://datos.emtmadrid.es/dataset/03c64a21-3ee8-461a-9f9a-cb4c727a41be/resource/678433fc-174c-4575-a5f0-d16852994624/download/2026busoferta.zip"),
    "fleet":     ("fleet/vehicles.csv", "https://datos.emtmadrid.es/dataset/071db69e-5e59-4ceb-a6da-92d895f56b62/resource/48d59bf3-93a8-48b7-96bd-cf78cc7c902b/download/vehicles.csv"),
    "ridership": ("emt_ridership/2026demdialineafranjaanual.csv", "https://datos.emtmadrid.es/dataset/29b27217-429f-44a0-a90a-2db7f13529b6/resource/07622d4b-6c64-43ea-a398-69134d6128bc/download/2026demdialineafranjaanual.csv"),
    "calendar":  ("emt_calendar/calendar.csv", "https://datos.emtmadrid.es/dataset/405a6ed0-9464-4d04-9edb-939031717b20/resource/b8cceab8-9173-4eec-8431-21f5e9e25834/download/calendar.csv"),
    "lines":     ("emt_lines/linesemt.csv", "https://datos.emtmadrid.es/dataset/5dd43938-23ee-4076-8246-32b86019136f/resource/0a2e9620-ba0a-4109-b8f3-7400bea97124/download/linesemt.csv"),
    "ree":       ("ree/ree_2025_emisiones_nacional_year.json", "https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year"),
}
# research tables built at Gate A (team evidence tables, not downloadable)
RESEARCH_FILES = {
    "emission_factors": "emission_factors.csv",
    "articulated_lines": "articulated_lines.csv",
    "ze_lines": "ze_lines_2025.csv",
    "fleet_published": "fleet_published_totals.csv",
}

# ---- 0d. fixed brief parameters (mandatory outputs use only these) -------------------------
BUS_TYPES = {
    "std12": {"bus_type": "Standard",    "name": "Irizar ieBus 12 m",          "kwh_per_km": 1.30, "range_km": 300,
              "price_eur": 615_000, "cng_kg_per_km": 0.45},
    "art18": {"bus_type": "Articulated", "name": "Solaris Urbino 18 electric", "kwh_per_km": 1.85, "range_km": 240,
              "price_eur": 800_000, "cng_kg_per_km": 0.65},
}
TYPE_KEY = {b["bus_type"]: k for k, b in BUS_TYPES.items()}       # "Standard" -> "std12"
CHARGER_KW, CHARGE_HOURS, GRID_EFF = 100, 7, 0.90     # brief: 100 kW charger, 23:00-06:00, 90 %
CHARGE_WINDOW = ("23:00", "06:00")
SERVICE_DAYS_PER_YEAR = 365                           # brief: 365 equivalent service days

# ---- 0e. CO2 factors ----------------------------------------------------------------------
ELEC_TCO2_PER_MWH = None   # None = read the REE 2025 annual national factor (series 'tCO2 eq./MWh') from the REE file / API
CNG_KGCO2_PER_KG  = None   # None = read the MITECO factor from evidence/tables/emission_factors.csv (row marked 'recommended')
CNG_FACTOR_ROW    = "cng_bus_ttw_co2e_per_kg (recommended for mandatory outputs)"

# ---- 0f. published EMT figures used only for reconciliation (V) ------------------------------
PUBLISHED = {
    "annual_km_2025": 101_903_622.714, "lines_2025": 228, "fleet_2025_12_31": 2210, "passengers_2025": 512_085_714,
    "source": "EMT Carta de Servicios Transporte en Autobus Urbano 2026, printed page 3 (data_raw/emt_published_figures/CS_TransporteUrbano_2026.pdf)",
    "url": "https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/CS_TransporteUrbano_2026.pdf",
}

# ---- 0g. cleaning thresholds (from the team notebook) -----------------------------------------
MADRID_BBOX = (40.25, 40.60, -3.95, -3.45)   # lat_min, lat_max, lon_min, lon_max
DIST_MISMATCH_PCT = 5      # flag shapes where GTFS distance and real geometry differ by > 5 %
PEAK_GAP_PCT = 30          # flag lines where timetable peak and official peak differ by > 30 %
TEMPORARY_LINE_GROUPS = ["171"]   # grpLin of temporary services in linesemt.csv (P: our reading of names and dates)

# ---- 0h. brief rule: keep every active line ---------------------------------------------------
EXCLUDE_NO_OFFICIAL_PEAK = False  # the brief says keep lines without a supply record and proxy their peak buses
NO_SUPPLY_PEAK_PROXY = "timetable peak from GTFS blocks (most blocks in service at the same moment)"

# ---- 0i. assumptions introduced in this notebook (A / P, see gates/assumptions/nb1-lines.csv) ---
ARTICULATED_RULE = {
    "evidence_excluded_if_reliability": ["not_current"],
    "evidence_excluded_if_note_contains": ["Predominant type stays Standard", "Do not treat as predominantly articulated"],
    "capacity": "floor(articulated buses on BASELINE_DATE x sum of line peak buses / fleet total on BASELINE_DATE)",
    "fallback_ranking": "passengers per peak bus on SUPPLY_DATE (trips per hour if ridership is missing)",
    "eligible_line_types": ["day"],      # temporary, night, university and airport lines keep Standard
}
OPPORTUNITY_RULE = {   # for lines above range on the average screen
    "charger_kw": 360,                    # A: EMT already buys 360 kW chargers (Carabanchel, 2024 press note); terminal use is our assumption
    "max_topup_minutes_per_arrival": 5,   # A: longest charging stop we accept at each terminal arrival
    "sweep_kw": [150, 360, 600],
    "sweep_minutes": [3, 5, 8],
    "layover_min_minutes": 5,    # used only to measure scheduled layovers in the feed (printed as evidence)
    "layover_max_minutes": 60,
    "docking_minutes": 2,
    "rule": ("Opportunity if the daily battery shortfall per bus, spread over the bus's terminal arrivals (trips_day / peak_buses), "
             "needs at most max_topup_minutes_per_arrival of charging at charger_kw x 0.90; otherwise Not_feasible"),
}

PARAMS = {k: v for k, v in dict(
    CITY=CITY, OPERATOR=OPERATOR, GTFS_DATE=GTFS_DATE, SUPPLY_DATE=SUPPLY_DATE, SUPPLY_DATE_RULE=SUPPLY_DATE_RULE,
    BASELINE_DATE=BASELINE_DATE, HISTORY_YEARS=HISTORY_YEARS, RAW_FILES=RAW_FILES, RESEARCH_FILES=RESEARCH_FILES,
    BUS_TYPES=BUS_TYPES, CHARGER_KW=CHARGER_KW, CHARGE_HOURS=CHARGE_HOURS, CHARGE_WINDOW=CHARGE_WINDOW, GRID_EFF=GRID_EFF,
    SERVICE_DAYS_PER_YEAR=SERVICE_DAYS_PER_YEAR, ELEC_TCO2_PER_MWH=ELEC_TCO2_PER_MWH, CNG_KGCO2_PER_KG=CNG_KGCO2_PER_KG,
    CNG_FACTOR_ROW=CNG_FACTOR_ROW, PUBLISHED=PUBLISHED, MADRID_BBOX=MADRID_BBOX, DIST_MISMATCH_PCT=DIST_MISMATCH_PCT,
    PEAK_GAP_PCT=PEAK_GAP_PCT, TEMPORARY_LINE_GROUPS=TEMPORARY_LINE_GROUPS, EXCLUDE_NO_OFFICIAL_PEAK=EXCLUDE_NO_OFFICIAL_PEAK,
    NO_SUPPLY_PEAK_PROXY=NO_SUPPLY_PEAK_PROXY, ARTICULATED_RULE=ARTICULATED_RULE, OPPORTUNITY_RULE=OPPORTUNITY_RULE).items()}
with open(HANDOFF / "params.json", "w", encoding="utf-8") as fh:
    json.dump(PARAMS, fh, indent=1, ensure_ascii=False)
print("settings saved -> analysis/handoff/params.json |", len(PARAMS), "entries")
print(f"{CITY} ({OPERATOR}) | timetable date {GTFS_DATE} | supply date {SUPPLY_DATE} | fleet baseline {BASELINE_DATE}")
""")

md(r"""
## 1. Get the data
Each raw file is read from `BASE/evidence/data_raw` (the frozen copy downloaded at Gate A, listed with sha256 in `evidence/data_raw/SOURCES.csv`).
Only if that copy is missing is it downloaded from its public URL. The cell prints which path was used.
Warning: the EMT feed rolls forward; a fresh download after 18 Nov 2026 will not contain the reference date.
""")

code(r"""
import zipfile, io, warnings, requests
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
pd.set_option("display.width", 200, "display.max_columns", 60)
UA = {"User-Agent": "Mozilla/5.0 (IE datathon research notebook)"}
print("pandas", pd.__version__, "| numpy", np.__version__)

def download(url, dest):
    try:
        r = requests.get(url, headers=UA, timeout=180)
        r.raise_for_status()
        if len(r.content) < 1000: raise ValueError(f"file too small ({len(r.content)} bytes)")
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        open(dest, "wb").write(r.content); print(f"  downloaded {Path(dest).name} ({len(r.content)/1e6:.1f} MB)"); return dest
    except Exception as e:
        print(f"  download failed: {url[:80]}... -> {e}"); return None

def get_raw(name):
    rel, url = RAW_FILES[name]
    p = RAW / rel
    if p.exists():
        print(f"{name:10s}: local copy  data_raw/{rel}  ({p.stat().st_size/1e6:.1f} MB)")
        return p
    print(f"{name:10s}: not in data_raw, downloading from {url[:70]}...")
    got = download(url, p)
    return Path(got) if got else None

paths = {k: get_raw(k) for k in RAW_FILES}
assert all(paths[k] for k in ("gtfs", "fleet", "supply")), f"missing inputs: {paths}"

exceptions, actions = [], []
def log(table, key, issue, action):
    exceptions.append({"table": table, "key": str(key), "issue": issue, "action": action})
def ask(topic, finding, explanations, proposed):
    actions.append({"topic": topic, "finding": finding,
                    "possible_explanations": explanations, "proposed_action_needs_your_OK": proposed})

def read_csv(src, **kw):
    df = pd.read_csv(src, dtype=str, keep_default_na=False, **kw)
    df.columns = df.columns.str.strip().str.replace("﻿", "")
    return df.apply(lambda c: c.str.strip())

z = zipfile.ZipFile(paths["gtfs"])
g = {n.split("/")[-1][:-4]: read_csv(z.open(n), encoding="utf-8-sig") for n in z.namelist() if n.endswith(".txt")}
for n, df in g.items(): print(f"GTFS {n:15s} {len(df):>10,} rows  {list(df.columns)}")
""")

# 2. cleaning (kept as is)
md(O[5])
code(O[6])

# 3. reference day
md(O[7])
code(O[8])

md(r"""
### 3b. Reference day: both dates and why (applies `evidence/tables/reference_day.md`)
No published date has both the timetable and the bus-supply data: the feed starts on 14 Nov 2026 and the supply file ends on 30 Sep 2026.
The brief allows "the closest equivalent weekday" for `peak_buses` when the reference date is not yet published, if it is documented.
This cell prints both dates, the EMT operation-calendar entries for them, and the checks from the Gate A research.
""")
code(r'''
calE = read_csv(paths["calendar"]).set_index("Fecha")      # keep_default_na=False keeps the day type "NA"
gd = pd.Timestamp(GTFS_DATE)
print(f"Timetable reference date (File 2 daily_km, File 1 reference_date): {gd:%A %d %b %Y}  [D]")
print(f"Bus-supply date (File 2 peak_buses):                              {pd.Timestamp(SUPPLY_DATE):%A %d %b %Y}  [P stand-in]")
print(f"feed validity in calendar.txt: {cal.start_date.min()} -> {cal.end_date.max()}")
print("\nEMT operation calendar (TipoDiaEs = day type, TemporadaTG = season, Clima 'BBB' = undocumented flag):")
print(calE.loc[[gd.strftime("%Y-%m-%d"), SUPPLY_DATE], ["TipoDiaEs", "TemporadaTG", "DiaSemana", "Clima"]].to_string())
print("""
Justification (research/reference_day.md, Gate A):
 - 18 Nov 2026 is a regular working Wednesday inside the feed validity, outside public and school holidays
   (city labour calendar 2013-2027; school calendar ORDEN 2034/2026, BOCM 4 Jun 2026), no strike known on 14 Nov 2026.
   It is the first Wednesday in the feed, so the closest to the latest supply date. All regular Tue/Wed give the same timetable.
 - EMT publishes supply one month in arrears; the latest file ends 30 Sep 2026. 30 Sep is the closest published regular
   winter-timetable (season IV) Wednesday. In 2025 the same late-Sep vs mid-Nov comparison differed by 0.07 % in total peak buses.
 - Known standing disruption on both dates: Metro line 10 closure, replaced by EMT line S10 (disclosed; S10 kept in the line set).""")
''')

# 4. distances (kept)
md(O[9])
code(
    patched(
        O[10],
        (
            'day.loc[m, "shape_id"].map(shape_geo_km);',
            'day.loc[m, "shape_id"].map(shape_geo_km).astype(float);  # astype: pandas 3 fix',
        ),
    )
)

# 5. duties and supply
md(O[11])
c12 = patched(
    O[12],
    ('sp = paths["supply"]\n', 'sp = str(paths["supply"])\n'),
    (
        'if SUPPLY_DATE == "auto":\n'
        '    gd = pd.Timestamp(GTFS_DATE).strftime("%Y-%m-%d")\n'
        "    if gd in set(sup.FechaSer):\n"
        "        SUPPLY_DATE = gd\n"
        "    else:\n"
        "        dts = pd.to_datetime(pd.Series(sup.FechaSer.unique()))\n"
        "        ok = dts[(dts.dt.dayofweek == pd.Timestamp(GTFS_DATE).dayofweek) & ~dts.dt.month.isin([7, 8])]\n"
        '        SUPPLY_DATE = ok.max().strftime("%Y-%m-%d")\n'
        '    print("SUPPLY_DATE ->", SUPPLY_DATE, "(same day as GTFS)" if SUPPLY_DATE == gd else "(GTFS date not covered by supply file)")\n',
        "# check the chosen SUPPLY_DATE against the rule in Settings (EMT calendar test added at Gate A)\n"
        'gd = pd.Timestamp(GTFS_DATE).strftime("%Y-%m-%d")\n'
        "if gd in set(sup.FechaSer):\n"
        '    print("supply file covers the timetable date itself:", gd, "-> consider SUPPLY_DATE = GTFS date")\n'
        "cand = [d for d in sorted(sup.FechaSer.unique()) if pd.Timestamp(d).dayofweek == pd.Timestamp(GTFS_DATE).dayofweek\n"
        '        and d in calE.index and calE.loc[d, "TipoDiaEs"] == "LA" and calE.loc[d, "TemporadaTG"] == "IV" and calE.loc[d, "Clima"] != "BBB"]\n'
        'print("dates passing the rule (last 4):", cand[-4:])\n'
        'print("rule picks", cand[-1], "| setting", SUPPLY_DATE, "->", "PASS" if cand[-1] == SUPPLY_DATE else "CHECK: rule and setting differ")\n'
        'if cand[-1] != SUPPLY_DATE: log("supply", SUPPLY_DATE, f"rule picks {cand[-1]}", "kept the setting; review")\n',
    ),
)
code(c12)

# 6. electricity + CNG factor
md(r"""
## 6. CO2 factors
**Electricity (mandatory):** the 2025 Spanish annual-average generation factor from Red Eléctrica (REE), series `tCO2 eq./MWh`, national boundary,
production-based, held constant. Read from the frozen REE API response in `evidence/data_raw/ree/`; the API is called only if the file is missing.
**CNG (mandatory):** the latest MITECO factor for CNG buses, in kg CO2e per kg of gas, read from the Gate A evidence table.
If the CNG factor is missing the notebook stops; it never assumes one.
""")
code(r"""
ELEC_FACTOR, ELEC_TAG = ELEC_TCO2_PER_MWH, "V (set manually)"
if ELEC_FACTOR is None:
    try:
        j = json.load(open(paths["ree"], encoding="utf-8")) if paths["ree"] else requests.get(RAW_FILES["ree"][1], headers=UA, timeout=60).json()
        items = j.get("included", [])
        print("REE series in the response:", [it.get("type") or it["attributes"].get("title") for it in items])
        it = next(it for it in items if "MWh" in str(it.get("type", "")) + str(it["attributes"].get("title", "")))
        val = it["attributes"]["values"][0]
        ELEC_FACTOR = float(val["value"])
        ELEC_TAG = f"V (REE 'tCO2 eq./MWh', national, year starting {val['datetime'][:10]})"
        tot = next(x for x in items if x.get("type") == "Total tCO2 eq.")["attributes"]["values"][0]["value"]
        print(f"REE total 2025 emissions of generation: {tot:,.0f} t CO2e")
    except Exception as e:
        print("REE file/API failed:", e)
assert ELEC_FACTOR is not None and np.isfinite(ELEC_FACTOR), "no electricity factor"
print(f"electricity factor: {ELEC_FACTOR:.6f} t CO2e/MWh = {ELEC_FACTOR*1000:.1f} g/kWh  [{ELEC_TAG}]")
print("  source:", RAW_FILES["ree"][1])

ef = pd.read_csv(RESEARCH / RESEARCH_FILES["emission_factors"], dtype=str)
if CNG_KGCO2_PER_KG is None:
    row = ef[ef.factor == CNG_FACTOR_ROW]
    assert len(row) == 1, "CNG factor missing in research/emission_factors.csv -> STOP: do not assume a factor"
    row = row.iloc[0]
    CNG_KGCO2_PER_KG = float(row.value)
    CNG_TAG = f"{row['class']} (MITECO {row.year}, {row.unit}, {row.boundary.split('.')[0]})"
    print(f"\nCNG factor: {CNG_KGCO2_PER_KG} kg CO2e per kg CNG  [{CNG_TAG}]")
    print("  source:", row.source_url)
    print("  table reference:", row.quote, "| published:", row.published_date, "| accessed:", row.accessed_date)
else:
    CNG_TAG = "V (set manually)"
assert CNG_KGCO2_PER_KG and CNG_KGCO2_PER_KG > 0, "STOP: CNG factor missing"
for k, b in BUS_TYPES.items():
    print(f"  {b['bus_type']:12s} CNG {b['cng_kg_per_km']} kg/km x {CNG_KGCO2_PER_KG} = {b['cng_kg_per_km']*CNG_KGCO2_PER_KG:.4f} kg CO2e/km | "
          f"BEV {b['kwh_per_km']} kWh/km / {GRID_EFF} x {ELEC_FACTOR:.5f} = {b['kwh_per_km']/GRID_EFF*ELEC_FACTOR:.4f} kg CO2e/km")
print("\nother factors in the evidence table (not used in mandatory outputs):")
print(ef[["factor", "value", "unit", "class"]].iloc[1:6].to_string(index=False))
""")

# 7. line table
md(r"""
## 7. Build the line table
Every line with at least one trip on the reference date is kept (brief, File 2). Peak buses come from the official supply file: the maximum over
the hour bands of `SUPPLY_DATE`, never the sum (**V**). A line with no supply record keeps its row; its peak is the timetable peak from the
GTFS blocks (**P**), and it is listed. Line types: the team's naming rule, plus `temporary` for EMT line group 171 (**P**).
The two bus-type columns (`std12_*`, `art18_*`) are kept from the team notebook as supplementary comparisons.
""")
c16 = patched(
    O[16],
    (
        'L["line_type"] = np.select([n.str.match(r"^N\\d|^NC\\d"), n.isin(list("AFGHU")), n == "203",\n'
        '                            n.str.match(r"^SE|^SC|^S\\d")], ["night", "university", "airport", "special"], "day")\n',
        'L["line_type"] = np.select([n.str.match(r"^N\\d|^NC\\d"), n.isin(list("AFGHU")), n == "203",\n'
        '                            n.str.match(r"^SE|^SC|^S\\d")], ["night", "university", "airport", "special"], "day")\n'
        "# EMT line group (grpLin) from the lines file: group 171 = temporary services (P)\n"
        'lf = read_csv(paths["lines"]).sort_values("dateIni").drop_duplicates("line", keep="last").set_index("line")\n'
        'L["grp_lin"] = L.index.map(lf.grpLin)\n'
        'L.loc[L.grp_lin.isin(TEMPORARY_LINE_GROUPS), "line_type"] = "temporary"\n'
        'print("line types:", L.line_type.value_counts().to_dict(), "| lines without an EMT group:", int(L.grp_lin.isna().sum()))\n',
    ),
    (
        'f"V official supply {SUPPLY_DATE}", f"D GTFS blocks {GTFS_DATE}")',
        'f"V official supply, max over hour bands {SUPPLY_DATE}", f"P timetable peak from GTFS blocks {GTFS_DATE} (no supply record)")',
    ),
    (
        '    print(f"excluded {len(drop)} lines without official peak: {drop.route_short_name.tolist()}")\n',
        '    print(f"excluded {len(drop)} lines without official peak: {drop.route_short_name.tolist()}")\n'
        "else:\n"
        "    keep = L[L.flag_no_official_peak]\n"
        "    for rid, r in keep.iterrows():\n"
        '        log("lines", f"{rid} ({r.route_short_name})", f"no supply record on {SUPPLY_DATE}", "KEPT; peak_buses = timetable peak (P)")\n'
        '    print(f"lines kept without a supply record ({len(keep)}), peak_buses from the timetable peak (P):")\n'
        '    print(keep[["route_short_name", "route_long_name", "trips_day", "daily_service_km", "peak_buses_timetable"]].to_string())\n',
    ),
)
code(c16)

# ---------------------------------------------------------------------------------
md(r"""
## 8. Ridership by line (T4)
The EMT ridership file gives passengers **per line, per day and per hour band** (no stop, no direction, no vehicle). So a per-line daily total
is supported directly. We use the same date as the supply data (`SUPPLY_DATE`), because the reference date itself is not yet published.
These are boardings per line (a transfer counts once on each line). Class **D**. Lines missing from the file keep an empty value.
""")
code(r"""
rid = pd.read_csv(paths["ridership"], sep=";", dtype={"Fecha": str, "Linea": str, "Franja": str})
rid.columns = rid.columns.str.strip()
rid["Linea"] = rid.Linea.str.strip()
print("ridership file:", rid.shape, "| dates", rid.Fecha.min(), "->", rid.Fecha.max(), "| bands", rid.Franja.nunique())
rday = rid[rid.Fecha.str[:10] == SUPPLY_DATE]
pax = rday.groupby("Linea").TotalViajeros.sum()
L["daily_passengers"] = pd.Series(L.index.map(pax), index=L.index, dtype="float64").round(0).astype("Int64")
cov = L.daily_passengers.notna()
print(f"passengers on {SUPPLY_DATE}: {int(pax.sum()):,} on {len(pax)} lines in the file")
print(f"coverage of the reference-day lines: {cov.sum()} of {len(L)} ({cov.mean():.1%}); "
      f"passengers on matched lines {int(L.daily_passengers.sum()):,} ({L.daily_passengers.sum()/pax.sum():.1%} of the file total)")
print("lines without ridership:", L.loc[~cov, "route_short_name"].tolist())
print("ridership lines not active on the reference day:", sorted(set(pax.index) - set(L.index)))
for rid_, r in L[~cov].iterrows(): log("ridership", f"{rid_} ({r.route_short_name})", f"no ridership on {SUPPLY_DATE}", "left empty")
L["pax_per_peak_bus"] = L.daily_passengers / L.peak_buses_used
print("\nbusiest lines by passengers per peak bus (all line types):")
print(L.sort_values("pax_per_peak_bus", ascending=False)[["route_short_name", "line_type", "daily_passengers", "peak_buses_used", "pax_per_peak_bus"]].head(10).round(0).to_string())
""")

md(r"""
## 9. Fleet baseline on 31 Dec 2025 (T5)
A bus is in the baseline if one of its fleet-history rows has `dateIni <= 2025-12-31 < dateEnd`. One count per `vehicleId`.
Technology and size are decoded with the portal's data dictionary (fuelType EL, H, GN; typeCapacity 01, 02). A vehicle listed with two fuel
codes at the same time (the five plug-in CNG hybrids of 2012, coded both EL and GN until 2023) counts as `other`, not zero-emission.
Age = years from the vehicle's first entry in the register (same id, make and model) to the baseline date. File 1 and File 4 both use this table.
""")
code(r"""
v = read_csv(paths["fleet"])
raw = len(v)
v = v.drop_duplicates(); log("vehicles", "-", f"{raw-len(v)} exact duplicate rows", "dropped")
print(f"fleet rows {raw:,} -> {len(v):,} after dropping exact duplicates | vehicle ids {v.vehicleId.nunique():,}")
v["start"] = pd.to_datetime(v.dateIni.str[:10], errors="coerce")
v["end"] = pd.to_datetime(v.dateEnd.str[:10].str.replace("9999-12-31", "2262-04-01"), errors="coerce")
v["capacity"] = pd.to_numeric(v.capacity, errors="coerce")
TECH = {"EL": "battery-electric", "H": "hydrogen", "GN": "CNG"}          # GB diesel, DE diesel-electric, ET ethanol -> other
SIZE = {"01": "standard", "02": "articulated"}                          # 03 midibus, 04 microbus, 05 tourist, 06 minibus -> other
entry = v.groupby(["vehicleId", "trade", "model"]).start.min()

def stock(d):
    d = pd.Timestamp(d)
    a = v[(v.start <= d) & (v.end > d)]
    s = a.groupby("vehicleId").agg(fuels=("fuelType", lambda x: "|".join(sorted(set(x)))),
                                   caps=("typeCapacity", lambda x: "|".join(sorted(set(x)))),
                                   trade=("trade", "first"), model=("model", "first"), capacity=("capacity", "max"))
    s["technology"] = s.fuels.map(TECH).fillna("other")
    s["size"] = s.caps.map(SIZE).fillna("other")
    s["entry"] = [entry.get((i, t, m)) for i, t, m in zip(s.index, s.trade, s.model)]
    s["age_years"] = (d - pd.to_datetime(s.entry)).dt.days / 365.25
    return s

s25 = stock(BASELINE_DATE)
s25["age_band"] = pd.cut(s25.age_years, [-0.01, 4.999, 9.999, 14.999, 100], labels=["age_0_4", "age_5_9", "age_10_14", "age_15_plus"])
FBL = (s25.groupby(["technology", "size"]).agg(n_buses=("age_years", "size"), mean_age_years=("age_years", "mean"),
                                               max_age_years=("age_years", "max")).reset_index())
bands = s25.groupby(["technology", "size", "age_band"], observed=False).size().unstack(fill_value=0).reset_index()
FBL = FBL.merge(bands, on=["technology", "size"], how="left")
FBL.insert(0, "as_of_date", BASELINE_DATE)
FBL["zero_emission"] = FBL.technology.isin(["battery-electric", "hydrogen"])
FBL["class"] = "D"
FBL["source"] = "EMT open data, fleet history (data_raw/fleet/vehicles.csv), rule dateIni <= date < dateEnd"
FBL = FBL[FBL.n_buses > 0].round({"mean_age_years": 2, "max_age_years": 2}).reset_index(drop=True)
print(f"FLEET BASELINE {BASELINE_DATE}: {len(s25):,} buses | zero-emission {int(FBL.loc[FBL.zero_emission,'n_buses'].sum())} "
      f"({FBL.loc[FBL.zero_emission,'n_buses'].sum()/len(s25):.1%})")
print(pd.crosstab(s25.technology, s25["size"], margins=True, margins_name="total").to_string())
print("\nbaseline table (analysis/handoff/fleet_baseline.csv):")
print(FBL.drop(columns=["source"]).to_string(index=False))
print("\nage profile by technology (buses):")
print(pd.crosstab(s25.technology, s25.age_band, margins=True, margins_name="total").to_string())
print("\nentry year of the buses in the baseline:")
print(pd.crosstab(pd.to_datetime(s25.entry).dt.year, s25.technology).T.to_string())
FB = (s25.reset_index().groupby(["trade", "model", "technology", "size"]).agg(units_end_2025=("vehicleId", "size"),
      capacity=("capacity", "median"), mean_age_years=("age_years", "mean")).reset_index().sort_values("units_end_2025", ascending=False))
print("\nbaseline by make and model (top 10):"); print(FB.head(10).round(1).to_string(index=False))
""")

md(r"""
### 9b. Reconcile the baseline with EMT's published totals
The published figures come from `evidence/tables/fleet_published_totals.csv` (each with source and quote). Differences are printed with the reason
recorded by the Gate A research.
""")
code(r"""
pub = pd.read_csv(RESEARCH / RESEARCH_FILES["fleet_published"], dtype=str)
ours = {"total_buses": len(s25), "electric": int((s25.technology == "battery-electric").sum()),
        "hydrogen": int((s25.technology == "hydrogen").sum()), "cng": int((s25.technology == "CNG").sum())}
print("our baseline:", ours)
rows = []
for _, r in pub[pub.as_of_date == BASELINE_DATE].iterrows():
    for k in ["total_buses", "electric", "hydrogen", "cng"]:
        if str(r[k]).strip() not in ("", "nan"):
            rows.append({"source": r.source_name[:60], "class": r["class"], "field": k, "published": int(float(r[k])),
                         "ours": ours[k], "diff_ours_minus_published": ours[k] - int(float(r[k]))})
REC = pd.DataFrame(rows)
print(REC.to_string(index=False))
print("\nlikely reasons (from the Gate A research notes):")
for _, r in pub[pub.as_of_date == BASELINE_DATE].iterrows():
    print(f" - {r.source_name[:55]}: {str(r.notes)[:260]}")
print("\nreading: the register count (2,210) equals the Carta de Servicios figure exactly; the accounts note counts buses owned (+29);"
      " the web page's 2,150 is the count after 60 CNG retirements in Jan-Mar 2026.")
""")

md(r"""
## 10. Fleet history 2020-2025 and the unadjusted S0 pace (T6)
Zero-emission stock = battery-electric + hydrogen buses active at each year-end, same rule as the baseline.
Unadjusted S0 pace = (ZE stock end-2025 - ZE stock end-2020) / 5. The adjusted pace is built in NB2.
""")
code(r"""
hist = []
for y in HISTORY_YEARS:
    s = stock(f"{y}-12-31")
    t = s.technology.value_counts()
    hist.append({"year": y, "as_of_date": f"{y}-12-31", "fleet_total": len(s), "n_bev": int(t.get("battery-electric", 0)),
                 "n_h2": int(t.get("hydrogen", 0)), "n_cng": int(t.get("CNG", 0)), "n_other": int(t.get("other", 0)),
                 "n_two_fuel_ids": int(s.fuels.str.contains("|", regex=False).sum()),
                 "n_articulated": int((s["size"] == "articulated").sum())})
FH = pd.DataFrame(hist)
FH["ze_total"] = FH.n_bev + FH.n_h2
FH["ze_share_pct"] = (FH.ze_total / FH.fleet_total * 100).round(2)
FH["ze_net_added"] = FH.ze_total.diff()
FH["class"] = "D"
print(FH.to_string(index=False))
ze20 = int(FH.loc[FH.year == HISTORY_YEARS[0], "ze_total"].iloc[0]); ze25 = int(FH.loc[FH.year == HISTORY_YEARS[-1], "ze_total"].iloc[0])
n_years = HISTORY_YEARS[-1] - HISTORY_YEARS[0]
S0_PACE_UNADJ = (ze25 - ze20) / n_years
hyb20 = int(FH.loc[FH.year == HISTORY_YEARS[0], "n_two_fuel_ids"].iloc[0])
print(f"\nS0 unadjusted pace = (ZE end-{HISTORY_YEARS[-1]} {ze25} - ZE end-{HISTORY_YEARS[0]} {ze20}) / {n_years} = {S0_PACE_UNADJ:.1f} buses per year  [D]")
print(f"alternative if the {hyb20} plug-in CNG hybrids (coded EL and GN) were counted as zero-emission in 2020: "
      f"({ze25} - {ze20 + hyb20}) / {n_years} = {(ze25 - ze20 - hyb20)/n_years:.1f} per year")
print(f"for comparison, the team notebook rule (one row per vehicleId+dateIni) gave 76.2; research/s0_pace_options.csv uses 76")
print(f"active fleet on {SUPPLY_DATE} (supply date): {len(stock(SUPPLY_DATE)):,} buses, "
      f"articulated {int((stock(SUPPLY_DATE)['size']=='articulated').sum())}")
""")

md(r"""
## 11. Zero-emission lines at the baseline
Lines that EMT names as fully zero-emission on 31 Dec 2025 (`evidence/tables/ze_lines_2025.csv`: 45 battery-electric lines from EMT/City press notes,
plus line 145 on hydrogen). Joined on the feed's `route_id`. Only these lines may later get electrification year 2025 in File 2.
""")
code(r"""
zl = pd.read_csv(RESEARCH / RESEARCH_FILES["ze_lines"], dtype=str)
zl["route_id"] = zl.route_id.str.strip()
L["ze_at_baseline"] = L.index.isin(zl.route_id)
L["ze_technology"] = L.index.map(zl.set_index("route_id").technology)
print(f"ZE lines in the research table: {len(zl)} | matched to reference-day lines: {int(L.ze_at_baseline.sum())}")
print("not matched:", zl.loc[~zl.route_id.isin(L.index), ["line_id", "route_id"]].values.tolist())
print("class counts in the table:", zl["class"].value_counts().to_dict(), "| technology:", zl.technology.value_counts().to_dict())
""")

md(r"""
## 12. Bus size per line (M4)
Rule (team decision): lines with current evidence of articulated buses are `Articulated` (evidenced). The rest of the articulated stock is
then given to the busiest day lines (passengers per peak bus), tagged **P**, until the articulated peak buses reach the stock that can be in service.

- **Stock that can be in service:** articulated buses on 31 Dec 2025 x (sum of line peak buses / fleet total). The ratio keeps the same reserve
  share as the whole fleet (A).
- **Rows not used as evidence:** part-time night use (N18, N19, N21), mixed operation started after the baseline (A), historic use (19), the
  temporary Metro L6 replacement and the fleet-level row.
- **Never articulated by proxy:** zero-emission lines (no articulated electric bus existed on 31 Dec 2025), night, university, airport and temporary lines.
""")
code(r"""
art = pd.read_csv(RESEARCH / RESEARCH_FILES["articulated_lines"], dtype=str).fillna("")
assert L.route_short_name.is_unique, "public line codes must be unique"
code2route = L.reset_index().set_index("route_short_name").route_id
art["active_line"] = art.line_id.isin(code2route.index)
pat = "|".join(ARTICULATED_RULE["evidence_excluded_if_note_contains"])
art["used"] = art.active_line & ~art.reliability.isin(ARTICULATED_RULE["evidence_excluded_if_reliability"]) & ~art.notes.str.contains(pat, regex=True)
print("articulated evidence rows and how they are used:")
print(art[["line_id", "class", "reliability", "date", "active_line", "used"]].to_string(index=False))
ev = art[art.used].groupby("line_id").agg(best=("class", lambda x: "V" if "V" in set(x) else "P"),
                                          srcs=("source_name", lambda x: " + ".join(s.split(":")[0] for s in x)))
L["bus_type"] = "Standard"
L["bus_type_evidence"] = "A: default Standard (predominant size; 2,068 of 2,210 baseline buses are standard 12 m)"
for code_, r in ev.iterrows():
    rid_ = code2route[code_]
    L.loc[rid_, "bus_type"] = "Articulated"
    L.loc[rid_, "bus_type_evidence"] = f"{r.best}: researched articulated line ({r.srcs})"
L.loc[L.ze_at_baseline, "bus_type_evidence"] = "D: zero-emission line at baseline; no articulated electric bus existed on 31 Dec 2025"

art_stock = int((s25["size"] == "articulated").sum())
peak_to_fleet = L.peak_buses_used.sum() / len(s25)
art_cap = int(np.floor(art_stock * peak_to_fleet))
ev_peak = int(L.loc[L.bus_type == "Articulated", "peak_buses_used"].sum())
print(f"\narticulated buses on {BASELINE_DATE}: {art_stock} (all CNG) | sum of line peaks / fleet = {L.peak_buses_used.sum()}/{len(s25)} = {peak_to_fleet:.3f}")
print(f"articulated peak buses that can be in service (cap): floor({art_stock} x {peak_to_fleet:.3f}) = {art_cap}")
print(f"evidenced articulated lines: {ev.index.tolist()} -> {ev_peak} peak buses | remainder {art_cap - ev_peak}")

remaining = art_cap - ev_peak
rank_col = "pax_per_peak_bus" if L.daily_passengers.notna().sum() > 0.9 * len(L) else "trips_per_hour"
L["trips_per_hour"] = L.trips_day / L.service_hours
elig = L[(L.bus_type == "Standard") & L.line_type.isin(ARTICULATED_RULE["eligible_line_types"]) & ~L.ze_at_baseline & L[rank_col].notna()]
elig = elig.sort_values(rank_col, ascending=False)
added = []
for rid_, r in elig.iterrows():
    if remaining <= 0: break
    if r.peak_buses_used <= remaining:
        L.loc[rid_, "bus_type"] = "Articulated"
        L.loc[rid_, "bus_type_evidence"] = f"P: demand proxy, rank {elig.index.get_loc(rid_)+1} by {rank_col.replace('_', ' ')} ({r[rank_col]:.0f})"
        remaining -= int(r.peak_buses_used); added.append(r.route_short_name)
print(f"proxy articulated lines (ranked by {rank_col}): {added} | articulated peak buses left unassigned: {remaining}")
print("top 8 candidates:"); print(elig[["route_short_name", "daily_passengers", "peak_buses_used", rank_col]].head(8).round(1).to_string())
art_peak = int(L.loc[L.bus_type == "Articulated", "peak_buses_used"].sum())
print(f"\nCHECK implied articulated peak buses <= articulated stock: {art_peak} <= {art_stock} -> {'PASS' if art_peak <= art_stock else 'FAIL'}")
print(f"CHECK implied articulated peak buses <= in-service cap:    {art_peak} <= {art_cap} -> {'PASS' if art_peak <= art_cap else 'FAIL'}")
print("bus_type counts:", L.bus_type.value_counts().to_dict(), "| evidence class:", L.bus_type_evidence.str[0].value_counts().to_dict())
print(L.loc[L.bus_type == "Articulated", ["route_short_name", "peak_buses_used", "daily_passengers", "bus_type_evidence"]].to_string())
""")

md(r"""
## 13. Vehicle duties as tables (M3) and terminal layovers
Each `block_id` is one bus's working day in the timetable (2,106 blocks on the reference date, none shared between lines).
`duty_trips` lists every trip in its duty; `duties` has one row per duty with its km and its first and last stop.
Duty km is passenger-service km only: the feed has no empty trips to and from the depot.
Layover = the gap between the arrival of one trip and the departure of the next trip in the same duty (used by the Opportunity rule).
""")
code(r"""
okt = day[~bad_t].copy()
okt["line_id"] = okt.route_id.map(routes.route_short_name)
i0 = std.groupby("trip_id").seq.idxmin(); i1 = std.groupby("trip_id").seq.idxmax()
first_stop = std.loc[i0].set_index("trip_id").stop_id; last_stop = std.loc[i1].set_index("trip_id").stop_id
stops_xy = g["stops"].set_index("stop_id")[["stop_lat", "stop_lon"]]
okt["first_stop"], okt["last_stop"] = okt.trip_id.map(first_stop), okt.trip_id.map(last_stop)
okt = okt.join(stops_xy.rename(columns={"stop_lat": "start_lat", "stop_lon": "start_lon"}), on="first_stop")
okt = okt.join(stops_xy.rename(columns={"stop_lat": "end_lat", "stop_lon": "end_lon"}), on="last_stop")
okt = okt.sort_values(["block_id", "start", "end"])

DT = okt.rename(columns={"block_id": "duty_id", "start": "dep_sec", "end": "arr_sec"})[
    ["duty_id", "trip_id", "line_id", "direction_id", "shape_id", "dep_sec", "arr_sec", "km"]].reset_index(drop=True)
DT["dep_sec"], DT["arr_sec"] = DT.dep_sec.astype(int), DT.arr_sec.astype(int)
first = okt.groupby("block_id").head(1).set_index("block_id"); last = okt.groupby("block_id").tail(1).set_index("block_id")
DU = okt.groupby("block_id").agg(line_id=("line_id", "first"), route_id=("route_id", "first"), n_trips=("trip_id", "size"),
                                 start_sec=("start", "min"), end_sec=("end", "max"), km=("km", "sum"))
DU = DU.join(first[["start_lat", "start_lon"]]).join(last[["end_lat", "end_lon"]])
DU = DU.reset_index().rename(columns={"block_id": "duty_id"})
DU["start_sec"], DU["end_sec"] = DU.start_sec.astype(int), DU.end_sec.astype(int)
print(f"duty_trips: {DT.shape} | duties: {DU.shape} | trips without stop coordinates: {int(okt.start_lat.isna().sum() + okt.end_lat.isna().sum())}")
print(f"duty km: mean {DU.km.mean():.1f}, median {DU.km.median():.1f}, max {DU.km.max():.1f} | trips per duty: median {DU.n_trips.median():.0f}")
print(f"CHECK sum of duty km = sum of trip km: {DU.km.sum():,.1f} vs {okt.km.sum():,.1f} -> {'PASS' if abs(DU.km.sum()-okt.km.sum()) < 1 else 'FAIL'}")

# layovers between consecutive trips of the same duty
okt["next_dep"] = okt.groupby("block_id").start.shift(-1)
okt["gap_min"] = (okt.next_dep - okt.end) / 60
o = OPPORTUNITY_RULE
use = okt.gap_min.between(o["layover_min_minutes"], o["layover_max_minutes"])
okt["usable_min"] = np.where(use, okt.gap_min - o["docking_minutes"], 0.0)
lay = okt.groupby("route_id").agg(layover_h=("usable_min", lambda x: x.sum() / 60), n_layovers=("usable_min", lambda x: int((x > 0).sum())))
L = L.join(lay)
print(f"gaps between trips: {okt.gap_min.notna().sum():,} | usable ({o['layover_min_minutes']}-{o['layover_max_minutes']} min): {int(use.sum()):,} "
      f"| median usable gap {okt.loc[use, 'gap_min'].median():.1f} min")
""")

md(r"""
## 14. Energy and charging strategy (M5), exactly per the brief
- `km_per_bus_day = daily_km / peak_buses`; `energy_kwh_bus_day = km_per_bus_day x 1.30` (Standard) or `x 1.85` (Articulated).
- `Depot` if `km_per_bus_day <= 300` (Standard) or `<= 240` (Articulated).
- Above range, one explicit rule (A): **Opportunity** if the daily battery shortfall per bus, spread over the bus's terminal arrivals
  (`trips_day / peak_buses`), needs **at most 5 minutes of charging per arrival at a 360 kW terminal charger** (90 % efficiency);
  otherwise **Not_feasible**.
- Why arrivals and not scheduled layovers: the EMT feed has no measurable terminal layover (the next trip of a block leaves seconds after the
  previous one arrives; recovery time sits inside the trip times). The cell prints this. So any terminal charging needs the recovery time
  already inside the trip times, or extra minutes in the timetable. This is a schedule cost, recorded as an assumption.
- The tables show how the lines fall at 150, 360 and 600 kW and at 3, 5 and 8 minutes per arrival.
""")
code(r'''
L["daily_km"] = L.daily_service_km
L["peak_buses"] = L.peak_buses_used.astype(int)
L["km_per_bus_day"] = L.daily_km / L.peak_buses
kwh = L.bus_type.map(lambda t: BUS_TYPES[TYPE_KEY[t]]["kwh_per_km"])
rng = L.bus_type.map(lambda t: BUS_TYPES[TYPE_KEY[t]]["range_km"])
L["range_km"] = rng
L["energy_kwh_bus_day"] = L.km_per_bus_day * kwh
within = L.km_per_bus_day <= rng
L["shortfall_kwh_bus"] = ((L.km_per_bus_day - rng).clip(lower=0) * kwh)
L["arrivals_per_bus"] = L.trips_day / L.peak_buses
L["layover_h_per_bus"] = L.layover_h.fillna(0) / L.peak_buses
print(f"scheduled layovers in the feed: median gap between consecutive trips of a block {okt.gap_min.median()*60:.0f} s; "
      f"gaps of {OPPORTUNITY_RULE['layover_min_minutes']}-{OPPORTUNITY_RULE['layover_max_minutes']} min: {int(use.sum())} of {okt.gap_min.notna().sum():,} "
      "-> no usable scheduled layover; the rule below uses terminal arrivals instead")

def topup_minutes(kw):
    """charging minutes needed at each terminal arrival to cover the daily shortfall of one bus"""
    return L.shortfall_kwh_bus / (L.arrivals_per_bus * kw * GRID_EFF) * 60

def strategy(kw, max_min):
    return np.where(within, "Depot", np.where(topup_minutes(kw) <= max_min, "Opportunity", "Not_feasible"))

o = OPPORTUNITY_RULE
L["topup_min_per_arrival"] = topup_minutes(o["charger_kw"]).where(~within)
L["charging_strategy"] = strategy(o["charger_kw"], o["max_topup_minutes_per_arrival"])
print("RULE:", o["rule"], f"| charger_kw = {o['charger_kw']}, max minutes per arrival = {o['max_topup_minutes_per_arrival']}")
print("charging_strategy:", L.charging_strategy.value_counts().to_dict())
print(pd.crosstab(L.bus_type, L.charging_strategy, margins=True).to_string())
above = L[~within].copy()
for kw in o["sweep_kw"]:
    above[f"min_at_{kw}kW"] = topup_minutes(kw)[~within]
print(f"\nlines above range on the average screen: {len(above)}")
print(above[["route_short_name", "line_type", "bus_type", "peak_buses", "km_per_bus_day", "range_km", "shortfall_kwh_bus",
             "arrivals_per_bus"] + [f"min_at_{kw}kW" for kw in o["sweep_kw"]] + ["charging_strategy"]]
      .sort_values("km_per_bus_day", ascending=False).round(1).to_string())
grid = pd.DataFrame({f"{kw} kW": {f"<= {m} min": int((pd.Series(strategy(kw, m), index=L.index)[~within] == "Opportunity").sum())
                                  for m in o["sweep_minutes"]} for kw in o["sweep_kw"]})
print(f"\nnumber of the {len(above)} above-range lines labelled Opportunity (the rest Not_feasible), by charger power and minutes per arrival:")
print(grid.to_string())
print(f"\nextremes: all above-range lines Opportunity -> Depot {int(within.sum())}, Opportunity {len(above)}; "
      f"all Not_feasible -> Depot {int(within.sum())}, Not_feasible {len(above)}")
''')

md(r"""
## 15. CO2 avoided per line (M6), exactly per the brief
`co2_avoided_t_year = daily_km x 365 x (CNG kg/km x CNG factor) / 1000 - daily_km x 365 x (kWh/km / 0.90 x electricity factor) / 1000`,
with the consumption of the line's `bus_type`, for every line whatever its charging strategy.
""")
code(r"""
cng = L.bus_type.map(lambda t: BUS_TYPES[TYPE_KEY[t]]["cng_kg_per_km"])
L["cng_t_year"] = L.daily_km * SERVICE_DAYS_PER_YEAR * cng * CNG_KGCO2_PER_KG / 1000
L["bev_t_year"] = L.daily_km * SERVICE_DAYS_PER_YEAR * kwh / GRID_EFF * ELEC_FACTOR / 1000      # t/MWh = kg/kWh
L["co2_avoided_t_year"] = L.cng_t_year - L.bev_t_year
print(f"factors: CNG {CNG_KGCO2_PER_KG} kg CO2e/kg [{CNG_TAG}] | electricity {ELEC_FACTOR:.6f} t CO2e/MWh [{ELEC_TAG}]")
print(f"network: CNG {L.cng_t_year.sum():,.0f} t/yr - electricity {L.bev_t_year.sum():,.0f} t/yr = avoided {L.co2_avoided_t_year.sum():,.0f} t CO2e/yr")
print(f"avoided per line: min {L.co2_avoided_t_year.min():.1f}, median {L.co2_avoided_t_year.median():.1f}, max {L.co2_avoided_t_year.max():.1f} t/yr")
print(f"CHECK every line has a positive value: {'PASS' if (L.co2_avoided_t_year > 0).all() else 'FAIL'} ({int((L.co2_avoided_t_year > 0).sum())} of {len(L)})")
print(f"avoided on lines already zero-emission at baseline: {L.loc[L.ze_at_baseline, 'co2_avoided_t_year'].sum():,.0f} t/yr (brief: computed for all lines)")
print(L.sort_values("co2_avoided_t_year", ascending=False)[["route_short_name", "bus_type", "daily_km", "co2_avoided_t_year"]].head(8).round(1).to_string())
""")

md(r"""
## 16. Terminals and flags
Terminal A and B = the most frequent first and last stop of the line's main trips (direction 0 if it exists). Used by NB2 for the depot allocation.
`flags` lists, per line, every warning raised in this notebook (separated by `;`).
""")
code(r"""
okt["dir_rank"] = okt.direction_id.map(lambda d: 0 if d == "0" else 1)
md0 = okt[okt.dir_rank == okt.groupby("route_id").dir_rank.transform("min")]
ta = md0.groupby("route_id").first_stop.agg(lambda x: x.value_counts().index[0])
tb = md0.groupby("route_id").last_stop.agg(lambda x: x.value_counts().index[0])
L["terminal_a_lat"], L["terminal_a_lon"] = L.index.map(ta.map(stops_xy.stop_lat)), L.index.map(ta.map(stops_xy.stop_lon))
L["terminal_b_lat"], L["terminal_b_lon"] = L.index.map(tb.map(stops_xy.stop_lat)), L.index.map(tb.map(stops_xy.stop_lon))
print("lines with both terminals located:", int(L[["terminal_a_lat", "terminal_b_lat"]].notna().all(axis=1).sum()), "of", len(L),
      "| circular lines (A = B):", int((ta == tb).sum()))

L["duty_over_range"] = L.duty_km_max > L.range_km
FLAGS = {"no_official_peak": L.flag_no_official_peak, "peak_gap_gt30pct": L.flag_peak_gap, "km_per_bus_outlier": L.flag_km_per_bus_outlier,
         "above_range_avg": L.km_per_bus_day > L.range_km, "duty_over_range": L.duty_over_range,
         "direction_length_gap": L.flag_direction_length_gap, "temporary_line": L.line_type == "temporary",
         "bus_type_proxy": L.bus_type_evidence.str.startswith("P"), "no_ridership": L.daily_passengers.isna()}
F = pd.DataFrame(FLAGS).fillna(False).astype(bool)
L["flags"] = F.apply(lambda r: ";".join(F.columns[r.values]) or "none", axis=1)
print("flag counts:", F.sum().to_dict())
""")

md(r"""
## 17. Checks and tests (M7)
### 17a. Reconcile with EMT's published figures
""")
code(r"""
yr_km = L.daily_km.sum() * SERVICE_DAYS_PER_YEAR
print(f"daily km x 365 = {L.daily_km.sum():,.1f} x 365 = {yr_km:,.0f} km | EMT 2025 published {PUBLISHED['annual_km_2025']:,.0f} km "
      f"-> ratio {yr_km/PUBLISHED['annual_km_2025']:.3f}  [{PUBLISHED['source']}]")

# supplementary: the same feed's real day mix over one plain week (Mon 16 - Sun 22 Nov 2026)
trip_km_all = g["trips"].shape_id.map(shape_gtfs_km).fillna(g["trips"].shape_id.map(shape_geo_km))
def services_on(d):
    w = pd.Timestamp(d).day_name().lower(); a = set(cal.loc[(cal.start_date <= d) & (cal.end_date >= d) & (cal[w] == "1"), "service_id"])
    x = cd[cd.date == d] if cd is not None else cd
    if x is not None: a |= set(x.loc[x.exception_type == "1", "service_id"]); a -= set(x.loc[x.exception_type == "2", "service_id"])
    return a
week = [f"202611{d}" for d in range(16, 23)]
wk = {d: trip_km_all[g["trips"].service_id.isin(services_on(d))].sum() for d in week}
print("one week from the feed (km by day):", {pd.Timestamp(d).strftime("%a"): round(k) for d, k in wk.items()})
print(f"day-mix estimate: week x 365/7 = {sum(wk.values())*365/7:,.0f} km/yr (supplementary; ratio to published "
      f"{sum(wk.values())*365/7/PUBLISHED['annual_km_2025']:.3f}). The x365 rule is mandatory and overstates annual km.")
print(f"\nlines: {len(L)} active on the reference day ({int((L.line_type!='temporary').sum())} without temporary group 171) "
      f"vs EMT published {PUBLISHED['lines_2025']} lines in 2025")
print(f"fleet: baseline {len(s25):,} vs published {PUBLISHED['fleet_2025_12_31']:,} -> {'PASS' if len(s25)==PUBLISHED['fleet_2025_12_31'] else 'DIFF'}")
print(f"sum of line peak buses {L.peak_buses.sum():,} vs baseline fleet {len(s25):,}: {L.peak_buses.sum()/len(s25):.1%} in service at line peaks; "
      f"implied reserve {1 - L.peak_buses.sum()/len(s25):.1%}  -> {'PASS (peak sum below fleet)' if L.peak_buses.sum() < len(s25) else 'FAIL'}")
print(f"timetable duties {len(DU):,} vs sum of official peaks {int(L.peak_buses_official.sum()):,}")
""")

md(r"""
### 17b. Vehicle-block sensitivity (brief Rule 2)
`km_per_bus_day` is an average. Three alternative views of the hardest-working bus on each line:
1. **Maximum duty km**: the longest GTFS block of the line (service km only, no depot runs).
2. **First-to-last-trip span**: one bus in service from the line's first departure to its last arrival at the line's average commercial speed
   (`span hours x daily_km / in-service bus-hours`). Deliberately extreme.
3. **Off-peak buses**: `daily_km / average buses over the line's operating hour bands` on the supply date.
""")
code(r"""
busy_h = okt.assign(h=(okt.end - okt.start) / 3600).groupby("route_id").h.sum()
L["speed_kmh"] = L.daily_km / L.index.map(busy_h)
L["span_km"] = L.service_hours * L.speed_kmh
mean_bus = s_day.groupby("Linea").n.mean()
L["offpeak_km_per_bus"] = L.daily_km / L.index.map(mean_bus)
views = {"average (peak buses)": L.km_per_bus_day, "maximum duty km": L.duty_km_max, "first-to-last span": L.span_km,
         "off-peak buses": L.offpeak_km_per_bus}
rows = []
for name, km in views.items():
    over = km > L.range_km
    rows.append({"view": name, "lines_over_range": int(over.sum()), "of_lines": int(km.notna().sum()),
                 "standard_over": int((over & (L.bus_type == "Standard")).sum()), "articulated_over": int((over & (L.bus_type == "Articulated")).sum())})
SENS = pd.DataFrame(rows); print(SENS.to_string(index=False))
DU["range_km"] = DU.route_id.map(L.range_km)
dok = DU.km <= DU.range_km
print(f"\nduties within range of their line's bus type: {int(dok.sum()):,} of {len(DU):,} ({dok.mean():.1%}); over range: {int((~dok).sum())}")
print(f"lines whose every duty is within range: {int((~L.duty_over_range).sum())} of {len(L)}")
print("\nlines with at least one duty over range (block view):")
print(L[L.duty_over_range][["route_short_name", "line_type", "bus_type", "km_per_bus_day", "duty_km_max", "range_km",
      "duties_over_std12_range", "duties_over_art18_range", "charging_strategy"]].sort_values("duty_km_max", ascending=False).round(1).to_string())
""")

md(r"""
### 17c. What explains range risk? A simple statistical test
Outcome: the line has at least one duty longer than its bus's range (block view). Candidate explanations: route length, service hours,
night line, articulated bus. Rank tests (Mann-Whitney) for the two numbers, Fisher's exact test for the two yes/no features,
then one small logistic regression with all four (standardised numbers, so the odds ratios compare a one-standard-deviation change).
""")
code(r"""
from scipy import stats
y = L.duty_over_range
X = pd.DataFrame({"route_length_km": L.route_length_km_avg, "service_hours": L.service_hours,
                  "night_line": (L.line_type == "night").astype(int), "articulated": (L.bus_type == "Articulated").astype(int)})
print(f"lines at risk: {int(y.sum())} of {len(y)}")
TEST = []
for c in ["route_length_km", "service_hours"]:
    a, b = X.loc[y, c].dropna(), X.loc[~y, c].dropna()
    u = stats.mannwhitneyu(a, b, alternative="two-sided")
    TEST.append({"feature": c, "test": "Mann-Whitney U", "at_risk": f"median {a.median():.1f}", "not_at_risk": f"median {b.median():.1f}", "p_value": u.pvalue})
for c in ["night_line", "articulated"]:
    tab = pd.crosstab(X[c], y).reindex(index=[0, 1], columns=[False, True], fill_value=0)
    o_, p_ = stats.fisher_exact(tab.values)
    TEST.append({"feature": c, "test": "Fisher exact", "at_risk": f"{int(tab.loc[1, True])} of {int(y.sum())} have it",
                 "not_at_risk": f"{int(tab.loc[1, False])} of {int((~y).sum())} have it", "p_value": p_})
TEST = pd.DataFrame(TEST); print(TEST.to_string(index=False, formatters={"p_value": "{:.4f}".format}))
# logistic regression: a yes/no feature that no at-risk line has cannot be estimated (separation), so it is left out and reported by Fisher only
keep = [c for c in X.columns if X[c].nunique() > 2 or (X.loc[y, c].nunique() > 1 and X.loc[~y, c].nunique() > 1)]
print("\nfeatures in the logistic regression:", keep, "| left out (no variation in one group):", [c for c in X.columns if c not in keep])
try:
    import statsmodels.api as sm
    Xs = X[keep].copy()
    for c in ["route_length_km", "service_hours"]:
        if c in Xs: Xs[c] = (Xs[c] - Xs[c].mean()) / Xs[c].std()
    m = sm.Logit(y.astype(int), sm.add_constant(Xs.astype(float))).fit(disp=0, maxiter=200)
    LR = pd.DataFrame({"odds_ratio": np.exp(m.params), "p_value": m.pvalues}).round(4)
    print("logistic regression (n =", int(m.nobs), ", pseudo R2 =", round(m.prsquared, 3), "):"); print(LR.to_string())
except Exception as e:
    LR = None; print("logistic regression not estimable:", e)
T = TEST.set_index("feature")
sent = (f"Range risk rises with route length (median {T.at_risk['route_length_km'][7:]} vs {T.not_at_risk['route_length_km'][7:]} km, "
        f"p = {T.p_value['route_length_km']:.4f}")
if LR is not None and "route_length_km" in LR.index:
    sent += f"; odds x{LR.odds_ratio['route_length_km']:.1f} per standard deviation"
sent += ")"
if LR is not None and "service_hours" in LR.index:
    sent += (f"; service hours alone do not separate the groups (p = {T.p_value['service_hours']:.2f}), but once route length is held fixed "
             f"longer service hours {'also raise' if LR.p_value['service_hours'] < 0.05 and LR.odds_ratio['service_hours'] > 1 else 'do not clearly change'} "
             f"the risk (odds x{LR.odds_ratio['service_hours']:.1f}, p = {LR.p_value['service_hours']:.3f})")
sent += (f"; no night line ({T.at_risk['night_line']}, p = {T.p_value['night_line']:.3f}) and no articulated line "
         f"({T.at_risk['articulated']}, p = {T.p_value['articulated']:.2f}) is at risk.")
print("\nIN ONE SENTENCE:", sent)
""")

md(r"""
### 17d. Does H1 hold? (battery range is not what limits electrification)
""")
code(r'''
n = len(L); dep = int((L.charging_strategy == "Depot").sum())
opp = int((L.charging_strategy == "Opportunity").sum()); nf = int((L.charging_strategy == "Not_feasible").sum())
blk_ok = int((~L.duty_over_range).sum())
types_over = L[L.duty_over_range].line_type.value_counts().to_dict()
art_over = L[(L.bus_type == "Articulated")]
print(f"""H1 VERDICT (line level). On the brief's average screen {dep} of {n} lines ({dep/n:.0%}) can run on overnight depot charging only;
{opp} need opportunity charging under our terminal top-up rule and {nf} are Not_feasible. Under the stricter vehicle-block view {blk_ok} of {n} lines
({blk_ok/n:.0%}) have every timetable duty inside the effective range, and {dok.mean():.1%} of all {len(DU):,} duties fit one overnight charge.
The lines with a duty over range are of these kinds: {types_over}; their median route length is
{L.loc[L.duty_over_range, 'route_length_km_avg'].median():.1f} km against {L.loc[~L.duty_over_range, 'route_length_km_avg'].median():.1f} km for the rest. {int(L[L.line_type == 'night'].duty_over_range.sum())} of {int((L.line_type == 'night').sum())} night lines
break range. {int(art_over.duty_over_range.sum())} of {len(art_over)} articulated lines have a duty
over 240 km (their busy urban routes are short); {int(L[(L.bus_type=='Standard')].duty_over_range.sum())} of {int((L.bus_type=='Standard').sum())}
standard lines have a duty over 300 km. So H1 {'HOLDS' if dep/n >= 0.9 and dok.mean() >= 0.9 else 'IS WEAKENED'} for the network: range limits a small,
identifiable set of long lines, not electrification as a whole. Two caveats: duty km excludes empty runs to and from the depot (NB2 adds them),
and the articulated result rests on only {len(art_over)} lines, {int(L.bus_type_evidence.str.startswith('P').sum())} of them proxy.""")
''')

md(r"""
## 18. Missing data: what is missing, why it might be missing, and what you need to decide
""")
code(r"""
g_lines, s_lines = set(L.index), set(sup.Linea)
no_off = L[L.flag_no_official_peak]
if len(no_off):
    ask("Lines with no official peak", f"{len(no_off)} lines kept: {no_off.route_short_name.tolist()}",
        "seasonal lines (winter) whose supply record starts after the supply date; the feed lists them as active",
        "peak_buses = timetable peak from GTFS blocks (P); list them in the report.")
gone = sorted(s_lines - set(g["routes"].route_id))
for c_ in gone: log("supply", c_, "line in supply file (Jan-Sep 2026) but not in Nov GTFS", "not a reference-day line")
not_today = sorted(set(g["routes"].route_id) - g_lines)
for c_ in not_today: log("routes", f"{c_} ({routes.loc[c_,'route_short_name']})", f"no trips on {GTFS_DATE}", "not a reference-day line")
print("routes in the feed with no trip on the reference date:", [routes.loc[c_, "route_short_name"] for c_ in not_today])
if SUPPLY_DATE != pd.Timestamp(GTFS_DATE).strftime("%Y-%m-%d"):
  ask("Supply vs timetable date", f"Supply data ends {sup.FechaSer.max()}, GTFS starts {cal.start_date.min()}",
    "EMT publishes supply monthly with a lag; GTFS was refreshed in Nov",
    f"Use {SUPPLY_DATE} for official peaks (documented). Re-check the portal for the October file (Wed 21 Oct 2026) before the freeze.")
gap = L[L.flag_peak_gap]
if len(gap):
    ask("Official vs timetable peak disagree >%d%%" % PEAK_GAP_PCT, f"{len(gap)} lines: {gap.route_short_name.tolist()[:25]}",
        "(1) timetable changed between Sept and Nov; (2) official count includes reinforcement buses; (3) blocks split one bus",
        "Keep official value (brief method), report gap in the exceptions table.")
ask("Bus size per line", f"{int((L.bus_type=='Articulated').sum())} articulated lines: "
    f"{L.loc[L.bus_type_evidence.str.startswith(('V','P: res')), 'route_short_name'].tolist()} researched, "
    f"{L.loc[L.bus_type_evidence.str.startswith('P: demand'), 'route_short_name'].tolist()} by demand proxy",
    "no source links the 85 articulated buses to lines except press and Wikipedia", "Sweep in NB2 (all Standard / evidenced only).")
ask("Deadheading", "Duty km = passenger service km only", "GTFS has no depot pull-out/pull-in trips",
    "NB2 adds terminal-to-depot km after the depot allocation.")
ask("Line categories", f"{L.line_type.value_counts().to_dict()} vs EMT 2025: 191 day / 30 night / 6 university / 1 airport",
    "Naming rules and EMT line groups differ from EMT's own grouping; group 171 holds temporary services", "Confirm grouping for the report.")
A = pd.DataFrame(actions); A.index += 1
A
""")

md(r"""
## 19. Route shapes for the map (T10)
One simplified LineString per line and direction: the shape used by most trips in that direction on the reference date.
Simplified with the Douglas-Peucker method at about 5 m tolerance; coordinates rounded to 5 decimals (about 1 m).
""")
code(r"""
def rdp(p, eps):
    keep = np.zeros(len(p), bool); keep[[0, -1]] = True; todo = [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b <= a + 1: continue
        seg, d = p[b] - p[a], p[a + 1:b] - p[a]
        n2 = (seg ** 2).sum()
        dist = np.sqrt((d ** 2).sum(1)) if n2 == 0 else np.abs(seg[0] * d[:, 1] - seg[1] * d[:, 0]) / np.sqrt(n2)
        i = int(np.argmax(dist))
        if dist[i] > eps:
            k = a + 1 + i; keep[k] = True; todo += [(a, k), (k, b)]
    return p[keep]

pts = {sid: grp[["shape_pt_lon", "shape_pt_lat"]].to_numpy(float) for sid, grp in sh.groupby("shape_id")}
EPS = 0.00005   # degrees, about 5 m
feats, n_in, n_out = [], 0, 0
for _, r in main.sort_values(["route_id", "direction_id"]).iterrows():
    p = pts.get(r.shape_id)
    if p is None or len(p) < 2: continue
    q = rdp(p, EPS); n_in += len(p); n_out += len(q)
    feats.append({"type": "Feature", "properties": {"route_id": r.route_id, "line_id": routes.loc[r.route_id, "route_short_name"],
                  "direction_id": r.direction_id, "shape_id": r.shape_id, "trips_day": int(r.n), "length_km": round(float(r["len"]), 3)},
                  "geometry": {"type": "LineString", "coordinates": np.round(q, 5).tolist()}})
GJ = {"type": "FeatureCollection", "name": f"{CITY} route shapes {GTFS_DATE}", "features": feats}
print(f"features: {len(feats)} (lines {len({f['properties']['route_id'] for f in feats})}) | points {n_in:,} -> {n_out:,}")
""")

md(r"""
## 20. Save the handoff tables
""")
code(r"""
CORE_COLS = ["route_id", "line_id", "line_type", "daily_km", "peak_buses", "peak_source", "km_per_bus_day", "bus_type", "bus_type_evidence",
             "energy_kwh_bus_day", "charging_strategy", "co2_avoided_t_year", "daily_passengers", "duty_km_mean", "duty_km_max", "n_duties",
             "first_departure", "last_arrival", "terminal_a_lat", "terminal_a_lon", "terminal_b_lat", "terminal_b_lon", "ze_at_baseline", "flags"]
CORE = L.reset_index().rename(columns={"route_short_name": "line_id", "duties_day": "n_duties"})
CORE = CORE[CORE_COLS].round({"daily_km": 3, "km_per_bus_day": 3, "energy_kwh_bus_day": 3, "co2_avoided_t_year": 3,
                              "duty_km_mean": 3, "duty_km_max": 3})
CORE["n_duties"] = CORE.n_duties.astype(int)
out = {
    "lines_core.csv": CORE,
    "duties.csv": DU[["duty_id", "line_id", "n_trips", "start_sec", "end_sec", "km", "start_lat", "start_lon", "end_lat", "end_lon"]].round({"km": 3}),
    "duty_trips.csv": DT.round({"km": 3}),
    "fleet_baseline.csv": FBL,
    "fleet_history.csv": FH,
    "nb1_lines_full.csv": L.reset_index().round(4),
    "nb1_exceptions.csv": pd.DataFrame(exceptions),
    "nb1_action_items.csv": A.reset_index().rename(columns={"index": "id"}),
    "nb1_fleet_by_model.csv": FB.round(2),
}
for fn, df in out.items():
    df.to_csv(HANDOFF / fn, index=False, encoding="utf-8")
    print(f"saved analysis/handoff/{fn:24s} {df.shape}")
with open(HANDOFF / "route_shapes.geojson", "w", encoding="utf-8") as fh:
    json.dump(GJ, fh, separators=(",", ":"))
print(f"saved analysis/handoff/route_shapes.geojson     {(HANDOFF/'route_shapes.geojson').stat().st_size/1e6:.2f} MB, {len(feats)} features")

# resolved values appended to params.json so NB2-NB4 use exactly the same numbers
PARAMS["RESOLVED"] = {"ELEC_TCO2_PER_MWH": ELEC_FACTOR, "ELEC_TAG": ELEC_TAG, "CNG_KGCO2_PER_KG": CNG_KGCO2_PER_KG, "CNG_TAG": CNG_TAG,
                      "SUPPLY_DATE_CHECKED": SUPPLY_DATE, "n_lines": int(len(CORE)), "daily_km_total": round(float(CORE.daily_km.sum()), 3),
                      "fleet_baseline_total": int(len(s25)), "ze_baseline": int(FBL.loc[FBL.zero_emission, "n_buses"].sum()),
                      "S0_PACE_UNADJUSTED": S0_PACE_UNADJ, "articulated_stock_baseline": art_stock, "articulated_peak_cap": art_cap}
with open(HANDOFF / "params.json", "w", encoding="utf-8") as fh:
    json.dump(PARAMS, fh, indent=1, ensure_ascii=False)
print("params.json updated with the resolved factors and totals:", PARAMS["RESOLVED"])
""")

md(r"""
## 21. Read every handoff table back from disk
What NB2-NB4 will load: columns, types, row count, first 10 rows and missing values per column.
""")
code(r"""
for fn in ["lines_core.csv", "duties.csv", "duty_trips.csv", "fleet_baseline.csv", "fleet_history.csv"]:
    p = HANDOFF / fn
    df = pd.read_csv(p, dtype={"route_id": str, "duty_id": str, "trip_id": str, "shape_id": str, "direction_id": str})
    print("=" * 100); print(f"analysis/handoff/{fn} | shape {df.shape}")
    print("columns and dtypes:", ", ".join(f"{c}:{t}" for c, t in df.dtypes.astype(str).items()))
    print(df.head(10).to_string())
    mv = df.isna().sum(); print("missing values per column:", mv[mv > 0].to_dict() or "none")
gj = json.load(open(HANDOFF / "route_shapes.geojson", encoding="utf-8"))
print("=" * 100); print(f"analysis/handoff/route_shapes.geojson | {len(gj['features'])} features | {(HANDOFF/'route_shapes.geojson').stat().st_size/1e6:.2f} MB")
print(pd.DataFrame([f["properties"] for f in gj["features"]]).head(10).to_string())
pj = json.load(open(HANDOFF / "params.json", encoding="utf-8"))
print("=" * 100); print("analysis/handoff/params.json keys:", list(pj))
""")

md(r"""
### 21b. Consistency checks on the saved tables
""")
code(r"""
core = pd.read_csv(HANDOFF / "lines_core.csv", dtype={"route_id": str})
du = pd.read_csv(HANDOFF / "duties.csv", dtype={"duty_id": str}); dtr = pd.read_csv(HANDOFF / "duty_trips.csv", dtype={"duty_id": str})
fb = pd.read_csv(HANDOFF / "fleet_baseline.csv"); fh = pd.read_csv(HANDOFF / "fleet_history.csv")
def check(name, a, b, ok):
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {a} vs {b}")
check("rows = lines with a trip on the reference date", len(core), day.route_id.nunique(), len(core) == day.route_id.nunique())
check("route_id unique", core.route_id.nunique(), len(core), core.route_id.is_unique)
check("no empty mandatory File 2 field", int(core[["line_id","daily_km","peak_buses","km_per_bus_day","bus_type","energy_kwh_bus_day","charging_strategy","co2_avoided_t_year"]].isna().sum().sum()), 0,
      core[["line_id","daily_km","peak_buses","km_per_bus_day","bus_type","energy_kwh_bus_day","charging_strategy","co2_avoided_t_year"]].notna().all().all())
check("sum daily_km = sum of reference-day trip km", round(core.daily_km.sum(), 1), round(day.km.sum(), 1), abs(core.daily_km.sum() - day.km.sum()) < 1)
check("km_per_bus_day = daily_km / peak_buses", round((core.daily_km / core.peak_buses - core.km_per_bus_day).abs().max(), 4), 0,
      (core.daily_km / core.peak_buses - core.km_per_bus_day).abs().max() < 1e-2)
e = core.km_per_bus_day * core.bus_type.map({"Standard": 1.30, "Articulated": 1.85})
check("energy_kwh_bus_day = km_per_bus_day x kWh/km", round((e - core.energy_kwh_bus_day).abs().max(), 4), 0, (e - core.energy_kwh_bus_day).abs().max() < 1e-2)
r = core.bus_type.map({"Standard": 300, "Articulated": 240})
check("Depot iff km_per_bus_day <= range", int(((core.km_per_bus_day <= r) != (core.charging_strategy == "Depot")).sum()), 0,
      ((core.km_per_bus_day <= r) == (core.charging_strategy == "Depot")).all())
check("peak_buses are integers >= 1", int(core.peak_buses.min()), 1, (core.peak_buses >= 1).all())
check("official peaks used where a supply record exists", int(core.peak_source.str.startswith("V").sum()), int(L.peak_buses_official.notna().sum()),
      int(core.peak_source.str.startswith("V").sum()) == int(L.peak_buses_official.notna().sum()))
check("duties: sum km = duty_trips sum km", round(du.km.sum(), 1), round(dtr.km.sum(), 1), abs(du.km.sum() - dtr.km.sum()) < 1)
check("duties per line = n_duties", int(du.groupby("line_id").size().sum()), int(core.n_duties.sum()), int(du.shape[0]) == int(core.n_duties.sum()))
check("fleet_baseline total = fleet_history 2025", int(fb.n_buses.sum()), int(fh.loc[fh.year == 2025, "fleet_total"].iloc[0]),
      int(fb.n_buses.sum()) == int(fh.loc[fh.year == 2025, "fleet_total"].iloc[0]))
check("fleet_baseline ZE = fleet_history ZE 2025", int(fb.loc[fb.zero_emission, "n_buses"].sum()), int(fh.loc[fh.year == 2025, "ze_total"].iloc[0]),
      int(fb.loc[fb.zero_emission, "n_buses"].sum()) == int(fh.loc[fh.year == 2025, "ze_total"].iloc[0]))
check("articulated peak buses <= articulated stock", int(core.loc[core.bus_type == "Articulated", "peak_buses"].sum()),
      int(fb.loc[fb["size"] == "articulated", "n_buses"].sum()),
      core.loc[core.bus_type == "Articulated", "peak_buses"].sum() <= fb.loc[fb["size"] == "articulated", "n_buses"].sum())
check("route_shapes.geojson under 5 MB", f"{(HANDOFF/'route_shapes.geojson').stat().st_size/1e6:.2f} MB", "5 MB", (HANDOFF/'route_shapes.geojson').stat().st_size < 5e6)
""")

nb = nbformat.v4.new_notebook()
nb.cells = cells
nb.metadata = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"},
}
DST.parent.mkdir(parents=True, exist_ok=True)
nbformat.write(nb, DST)
print("written", DST.relative_to(ROOT), "cells:", len(cells))
