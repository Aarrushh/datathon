# Builds pipeline/analysis/notebooks/NB3_benchmark.ipynb with nbformat (workmap stops T9, M17, M18).
# Run: pipeline/.venv/Scripts/python.exe -I pipeline/analysis/benchmark/nb3_build.py
from pathlib import Path
import nbformat as nbf

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "analysis" / "notebooks" / "NB3_benchmark.ipynb"
ENGINE = (HERE / "nb3_engine_src.py").read_text(encoding="utf-8")
OUTLINE = HERE / "nb3_owner_outline.md"

cells = []


def md(s):
    cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    cells.append(nbf.v4.new_code_cell(s.strip("\n")))


# The owner's to-do outline (task T-033, decision D-029): the first cell, removed before submission.
md(OUTLINE.read_text(encoding="utf-8"))

md(r"""
# NB3 Benchmark: Madrid against Helsinki, Berlin, Brussels and Paris

**What this notebook does.** It runs one timetable engine (model M17) on five public GTFS feeds and builds
`File_1.csv` (model M18), the European benchmark of the brief (Objective 2).

**Why it matters for our story.**
- H1 (line level): range is not the limit. The benchmark adds a network view: average km per bus per day in every city.
- H2 (depot level): power at depots is the bottleneck. The peer lessons show how others hit it.
- H3 (city level): 100% zero-emission is a matter of cost and timing. Peer target years and their slippage tell us what "credible" looks like.

**Method in one line.** The same function that computed Madrid's km in NB1 runs on each peer feed. Everything city-specific
(feed, date, perimeter filter, route types, distance unit) sits in one settings block. Madrid is run again as a consistency test.

**Evidence tags.** V verified from a cited source, D derived from source data, P proxy, A assumption.
Mandatory values use only the brief's fixed parameters (1.30 kWh/km for `energy_full_bev_mwh_day`).

**Outputs.** `analysis/files/File_1.csv` (mandatory), `analysis/handoff/peer_run_helsinki.csv`, `analysis/handoff/peer_run_lines.csv`,
`analysis/handoff/peer_run_summary.csv`, `analysis/handoff/file1_field_evidence.csv`, `analysis/handoff/nb3_benchmark_chart.png` (supplementary).
""")

md(r"""
## 0. Locate the data folder
On Google Colab the notebook mounts Drive and uses `/content/drive/MyDrive/Datathon/pipeline`. Locally it walks up
from the current folder to the folder named `pipeline`. Every path below is built from `BASE`.
""")
code(r"""
import os, sys, json, zipfile, time, warnings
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
RAW, RESEARCH, HANDOFF, FILES = BASE / "evidence" / "data_raw", BASE / "evidence" / "tables", BASE / "analysis" / "handoff", BASE / "analysis" / "files"
for p in (HANDOFF, FILES): p.mkdir(parents=True, exist_ok=True)
import numpy as np, pandas as pd, requests
warnings.filterwarnings("ignore")
pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_colwidth", 70)
print("BASE found:", "Google Drive" if ON_COLAB else "local folder", "->", BASE.name)
print("pandas", pd.__version__, "| numpy", np.__version__)
""")

md(r"""
## 1. Settings block (everything city-specific lives here)
One entry per city: the feed file and its public URL, the reference date, the perimeter filter (route types, operator,
or a fixed route list), the unit of `shape_dist_traveled`, and the published annual bus km used for validation.

- **Reference date.** Wednesday 18 Nov 2026 for all five cities: Madrid's File 2 date (NB1), a regular working
  Wednesday in every peer feed, outside school and public holidays (checked in `evidence/tables/peer_feed_notes.md`). [D]
- **Perimeters** follow the brief's table (Section 4.4) and `evidence/tables/peer_feed_notes.md`.
- **Paris** cannot be isolated by operator in the current feed. The perimeter is a fixed route list built from the feed archived on
  31 Dec 2025 (`evidence/tables/peer_paris_ratp_lines_20251231.csv`). Reading B (RATP plus the two RATP Cap lots on that day)
  goes into File 1; reading A (RATP itself only) is shown as a sensitivity. [A, see section 6]
""")
code(r"""
REF_DATE = "20261118"            # Wed 18 Nov 2026, same date as Madrid's File 2 (params.json GTFS_DATE)
FIXED = {"kwh_per_km_benchmark": 1.30, "range_km_std": 300, "range_km_art": 240, "charger_kw": 100,
         "charge_hours": 7, "charge_eff": 0.90}                       # brief's fixed parameters
PARAMS = json.load(open(HANDOFF / "params.json", encoding="utf-8"))
assert PARAMS["GTFS_DATE"] == REF_DATE, "reference date differs from NB1"
PARIS_LIST = pd.read_csv(RESEARCH / "peer_paris_ratp_lines_20251231.csv", dtype=str)

CITIES = {
  "Madrid":   dict(operator="EMT Madrid", feed="emt_gtfs/transitemt.zip",
                   url="https://servicios.emtmadrid.es:8443/gtfs/transitemt.zip",
                   route_types=[3], agency_ids=None, route_ids=None, dist_unit_km=0.001,      # metres in this feed
                   published_km=dict(value=101_903_622.714, year=2025, what="EMT annual bus km 2025 (Carta de Servicios 2026)",
                                     url=PARAMS["PUBLISHED"]["url"])),
  "Helsinki": dict(operator="HSL (Helsinki Region Transport)", feed="peers/helsinki/hsl.zip",
                   url="https://infopalvelut.storage.hsldev.com/gtfs/hsl.zip",
                   route_types=list(range(700, 800)), agency_ids=None, route_ids=None, dist_unit_km=1.0,  # km in this feed
                   published_km=dict(value=93_000_000, year=2025, what="HSL board 11.03.2025: 'noin 93 milj. linjakilometria' a year (rounded)",
                                     url="https://hslfi.oncloudos.com/kokous/2025258-4.PDF")),
  "Berlin":   dict(operator="BVG (Berliner Verkehrsbetriebe)", feed="peers/berlin/vbb_gtfs.zip",
                   url="https://unternehmen.vbb.de/gtfs",
                   route_types=[700], agency_ids=["796"], route_ids=None, dist_unit_km=None,  # no shape_dist_traveled
                   published_km=dict(value=89_700_000, year=2025, what="BVG in Zahlen 2025: bus 'Nutzwagenkilometer (Mio.) 89,7'",
                                     url="https://www.bvg.de/dam/jcr:b7825abf-7399-4ead-bdd1-5d315d94808a/BVG-in-Zahlen-2025.pdf")),
  "Brussels": dict(operator="STIB/MIVB", feed="peers/brussels/stib_gtfs.zip",
                   url="https://api-management-discovery-production.azure-api.net/api/gtfs/feed/stibmivb/static",
                   route_types=[3], agency_ids=None, route_ids=None, dist_unit_km=1.0,
                   published_km=dict(value=29_230_136, year=2025, what="STIB statistics report 2025: bus incl. night bus, km in customer service",
                                     url="https://2025.stib-activityreports.brussels/img/STIB_statistic_report_en.pdf")),
  "Paris":    dict(operator="RATP (former RATP bus network, now Ile-de-France Mobilites contract lots)", feed="peers/paris/IDFM-gtfs.zip",
                   url="https://eu.ftp.opendatasoft.com/stif/GTFS/IDFM-gtfs.zip",
                   route_types=[3], agency_ids=None, route_ids=list(PARIS_LIST.route_id), dist_unit_km=None,   # reading B
                   published_km=None),
}
PARIS_A = list(PARIS_LIST.loc[PARIS_LIST.perimeter_variant.str.startswith("A"), "route_id"])
print(f"reference date {pd.Timestamp(REF_DATE):%A %d %b %Y}")
print(f"Paris route list: reading B {len(CITIES['Paris']['route_ids'])} route_ids, reading A {len(PARIS_A)}")
print(PARIS_LIST.groupby(["perimeter_variant", "agency_20251231"]).size().to_string())
print("\nsettings per city:")
print(pd.DataFrame({c: {k: (v if not isinstance(v, list) or len(v) < 6 else f"{len(v)} items") for k, v in s.items() if k != "published_km"}
                    for c, s in CITIES.items()}).T.to_string())
""")

md(r"""
## 2. Get the feeds
Each feed is read from `BASE/evidence/data_raw` (the frozen copy saved at Gate A, sha256 in `evidence/data_raw/SOURCES_peers.csv`).
Only if that copy is missing is it downloaded from its public URL. Warning: the feeds roll forward. A fresh download made after
18 Nov 2026 may not contain the reference date, and the engine will then stop with a clear message.
""")
code(r"""
UA = {"User-Agent": "Mozilla/5.0 (datathon research notebook)"}
def get_feed(city):
    s = CITIES[city]; p = RAW / s["feed"]
    if p.exists():
        print(f"{city:9s}: local copy  evidence/data_raw/{s['feed']}  ({p.stat().st_size/1e6:.1f} MB)"); return p
    print(f"{city:9s}: not in evidence/data_raw, downloading {s['url']}")
    r = requests.get(s["url"], headers=UA, timeout=600); r.raise_for_status()
    p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(r.content)
    print(f"           saved {len(r.content)/1e6:.1f} MB"); return p
for c in CITIES:
    CITIES[c]["feed_path"] = get_feed(c)
""")

md(r"""
## 3. The timetable engine (M17)
One function, `timetable_engine(cfg)`, does what NB1 did for Madrid:
1. keeps the perimeter routes (route type, operator, or a fixed route list);
2. finds the services active on the date from `calendar.txt` and `calendar_dates.txt`;
3. reads `stop_times.txt` in chunks and keeps only the day's trips and the columns needed;
4. values each trip at its in-service distance: `shape_dist_traveled` in `stop_times` when valid (numeric, increasing,
   not longer than 1.15 x its shape); otherwise the shape length (the feed's own shape distance if it agrees with the
   geometry within 10%, else haversine geometry); otherwise the stop-to-stop geometry;
5. counts no trip twice: repeated `trip_id`s and trips with the same route, direction, end stops, times and stop count are dropped;
6. groups by the public line code (`route_short_name`).

It prints every filter step and count. Nothing in the code names a city.
""")
code(
    ENGINE
    + r"""

print("engine loaded: timetable_engine(cfg), week_km(res, dates)")
"""
)

md(r"""
## 4. Helsinki in full
HSL is the cleanest feed: one agency, distances in km in both `stop_times` and `shapes`. The perimeter is every bus route
type (700-799) of the whole HSL area, as the brief requires. Route types present: 701 bus, 702 trunk, 704 local.
""")
code(r"""
def cfg_for(name, **over):
    s = CITIES[name]
    c = dict(city=name, feed=s["feed_path"], date=REF_DATE, route_types=s["route_types"], agency_ids=s["agency_ids"],
             route_ids=s["route_ids"], dist_unit_km=s["dist_unit_km"], line_col="route_short_name", drop_duplicate_trips=True)
    c.update(over); return c
RES = {}
RES["Helsinki"] = timetable_engine(cfg_for("Helsinki"))
hel = RES["Helsinki"]["lines"]
out = hel[["line", "trips", "km"]].sort_values("km", ascending=False)
out.to_csv(HANDOFF / "peer_run_helsinki.csv", index=False)
print(f"\nsaved analysis/handoff/peer_run_helsinki.csv  shape {out.shape}  columns {list(out.columns)}")
print(out.head(10).to_string(index=False))
print("\nroute types active:", RES["Helsinki"]["trips"].route_type.value_counts().to_dict())
""")

md(r"""
### 4a. Line count rule
The brief counts distinct bus lines with at least one trip. HSL gives letter variants their own public code (22 and 22B),
and each is a separate route in the feed, so we count them as lines (390). HSL's own figure page says "Bus routes 268" for 2025.
The cell shows how the count changes if letter suffixes are merged. File 1 keeps the brief's rule. [A]
""")
code(r"""
base = hel.line.str.extract(r"^(\d+)")[0].fillna(hel.line)
print(f"distinct public codes (File 1 rule): {hel.line.nunique()}")
print(f"codes after removing letter suffixes: {base.nunique()}  (HSL 2025 in figures: 'Bus routes 268', https://www.hsl.fi/en/hsl/hsl-in-2025/2025-in-figures)")
print(f"lines with fewer than 5 trips on the day: {(hel.trips < 5).sum()} (school, peak-only and night services are kept, as the brief asks)")
""")

md(r"""
### 4b. Validation against HSL's published annual bus km
HSL's board paper of 11 Mar 2025 says HSL bus traffic runs "noin 93 milj. linjakilometria" a year. We annualise the feed two ways:
(1) the brief's rule, reference day x 365; (2) a real week from the same feed (Mon 16 - Sun 22 Nov 2026) x 365/7.
**Caveat.** The published figure is rounded, refers to early 2025, and covers the whole year (summer timetables are lighter).
A November week is a winter week, so (2) should land somewhat above the published figure and (1) further above.
""")
code(r"""
WEEK = [f"202611{d}" for d in range(16, 23)]
def validate(city, res):
    wk = week_km(res, WEEK)
    day_km = res["trips"].km.sum()
    pub = CITIES[city]["published_km"]
    row = dict(city=city, daily_km_ref=round(day_km, 1), annual_x365=round(day_km * 365),
               annual_week_mix=round(wk.sum() * 365 / 7))
    if pub:
        row.update(published_annual=pub["value"], published_year=pub["year"], published_what=pub["what"], published_url=pub["url"],
                   ratio_x365=round(row["annual_x365"] / pub["value"], 3), ratio_week_mix=round(row["annual_week_mix"] / pub["value"], 3))
    print(f"[{city}] km by day of the test week:", {pd.Timestamp(d).strftime("%a %d"): round(v) for d, v in wk.items()})
    print(pd.Series(row).to_string())
    return row
VAL = {"Helsinki": validate("Helsinki", RES["Helsinki"])}
""")

md(r"""
## 5. Berlin (BVG) and Brussels (STIB)
- **Berlin.** The VBB feed covers the whole Berlin-Brandenburg region (32 agencies). Filter: agency `796` (BVG) and route type 700.
  Other agencies' buses are regional and excluded; BVG trams, U-Bahn and ferries are excluded. The feed has no
  `shape_dist_traveled`, so km come from shape geometry. Routes BVG subcontracts (about 8% of service) run under agency 796
  and are inside the perimeter.
- **Brussels.** One agency; filter route type 3. `stop_times` has no distance, `shapes` has km: the engine uses the shape distance.
""")
code(r"""
for c in ["Berlin", "Brussels"]:
    RES[c] = timetable_engine(cfg_for(c)); print()
for c in ["Berlin", "Brussels"]:
    VAL[c] = validate(c, RES[c]); print()
print("Caveats: BVG 'Nutzwagenkilometer' counts BVG's own vehicle km in passenger service; subcontracted routes (about 8%)",
      "are in our feed filter but probably not in BVG's figure. STIB's figure is km actually run in 2025, including night buses.")
""")

md(r"""
## 6. Paris (former RATP network)
The brief's perimeter is the lines RATP operated on 31 Dec 2025 (Paris and inner ring), including lines tendered away since.
The current IDFM feed names agencies after the contract lots, so an operator filter cannot rebuild it. We use the dated route list
from the feed archived on 31 Dec 2025:
- **Reading B (File 1):** routes of RATP plus the two RATP Cap lots (Bord de Marne, Boucles Nord de Seine) moved on 1 Nov 2025.
  It matches the fleet figure (RATP press kit of 16 Dec 2025, about 4,700 buses, which still counts those lots), so all four
  File 1 indicators sit on one perimeter.
- **Reading A (sensitivity):** RATP itself only.

**Likely bias of the proxy.** (1) Reading B adds lines run by an RATP Group subsidiary, not RATP itself: upward against a strict
reading. (2) The lot Keolis took on 1 Nov 2025 is in neither reading: downward against the full pre-tender network.
(3) Six listed routes are gone from the current feed: small downward. (4) The Nov 2026 timetable is set by the new lot operators
and may differ from RATP's own service at end 2025: direction unknown.
""")
code(r"""
RES["Paris"] = timetable_engine(cfg_for("Paris")); print()
RES["Paris_A"] = timetable_engine(cfg_for("Paris", city="Paris_A", route_ids=PARIS_A)); print()
gone = PARIS_LIST.loc[PARIS_LIST.in_current_feed != "yes", ["route_id", "route_short_name", "agency_20251231"]]
print("routes on the 31 Dec 2025 list that are not in the current feed:"); print(gone.to_string(index=False))
pa, pb = RES["Paris_A"]["trips"].km.sum(), RES["Paris"]["trips"].km.sum()
print(f"\nreading B {pb:,.0f} km on {RES['Paris']['lines'].shape[0]} lines | reading A {pa:,.0f} km on {RES['Paris_A']['lines'].shape[0]} lines "
      f"| A is {pa/pb-1:+.1%} against B")
VAL["Paris"] = validate("Paris", RES["Paris"])
print("No published annual bus km for the former RATP network was found in the saved RATP and IDFM documents: not validated.")
""")

md(r"""
## 7. Consistency test: the same engine on Madrid
If the engine is a faithful copy of NB1's method, running it on the EMT feed with Madrid's settings must give File 2's totals.
""")
code(r"""
RES["Madrid"] = timetable_engine(cfg_for("Madrid")); print()
VAL["Madrid"] = validate("Madrid", RES["Madrid"])
F2 = pd.read_csv(FILES / "File_2.csv", dtype={"line_id": str})
print(f"\nloaded analysis/files/File_2.csv  shape {F2.shape}  columns {list(F2.columns)}")
eng = RES["Madrid"]["lines"].set_index("line").km
cmp = pd.DataFrame({"engine_km": eng, "file2_km": F2.set_index("line_id").daily_km}).fillna(0)
cmp["diff"] = (cmp.engine_km - cmp.file2_km).round(2)
km_e, km_f = eng.sum(), F2.daily_km.sum()
print(f"lines: engine {len(eng)} vs File 2 {len(F2)} -> {'PASS' if len(eng) == len(F2) and set(eng.index) == set(F2.line_id) else 'FAIL'}")
print(f"km:    engine {km_e:,.2f} vs File 2 {km_f:,.2f} -> {'PASS' if abs(km_e - km_f) < 0.5 else 'FAIL'} (gap {km_e-km_f:+.2f} km)")
print(f"lines whose km differ by more than 0.01 km: {(cmp['diff'].abs() > 0.01).sum()}")
""")

md(r"""
## 8. Run summary (all cities)
One table with the filter counts and results, and the per-line results for every city (supplementary handoffs).
""")
code(r"""
rows = []
for c, r in RES.items():
    t = r["trips"]
    rows.append(dict(city=c, reference_date=pd.Timestamp(REF_DATE).strftime("%Y-%m-%d"), n_bus_lines=r["lines"].line.nunique(),
                     route_ids=t.route_id.nunique(), trips=len(t), daily_bus_km=round(t.km.sum(), 2),
                     km_source=";".join(f"{k}:{v}" for k, v in t.km_source.value_counts().items()),
                     km_per_trip=round(t.km.mean(), 2), stop_geometry_km=round(t.stop_km.sum(), 1)))
SUM = pd.DataFrame(rows)
v = pd.DataFrame(VAL.values())
SUM = SUM.merge(v.drop(columns=["daily_km_ref"]), on="city", how="left")
SUM.to_csv(HANDOFF / "peer_run_summary.csv", index=False)
LINES = pd.concat([r["lines"].assign(city=c) for c, r in RES.items()], ignore_index=True)
LINES[["city", "line", "route_ids", "trips", "km", "first_dep_h", "last_arr_h"]].to_csv(HANDOFF / "peer_run_lines.csv", index=False)
STEPS = pd.concat([r["steps"] for r in RES.values()], ignore_index=True)
STEPS.to_csv(HANDOFF / "peer_run_steps.csv", index=False)
print(f"saved analysis/handoff/peer_run_summary.csv {SUM.shape}, analysis/handoff/peer_run_lines.csv {LINES.shape}, analysis/handoff/peer_run_steps.csv {STEPS.shape}")
print(SUM[["city", "n_bus_lines", "trips", "daily_bus_km", "km_per_trip", "annual_x365", "annual_week_mix",
           "published_annual", "ratio_week_mix"]].to_string(index=False))
""")

md(r"""
## 9. File 1 (M18)
- **Madrid:** `reference_date`, `n_bus_lines`, `daily_bus_km` from File 2 (NB1); `fleet_total` and `ze_fleet` from the
  31 Dec 2025 baseline (`analysis/handoff/fleet_baseline.csv`, the same baseline as File 4); grid factor = the fixed 2025 REE factor;
  target year 2030 (Ayuntamiento de Madrid, Aug and Nov 2024; it replaced a 2033 date of 2023); charging model Depot.
- **Peers:** km and lines from the engine (sections 4-6); fleet, zero-emission fleet, target year, charging model and
  grid factor from `evidence/tables/peers.csv` (sources opened 14-15 Nov 2026).
- `energy_full_bev_mwh_day = daily_bus_km x 1.30 / 1000` for every city. `ze_share_pct = ze_fleet / fleet_total x 100`, one decimal.
- An empty `ze_target_year` means no current official 100% zero-tailpipe commitment was found (Berlin and Paris have clean-only
  targets, which the brief says not to use).
""")
code(r"""
PEERS = pd.read_csv(RESEARCH / "peers.csv", dtype=str, keep_default_na=False)
print(f"loaded evidence/tables/peers.csv  shape {PEERS.shape}  columns {list(PEERS.columns)}")
FB = pd.read_csv(HANDOFF / "fleet_baseline.csv")
print(f"loaded analysis/handoff/fleet_baseline.csv  shape {FB.shape}  columns {list(FB.columns)}")
fleet_md, ze_md = int(FB.n_buses.sum()), int(FB.loc[FB.zero_emission.astype(str) == "True", "n_buses"].sum())
print(f"Madrid baseline 31 Dec 2025: {fleet_md} buses, {ze_md} zero-emission | params.json: "
      f"{PARAMS['RESOLVED']['fleet_baseline_total']} / {PARAMS['RESOLVED']['ze_baseline']}")
GRID_MD = round(PARAMS["RESOLVED"]["ELEC_TCO2_PER_MWH"] * 1000, 1)

MADRID_RESEARCH = {   # Madrid fields that are not in File 2 or the baseline (all V, sources in evidence/tables/announced_plans.csv and depots.csv)
  "ze_target_year": ("2030", "V", "https://diario.madrid.es/blog/notas-de-prensa/el-centro-de-operaciones-de-carabanchel-de-emt-madrid-un-referente-en-la-electrificacion-del-transporte-publico/",
                     "'en 2030 toda la flota sera cero emisiones' (26 Aug 2024); restated 18 Nov 2024; replaces 2033 (Aug 2023)"),
  "charging_model": ("Depot", "D", "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-instalara-114-pantografos-para-electrificar-el-centro-de-operaciones-de-sanchinarro/",
                     "all EMT charging points are at depots (plugs, and 114 depot pantographs contracted Mar 2026); no terminus charging found"),
}
MADRID_URLS = [CITIES["Madrid"]["url"], PARAMS["RAW_FILES"]["fleet"][1], "https://www.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2",
               MADRID_RESEARCH["ze_target_year"][2], MADRID_RESEARCH["charging_model"][2]]

def research(city, field):
    x = PEERS[(PEERS.city == city) & (PEERS.field == field)]
    assert len(x) == 1, (city, field)
    return x.iloc[0]

COLS = ["city", "operator", "reference_date", "n_bus_lines", "daily_bus_km", "fleet_total", "ze_fleet", "ze_share_pct",
        "fleet_data_year", "ze_target_year", "charging_model", "energy_full_bev_mwh_day", "grid_co2_g_kwh", "source_urls"]
rows, EVID = [], []
def ev(city, field, value, cls, src, note=""):
    EVID.append(dict(city=city, field=field, value=value, class_=cls, source=src, note=note))

ref = pd.Timestamp(REF_DATE).strftime("%Y-%m-%d")
# Madrid
km_md = round(float(F2.daily_km.sum()), 2)
rows.append(dict(city="Madrid", operator=CITIES["Madrid"]["operator"], reference_date=ref, n_bus_lines=len(F2), daily_bus_km=km_md,
                 fleet_total=fleet_md, ze_fleet=ze_md, fleet_data_year=2025, ze_target_year=MADRID_RESEARCH["ze_target_year"][0],
                 charging_model=MADRID_RESEARCH["charging_model"][0], grid_co2_g_kwh=GRID_MD, source_urls=";".join(MADRID_URLS)))
ev("Madrid", "n_bus_lines / daily_bus_km", f"{len(F2)} / {km_md}", "D", "files/File_2.csv (NB1, EMT GTFS 18 Nov 2026)")
ev("Madrid", "fleet_total / ze_fleet", f"{fleet_md} / {ze_md}", "D", "handoff/fleet_baseline.csv (EMT fleet history, 31 Dec 2025)")
ev("Madrid", "grid_co2_g_kwh", GRID_MD, "V", PARAMS["RESOLVED"]["ELEC_TAG"])
for f, (v_, c_, u_, n_) in MADRID_RESEARCH.items(): ev("Madrid", f, v_, c_, u_, n_)
# peers
for c in ["Helsinki", "Berlin", "Brussels", "Paris"]:
    r = RES[c]; urls = [CITIES[c]["url"]]
    rec = {f: research(c, f) for f in ["operator", "fleet_total", "ze_fleet", "fleet_data_year", "ze_target_year", "charging_model", "grid_co2_g_kwh"]}
    for f, x in rec.items():
        urls += [u for u in x.source_url.split(";") if u]
        ev(c, f, x.value, x["class"], x.source_url, x.notes[:160])
    ev(c, "n_bus_lines / daily_bus_km", f"{r['lines'].line.nunique()} / {r['trips'].km.sum():.2f}", "D" if c != "Paris" else "P",
       CITIES[c]["url"], "M17 engine on the frozen feed" + (" ; reading B route list (proxy perimeter)" if c == "Paris" else ""))
    rows.append(dict(city=c, operator=CITIES[c]["operator"], reference_date=ref, n_bus_lines=r["lines"].line.nunique(),
                     daily_bus_km=round(r["trips"].km.sum(), 2), fleet_total=int(rec["fleet_total"].value),
                     ze_fleet=int(rec["ze_fleet"].value), fleet_data_year=int(rec["fleet_data_year"].value),
                     ze_target_year=rec["ze_target_year"].value, charging_model=rec["charging_model"].value,
                     grid_co2_g_kwh=float(rec["grid_co2_g_kwh"].value), source_urls=";".join(dict.fromkeys(urls))))
F1 = pd.DataFrame(rows)
F1["ze_share_pct"] = (F1.ze_fleet / F1.fleet_total * 100).round(1)
F1["energy_full_bev_mwh_day"] = (F1.daily_bus_km * FIXED["kwh_per_km_benchmark"] / 1000).round(3)
F1["ze_target_year"] = pd.to_numeric(F1.ze_target_year.replace("", np.nan)).astype("Int64")
F1 = F1[COLS]
F1.to_csv(FILES / "File_1.csv", index=False, encoding="utf-8")
EV = pd.DataFrame(EVID).rename(columns={"class_": "class"})
EV.to_csv(HANDOFF / "file1_field_evidence.csv", index=False)
print(f"\nsaved analysis/files/File_1.csv {F1.shape} and analysis/handoff/file1_field_evidence.csv {EV.shape}")
print(F1.drop(columns=["source_urls"]).to_string(index=False))
print("\nevidence class per city and field:")
print(EV.pivot_table(index="city", columns="field", values="class", aggfunc="first").fillna("").to_string())
empty = [(r.city, c) for _, r in F1.iterrows() for c in COLS if pd.isna(r[c]) or r[c] == ""]
print("\nempty fields (no defensible estimate, left empty, not zero):", empty)
""")

md(r"""
## 10. Normalised comparisons (supplementary, not part of File 1)
Three ratios put the cities on one scale:
- **km per bus per day** = daily_bus_km / fleet_total. A network average over the whole fleet, reserve included. It is not a duty
  length, so it can only say whether range is a plausible limit on average, not for the longest duties.
- **zero-emission share against target year**: share at end 2025 and the yearly gain in percentage points needed to reach 100% by the target.
- **full-electric battery energy per bus per day** = energy_full_bev_mwh_day / fleet_total, against what one 100 kW depot charger
  can put into a battery in the 7-hour window at 90% efficiency (630 kWh).
""")
code(r"""
N = F1[["city", "daily_bus_km", "fleet_total", "ze_share_pct", "ze_target_year", "energy_full_bev_mwh_day"]].copy()
N["km_per_bus_day"] = (N.daily_bus_km / N.fleet_total).round(1)
N["kwh_per_bus_day"] = (N.energy_full_bev_mwh_day * 1000 / N.fleet_total).round(1)
N["years_to_target"] = N.ze_target_year - 2025
N["pp_per_year_needed"] = ((100 - N.ze_share_pct) / N.years_to_target).round(1)
NIGHT_KWH = FIXED["charger_kw"] * FIXED["charge_hours"] * FIXED["charge_eff"]
N["share_of_night_charge_pct"] = (N.kwh_per_bus_day / NIGHT_KWH * 100).round(0)
N["range_used_std_pct"] = (N.km_per_bus_day / FIXED["range_km_std"] * 100).round(0)
print(N.drop(columns=["daily_bus_km", "energy_full_bev_mwh_day"]).to_string(index=False))
print(f"\none 100 kW charger, 7 h, 90%: {NIGHT_KWH:.0f} kWh into the battery per night")
print("Madrid zero-emission pace needed for 2030:", N.loc[N.city == "Madrid", "pp_per_year_needed"].iloc[0], "points a year")

import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
col = ["#1f4e79" if c == "Madrid" else "#8aa9c7" for c in N.city]
ax[0].bar(N.city, N.km_per_bus_day, color=col)
ax[0].axhline(FIXED["range_km_art"], ls="--", c="#b55", lw=1); ax[0].axhline(FIXED["range_km_std"], ls="--", c="#555", lw=1)
ax[0].text(4.45, FIXED["range_km_std"] + 4, "range 12 m (300 km)", ha="right", fontsize=8)
ax[0].text(4.45, FIXED["range_km_art"] + 4, "range 18 m (240 km)", ha="right", fontsize=8, color="#b55")
ax[0].set_title("Scheduled km per bus per day (fleet average)"); ax[0].set_ylim(0, 330)
for i, v in enumerate(N.km_per_bus_day): ax[0].text(i, v + 4, f"{v:.0f}", ha="center", fontsize=9)
for i, r in N.iterrows():
    y = r.ze_target_year if pd.notna(r.ze_target_year) else 2041
    ax[1].scatter(y, r.ze_share_pct, s=90, color=col[i], marker="o" if pd.notna(r.ze_target_year) else "x")
    ax[1].annotate(r.city, (y, r.ze_share_pct), textcoords="offset points", xytext=(6, 4), fontsize=9)
ax[1].set_xticks([2030, 2035, 2041]); ax[1].set_xticklabels(["2030", "2035", "no ZE target"])
ax[1].set_xlim(2028, 2043); ax[1].set_ylim(0, 60)
ax[1].set_title("Zero-emission share end 2025 vs target year"); ax[1].set_ylabel("% of fleet")
ax[2].bar(N.city, N.kwh_per_bus_day, color=col); ax[2].axhline(NIGHT_KWH, ls="--", c="#555", lw=1)
ax[2].text(4.45, NIGHT_KWH - 30, "one 100 kW charger, 7 h (630 kWh)", ha="right", fontsize=8)
ax[2].set_title("Full-electric battery kWh per bus per day (1.30 kWh/km)"); ax[2].set_ylim(0, 700)
for i, v in enumerate(N.kwh_per_bus_day): ax[2].text(i, v + 8, f"{v:.0f}", ha="center", fontsize=9)
fig.suptitle(f"Benchmark on {pd.Timestamp(REF_DATE):%d %b %Y} (supplementary; fleet average, not duty level)", fontsize=11)
fig.tight_layout(); fig.savefig(HANDOFF / "nb3_benchmark_chart.png", dpi=150)
print("saved analysis/handoff/nb3_benchmark_chart.png"); plt.show()
""")

md(r"""
### What the comparison says for the three-step story
- **H1 (range).** Fleet-average km per bus per day stays below the 240 km articulated range in all five cities. This supports H1
  only at network level: the average hides the longest duties, which NB1 tests line by line. Brussels and Berlin add terminus charging for long or
  articulated duties, which qualifies H1 rather than contradicts it.
- **H2 (power).** The average battery need per bus is well under one charger's night output, so energy per bus is not the issue;
  the issue is how many buses charge at once at a depot. That is what the peers report (lessons below).
- **H3 (timing).** No peer with a zero-emission target has a date before 2035. Madrid's 2030 is the earliest of the five and needs the
  fastest yearly gain in zero-emission share.
""")
code(r"""
print(N[["city", "km_per_bus_day", "range_used_std_pct", "kwh_per_bus_day", "share_of_night_charge_pct",
         "ze_share_pct", "ze_target_year", "pp_per_year_needed"]].to_string(index=False))
print("\nH1 check: max fleet-average km per bus per day =", N.km_per_bus_day.max(), "<", FIXED["range_km_art"], "->",
      "consistent with H1 (network level only)" if N.km_per_bus_day.max() < FIXED["range_km_art"] else "H1 weakened")
""")

md(r"""
## 11. Lessons for Madrid
From `evidence/tables/peer_lessons.csv` (20 lessons, sources opened 14-15 Nov 2026). The table keeps the lessons that bear on one step of our
story, with the effect on it (supports or qualifies), the source and the limits of the transfer to Madrid.
""")
code(r"""
LES = pd.read_csv(RESEARCH / "peer_lessons.csv", dtype=str, keep_default_na=False)
print(f"loaded evidence/tables/peer_lessons.csv  shape {LES.shape}  columns {list(LES.columns)}")
STORY = {  # row in peer_lessons.csv -> (story step, effect)
    1: ("H1", "supports: overnight depot charging is the rule"),
    7: ("H1", "qualifies: terminus charging added for articulated / long lines"),
    11: ("H1", "qualifies: articulated buses use mixed charging"),
    3: ("H1", "qualifies: terminus chargers cost ~10x and a year of lead time"),
    2: ("H2", "supports: grid connection takes 6 months to 5 years"),
    5: ("H2", "supports: depots, not buses, set the pace"),
    8: ("H2", "supports: load management is part of depot design"),
    12: ("H2", "supports: buses cannot all charge at once"),
    16: ("H2", "supports: 10-15 MW per depot agreed with the distributor"),
    18: ("H2", "supports: smart charging rolled out depot by depot"),
    6: ("H3", "supports: a 2030 target slipped to 2035"),
    15: ("H3", "supports: converting a depot in service took ~3 years"),
    10: ("H3", "supports: convert one depot fully, then the next"),
    13: ("H3", "supports: replace buses at end of life; bridge fleet carries the gap"),
}
L = LES.loc[list(STORY)].copy()
L.insert(0, "step", [STORY[i][0] for i in L.index]); L.insert(1, "effect", [STORY[i][1] for i in L.index])
L = L.sort_values(["step", "city"])
L[["step", "effect", "city", "lesson", "source_url", "limits"]].to_csv(HANDOFF / "nb3_lessons.csv", index=False)
with pd.option_context("display.max_colwidth", 90):
    print(L[["step", "city", "effect", "lesson"]].to_string(index=False))
print("\nsources and limits:")
for _, r in L.iterrows():
    print(f"- [{r.step}] {r.city}: {r.source_url.split(';')[0]}\n    limits: {r.limits[:200]}")
print(f"\nsaved analysis/handoff/nb3_lessons.csv {L.shape}")
""")

md(r"""
## 12. File 1 read back from disk and checks
The file is read as saved. The cell prints columns, types, rows and the first 10 rows, then the checks named in the workmap.
""")
code(r"""
chk = pd.read_csv(FILES / "File_1.csv")
print("columns:", list(chk.columns)); print(chk.dtypes.to_string()); print("rows:", len(chk))
with pd.option_context("display.max_colwidth", 40):
    print(chk.head(10).to_string(index=False))
F2c = pd.read_csv(FILES / "File_2.csv"); FBc = pd.read_csv(HANDOFF / "fleet_baseline.csv")
m = chk.set_index("city").loc["Madrid"]
def check(name, a, b, ok): print(f"{'PASS' if ok else 'FAIL'}  {name}: {a} vs {b}")
check("Madrid daily_bus_km = sum of File 2 daily_km", m.daily_bus_km, round(F2c.daily_km.sum(), 2), abs(m.daily_bus_km - F2c.daily_km.sum()) < 0.01)
check("Madrid n_bus_lines = File 2 row count", m.n_bus_lines, len(F2c), m.n_bus_lines == len(F2c))
check("Madrid fleet_total = 31 Dec 2025 baseline", m.fleet_total, FBc.n_buses.sum(), m.fleet_total == FBc.n_buses.sum())
zb = FBc.loc[FBc.zero_emission.astype(str) == "True", "n_buses"].sum()
check("Madrid ze_fleet = baseline zero-emission buses", m.ze_fleet, zb, m.ze_fleet == zb)
check("Madrid reference_date = File 2 date (params GTFS_DATE)", m.reference_date, pd.Timestamp(PARAMS["GTFS_DATE"]).strftime("%Y-%m-%d"),
      m.reference_date == pd.Timestamp(PARAMS["GTFS_DATE"]).strftime("%Y-%m-%d"))
check("Madrid grid factor = fixed 2025 REE factor (g/kWh)", m.grid_co2_g_kwh, GRID_MD, m.grid_co2_g_kwh == GRID_MD)
check("column names and order = brief", list(chk.columns) == COLS, "", list(chk.columns) == COLS)
check("five cities, one row each", sorted(chk.city), "", sorted(chk.city) == sorted(["Madrid", "Helsinki", "Berlin", "Brussels", "Paris"]))
e = (chk.daily_bus_km * 1.30 / 1000 - chk.energy_full_bev_mwh_day).abs().max()
check("energy_full_bev_mwh_day = daily_bus_km x 1.30 / 1000 (max abs gap)", round(e, 4), 0.0005, e <= 0.0005)
s = (chk.ze_fleet / chk.fleet_total * 100 - chk.ze_share_pct).abs().max()
check("ze_share_pct = ze_fleet / fleet_total x 100 (max abs gap)", round(s, 3), 0.05, s <= 0.05)
check("source_urls populated in every row", int(chk.source_urls.fillna("").str.len().gt(0).sum()), len(chk), chk.source_urls.notna().all())
check("no zero in place of a missing value", int((chk.drop(columns=["city"]).astype(str) == "0").sum().sum()), 0,
      (chk.drop(columns=["city"]).astype(str) == "0").sum().sum() == 0)
raw = (FILES / "File_1.csv").read_text(encoding="utf-8").splitlines()
print("ze_target_year reads back as float only because two cells are empty; raw text values:",
      [l.split(",")[0] + "=" + pd.read_csv(FILES / "File_1.csv", dtype=str, keep_default_na=False).set_index("city").loc[l.split(",")[0], "ze_target_year"] for l in raw[1:]])
print("empty by design:", chk.loc[chk.ze_target_year.isna(), "city"].tolist(), "ze_target_year (no 100% zero-tailpipe target found)")
""")

nb = nbf.v4.new_notebook()
nb.cells = cells
nb.metadata["kernelspec"] = {
    "name": "python3",
    "display_name": "Python 3",
    "language": "python",
}
nb.metadata["language_info"] = {"name": "python"}
OUT.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, OUT)
print("wrote", OUT, "cells:", len(cells))
