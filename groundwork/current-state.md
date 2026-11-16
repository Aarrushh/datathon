# Current state

> Facts about the code as it is today, each backed by path:line evidence. Written by Groundwork, confirmed by the user.

## Overview
The project is a datathon entry: a plan to electrify the bus network of EMT Madrid (AGENTS.md:3-4). The work is built in four stages called gates: A Evidence, B Lines, C Depots and roadmap, D Benchmark and integration (pipeline/codex/README.md:8-13). Each gate has builder scripts that download data or generate a notebook, and a separate reviewer that re-checks the results and writes a GO or STOP verdict (pipeline/codex/README.md:70-71). The data moves in one direction: raw downloads, then research tables, then four generated notebooks (NB1-NB4), then four mandatory CSV files (File_1-4), then a simulation web page, a report and a pitch deck. All four gates currently have a passing verdict (pipeline/gates/GATE_A.verdict.json:2, GATE_B.verdict.json:4, GATE_C.verdict.json:4, GATE_D.verdict.json:4).

## Stack and entry points
Python 3.12 in `pipeline/.venv`, installed with uv (pipeline/.venv/pyvenv.cfg; AGENTS.md:41-42), plus two JavaScript files run with Node. There is no requirements file; the package list exists only as prose (pipeline/workflow/madrid-gated-build.js:31).

How the project is run:
- **Gate runner:** `node pipeline/codex/handoff.mjs status | run <A|B|C|D|next> | build | lock | unlock | import-result` (pipeline/codex/handoff.mjs:5-15). `run` starts one Codex agent per task file (handoff.mjs:218-243) and does one repair pass if a verdict fails (handoff.mjs:298-304).
- **Claude workflow:** `pipeline/workflow/madrid-gated-build.js` defines every gate's prompts and runs builders, then a gate check, then at most one repair (madrid-gated-build.js:371-409).
- **Notebook builders:** `pipeline/.venv/Scripts/python.exe -I pipeline/scripts/nb1_build.py` (also `nb2_depots_build.py`, `nb2_roadmap_build.py`, `nb3_build.py`, `nb4_build.py`). Each one writes an `.ipynb` file. The notebook is then executed with `python -m nbconvert --to notebook --execute --inplace` (pipeline/scripts/nb4_build.py:3-5; pipeline/scripts/nb2_roadmap_build.py:5-7; madrid-gated-build.js:49).
- **Simulation page:** `python -I pipeline/presentation/build_simulation.py` writes `pipeline/output/Madrid_Simulation.html` (build_simulation.py:30,254-256).
- **Report:** `python -I pipeline/report/build_report.py` writes `Analytical_Report_draft.md` and `.html` (build_report.py:86,120).
- **Pitch deck:** `python -I pipeline/pitch/build_deck.py` writes `pipeline/pitch/pitch_deck.html` (build_deck.py:400-401).
- **Research and check scripts:** each is run on its own as `python -I pipeline/scripts/<name>.py`, with usage in its docstring (for example pipeline/scripts/depots_fetch.py:5-6).
- **Outside pipeline/:** `tmp/pdfs/build_guide.py` writes the team guide PDF (build_guide.py:11,27) and `node tmp/worksheet-build/build.mjs` writes `outputs/six-team-worksheet` (build.mjs:4).
- **Retired:** `pipeline/presentation/build_prototype.py` stops immediately with "Superseded by build_simulation.py" (build_prototype.py:18).

## Module map
| Path | What it does | Used by |
|---|---|---|
| `AGENTS.md` | Rules for coding agents and the start procedure (AGENTS.md:8-15) | Any agent |
| `.plans/madrid-transition-workmap-spec.md` | The agreed design and the list of deliverables (spec:9-18) | Agents (AGENTS.md:14) |
| `tmp/pdfs/brief.txt` | The official brief as text; overrides everything else (AGENTS.md:14-15) | Agents |
| `EMT_lines_buses1.ipynb` (root) | The team's original notebook; read-only (AGENTS.md:39-40) | `nb1_build.py` reads it (nb1_build.py:12) |
| `FINAL BUSSES DATASET.csv` (root) | The original notebook's line table | `rf_build_tables.py:282`, `rf_findings_numbers.py:104` |
| `vehicles.csv` (root) | EMT fleet register; copied to `pipeline/data_raw/fleet/` (src_madrid_sources.py:79,141) | NB1 reads the copy (nb1_build.py:106) |
| `pipeline/codex/handoff.mjs` | Gate runner command line (handoff.mjs:5-15) | The user, Codex |
| `pipeline/codex/gates.json`, `verdict.schema.json` | Which builders and outputs each gate has; the shape of a verdict (gates.json:1-142; verdict.schema.json:126-137) | `handoff.mjs:31-32` |
| `pipeline/codex/tasks/` | 23 generated prompts, one per builder, check, repair and re-check | `handoff.mjs run` |
| `pipeline/workflow/madrid-gated-build.js` | Source of truth for the prompts; the Claude-side workflow (madrid-gated-build.js:366-412) | Claude Workflow; `handoff.mjs build` (handoff.mjs:65-71) |
| `pipeline/data_raw/` | Raw downloads, one folder per source (26 folders), plus `SOURCES.csv` and fetch logs | Research scripts and notebooks |
| `pipeline/scripts/src_madrid_*` (10) | Gate A: download and profile the Madrid data, pick the reference day, electricity factor (src_madrid_download.py:35-115) | Gate A builders |
| `pipeline/scripts/depots_*` (12) | Gate A: depot research: fetch, geocode, grid nodes, load curves, `depots.csv` (depots_build_tables.py:306-363) | Gate A builders |
| `pipeline/scripts/rf_*` (9) | Gate A: fleet research: emission factors, unit costs, fleet history (rf_build_tables.py:368-953) | Gate A builders |
| `pipeline/scripts/peers_*` (14) | Gate A: peer-city research: downloads, `peers.csv`, lessons (peers_build_tables.py:140-465) | Gate A builders |
| `pipeline/research/` | Gate A evidence tables and notes (about 50 files) | Notebook builders, check scripts |
| `pipeline/scripts/nb1_build.py` | Generates NB1 (lines and fleet) (nb1_build.py:1040) | Gate B |
| `pipeline/scripts/nb2_depots_build.py`, `nb2_roadmap_build.py` | Generate NB2 (depots, then roadmap) in the same notebook file (nb2_depots_build.py:899; nb2_roadmap_build.py:1011) | Gate C |
| `pipeline/scripts/nb3_build.py`, `nb3_engine_src.py` | Generate NB3 (peer benchmark) (nb3_build.py:8,523) | Gate D |
| `pipeline/scripts/nb4_build.py` | Generates NB4 (cross-file checks and day simulation) (nb4_build.py:13,884) | Gate D |
| `pipeline/notebooks/` | The four generated and executed notebooks NB1-NB4 | Check scripts |
| `pipeline/handoff/` (+ `sim/`, `params.json`) | Tables passed from one notebook to the next; model parameters (nb1_build.py:955-976) | NB2-NB4, simulation, pitch |
| `pipeline/files/File_1-4.csv` | The mandatory output files (nb3_build.py:372; nb2_roadmap_build.py:892-893) | Simulation, report, pitch, check scripts |
| `pipeline/scripts/check_A..D_*` (27) | Independent reviewer scripts, one family per gate | Gate-check agents |
| `pipeline/gates/` | Gate briefs, verdicts, `STORY.md`, assumptions register, citation audits | `handoff.mjs status`, `build_report.py` |
| `pipeline/presentation/build_simulation.py` + `template.html` | Builds the simulation web page (build_simulation.py:254-256) | The user |
| `pipeline/report/build_report.py` + `report_body.md` | Builds the report draft (build_report.py:84-120) | The user |
| `pipeline/pitch/build_deck.py` | Builds the pitch deck page (build_deck.py:400-401) | The user |
| `output/`, `outputs/`, `tmp/` (root) | Earlier side products: team guide PDF, kickoff page, workmap page, prototype simulation, team worksheet, scratch build files | See Unsure |

## Data flow
```mermaid
flowchart LR
  ROOT["Root files: EMT_lines_buses1.ipynb, vehicles.csv, FINAL BUSSES DATASET.csv"] --> RAW
  WEB["Public websites and open-data APIs"] --> FETCH["Fetch scripts: src_madrid_download, depots_fetch, rf_fetch, peers_download"]
  FETCH --> RAW["pipeline/data_raw/ (one folder per source)"]
  RAW --> TABLES["Table builders: src_madrid_profile, rf_build_tables, depots_build_tables, peers_build_tables"]
  TABLES --> RESEARCH["pipeline/research/ (evidence tables)"]
  ROOT --> NB1
  RAW --> NB1["NB1 lines and fleet"]
  RESEARCH --> NB1
  NB1 --> HANDOFF["pipeline/handoff/ (lines_core, duties, fleet, params.json)"]
  HANDOFF --> NB2["NB2 depots and roadmap"]
  RESEARCH --> NB2
  NB2 --> F234["File_2, File_3, File_4"]
  NB2 --> HANDOFF
  RAW --> NB3["NB3 peer benchmark"]
  F234 --> NB3
  NB3 --> F1["File_1"]
  F1 --> NB4["NB4 cross-file checks and day simulation"]
  F234 --> NB4
  HANDOFF --> NB4
  NB4 --> SIM["pipeline/handoff/sim/"]
  F1 --> HTML["Madrid_Simulation.html"]
  F234 --> HTML
  SIM --> HTML
  F1 --> REPORT["Analytical report draft"]
  F234 --> DECK["Pitch deck"]
  SIM --> DECK
  ASSUME["gates/assumptions/*.csv"] --> REG["assumptions_register.csv"]
  REG --> HTML
  REG --> REPORT
```

Evidence for the steps:
1. Fetch scripts download into `pipeline/data_raw/<source>/` (src_madrid_download.py:35-115; depots_fetch.py:69-122; peers_download.py:25).
2. Table builders write research tables (src_madrid_profile.py:175-420; rf_build_tables.py:368-953; depots_build_tables.py:306-363; peers_build_tables.py:140-465).
3. NB1 reads the original notebook, raw data and research tables (nb1_build.py:12,103-118) and writes the handoff tables and `params.json` (nb1_build.py:964-976).
4. NB2 part 1 reads the handoff and depot research tables (nb2_depots_build.py:102,130-136) and writes depot tables (nb2_depots_build.py:797-800).
5. NB2 part 2 reads unit costs and fleet tables (nb2_roadmap_build.py:82,381-382) and writes File_2, File_3, File_4 (nb2_roadmap_build.py:892-893).
6. NB3 reads peer feeds, `File_2.csv` and `peers.csv` (nb3_build.py:131,266,314) and writes `File_1.csv` (nb3_build.py:372).
7. NB4 reads File_1-4 and the handoff tables (nb4_build.py:104-108,374-382) and writes the simulation tables (nb4_build.py:336,617-619,661).
8. The simulation page reads File_1-4, the handoff and sim tables and the register (build_simulation.py:98-194) and writes the HTML (build_simulation.py:254-256).
9. The report reads `report_body.md`, the register and File_1 (build_report.py:39-41,84). The pitch deck reads File_1-4, `fleet_ledger_capex` and `sim_summary` (build_deck.py:22-27).
10. The assumptions register is merged from per-stage files by the gate check scripts (check_A_register.py:55; check_B_register.py:46; check_C_register.py:80; check_D_register.py:66).

## External services and storage
Storage is files only: CSV, JSON, GeoJSON, notebooks and HTML on disk. There is no database.

Websites and APIs contacted by the fetch scripts and notebooks (names only):
- **Madrid:** datos.emtmadrid.es, the EMT GTFS server, datos.madrid.es, apidatos.ree.es, api.esios.ree.es, crtm.es, bocm.es, comunidad.madrid, madrid.es.
- **Official records:** contrataciondelestado.es, boe.es, ted.europa.eu, cnmc.es, miteco.gob.es.
- **Grid operators:** i-de.es, ufd.es, iberdrola.com.
- **Maps and encyclopedias:** OpenStreetMap (Nominatim, Overpass), es.wikipedia.org.
- **Peer cities:** HSL (Helsinki), VBB and BVG (Berlin), STIB (Brussels), IDFM (Paris), transport.data.gouv.fr.
- **Grid emissions:** EEA, Ember.

Credentials: none found in the code. No API key, token or environment-variable lookup appears in pipeline code (src_madrid_sources.py:46 "REData API, no token"; rf_fetch.py:8 "No login, no API key"). The gate runner starts the `codex exec` command with network access on (handoff.mjs:219-230).

## Tests and tooling
- **No standard test suite.** No pytest or unittest files exist, and pytest is not installed.
- **27 check scripts** in `pipeline/scripts/check_*.py`, written by each gate's reviewer: A (10, evidence), B (6, lines), C (5, depots and roadmap), D (6, benchmark and integration). They re-compute results independently (check_B_lines.py:1-2 "does not import the builder").
- **How they report:** they print what they find. None of them exits with an error code, so a person or agent reading the printed output decides pass or fail. Some print PASS/FAIL lines (check_C_files.py:16-17,135; check_D_file1.py:8-10; check_D_sim.py:10-12). The only hard stops are uniqueness checks (check_B_register.py:45; check_C_register.py:79; check_D_register.py:65).
- **Gate records:** `pipeline/gates/GATE_{A..D}.md` and `GATE_{A..D}.verdict.json`, all with `"pass": true`. A gate fails only on a blocking problem: a mandatory output missing, a fixed parameter not respected, a cross-file check failing, an unsupported number presented as fact, or a notebook that did not execute (pipeline/codex/tasks/A_check.md:39).
- **Notebooks:** NB1-NB4 are generated. The logic lives as Python text inside the builder scripts and runs inside the notebooks (nb1_build.py:1-13). They are validated by `check_B_notebook.py`, `check_C_notebook.py`, `check_D_notebooks.py` and NB4's own printed cross-file checks.
- **Linters, type checkers, formatters, CI:** none configured. No pyproject.toml, requirements file, pre-commit config or `.github/` folder exists.
- **Parameters:** model parameters are written by NB1 into `pipeline/handoff/params.json` (nb1_build.py:174-183). Some values are also repeated inside individual scripts, for example depot "today" MW values hardcoded in build_deck.py:36.

## Unsure
- `2nd Project BNPP (2).html` and `P5_01_jupyternotebook (2) (1).html` in the root: no code refers to them. Their purpose is unknown.
- The root CO2 CSV (`Emisiones y factor...csv`): no script reads it; a research note says not to use it for the mandatory factor (pipeline/research/electricity_factor.md:95-96).
- Whether the root `vehicles.csv` is used directly anywhere, apart from being copied into `pipeline/data_raw/fleet/`.
- Which script builds `output/presentation/Madrid_Team_Kickoff.html` and `output/workmap/Madrid_Workmap.html`.
- Who runs `tmp/pdfs/build_guide.py` and `tmp/worksheet-build/build.mjs`, and whether `output/`, `outputs/` and `tmp/` are still needed.
- What produces the report PDF and `pipeline/report/img/k1-k4.png`, and the PNGs in `pipeline/pitch/img/`. No generating script was found.
- Who writes the assumptions files for nb1-lines, nb2-depots, nb3-benchmark and nb4-simulation. No writer was found in the code (possibly written directly by agents).
- Who downloaded the Ember grid CSV. The URL is recorded (peers_build_tables.py:70,131) but no script downloads it.
- The exact command that launches `pipeline/workflow/madrid-gated-build.js`. It is not in the code.
- Whether `nbclient` is used directly. It is installed, but only `nbconvert` calls were seen.
- The STIB (Brussels) feed comes through an Azure API-management URL (nb3_build.py:100) and the code sends no key; whether it needs one is not verified.

## Walkthroughs
<!-- One "### W-n: <feature>" per walkthrough. One step per bullet, with path:line. -->

### W-1: File_2.csv (one row per bus line)
File_2 has 234 lines and 11 columns: line_id, daily_km, peak_buses, km_per_bus_day, bus_type, energy_kwh_bus_day, charging_strategy, depot_name, priority_rank, electrification_year, co2_avoided_t_year (pipeline/scripts/nb2_roadmap_build.py:864-865).
- **Start, NB1 builder.** `nb1_build.py` reads the team's original notebook and extends it into NB1 (pipeline/scripts/nb1_build.py:15).
- **Timetable in.** NB1 opens the EMT timetable feed (GTFS zip) from `pipeline/data_raw/` (pipeline/scripts/nb1_build.py:238).
- **Reference dates.** `daily_km` uses the timetable reference date; `peak_buses` uses the bus-supply date, marked as a stand-in (pipeline/scripts/nb1_build.py:260-261).
- **Bus type.** Every line starts as Standard; researched articulated lines and a demand-based proxy switch some to Articulated (pipeline/scripts/nb1_build.py:561-566,585-587).
- **Energy.** `km_per_bus_day = daily_km / peak_buses`, then `energy_kwh_bus_day = km_per_bus_day x 1.30 or 1.85` (pipeline/scripts/nb1_build.py:654-660).
- **Charging strategy.** A rule decides Depot or Opportunity charging per line (pipeline/scripts/nb1_build.py:678).
- **CO2 avoided.** `co2_avoided_t_year = CNG tonnes - electric tonnes` per line (pipeline/scripts/nb1_build.py:706).
- **Hand over.** NB1 saves `lines_core.csv` and the other tables into `pipeline/handoff/` (pipeline/scripts/nb1_build.py:953-964).
- **Depot, NB2 part 1.** NB2 loads `lines_core.csv`, `duties.csv` and the researched `depots.csv` (pipeline/scripts/nb2_depots_build.py:130-133) and gives each line one depot: least empty running, capped by depot size (pipeline/scripts/nb2_depots_build.py:200,231).
- **Rank, NB2 part 2.** Lines are ordered depot by depot, by CO2 avoided per euro, and numbered as `priority_rank` (pipeline/scripts/nb2_roadmap_build.py:244-249).
- **Year.** Each line gets an `electrification_year`; lines already zero-emission get 2025 (pipeline/scripts/nb2_roadmap_build.py:328-329).
- **Assemble and save.** NB1's columns are joined with depot, rank and year (pipeline/scripts/nb2_roadmap_build.py:870-871) and saved as `pipeline/files/File_2.csv` (pipeline/scripts/nb2_roadmap_build.py:892-893).
- **Read back.** The notebook re-reads the saved file and prints its structure (pipeline/scripts/nb2_roadmap_build.py:913-916).
- **Independent check.** The Gate C reviewer script prints PASS or FAIL per rule on Files 2-4 (pipeline/scripts/check_C_files.py:16-17).

### W-2: The simulation web page (Madrid_Simulation.html)
- **Start.** `python -I pipeline/presentation/build_simulation.py`; the output path is set to `pipeline/output/Madrid_Simulation.html` (pipeline/presentation/build_simulation.py:29-30).
- **Four files in.** It reads File_1 to File_4 as they are (pipeline/presentation/build_simulation.py:98-101).
- **Settings in.** It reads `handoff/params.json` (pipeline/presentation/build_simulation.py:104).
- **The moving day.** It reads every vehicle duty of the reference weekday from NB4 (`sim/duty_timeline.json`) and the route shapes (pipeline/presentation/build_simulation.py:133-134).
- **Battery and depot load.** It reads which duties run short of battery (pipeline/presentation/build_simulation.py:143) and the depot night load per scenario, year and charging mode (pipeline/presentation/build_simulation.py:174).
- **Assumptions.** It reads the assumptions register, for counts only (pipeline/presentation/build_simulation.py:13,194).
- **Pack.** Everything is put into one data object called `pack`, including the four files unchanged (pipeline/presentation/build_simulation.py:204,243).
- **Fill the template.** The pack is written into `template.html` in place of the marker `__PACK__` (pipeline/presentation/build_simulation.py:254).
- **Save.** The finished page is written as a single HTML file (pipeline/presentation/build_simulation.py:256).
- **Views.** The template holds the map and labelled sections "View ii · File 3", "View iii · File 1", "View iv · File 4" and File_2 as a table (pipeline/presentation/template.html:186,270,281,294,319).
- **Independent check.** The Gate D reviewer script checks the NB4 simulation tables against File 2 and File 3 (pipeline/scripts/check_D_sim.py:1,14).

### W-3: Where the decisions are made (rules, settings and assumptions)
Evidence tags used in the project: V verified from a source, D derived from data, P proxy, A assumption (AGENTS.md:33-35).
- **Fixed by the brief.** Standard bus 1.30 kWh/km, 300 km range, 615,000 EUR; articulated 1.85 kWh/km, 240 km, 800,000 EUR; 100 kW chargers; charging window 23:00-06:00 (7 hours); 90 % efficiency; 365 days (pipeline/handoff/params.json:52,70-77; AGENTS.md:36-38).
- **Which day.** Timetable date 18 Nov 2026; bus-supply date 30 Sep 2026, chosen as the latest same-weekday date of the same day type; fleet baseline 31 Dec 2025 (pipeline/handoff/params.json:4-7).
- **Emission factors.** Electricity 0.108 t CO2 per MWh (REE, 2025) and gas 2.787 kg CO2e per kg (MITECO, 2025), both tagged V (pipeline/handoff/params.json:134).
- **Bus type per line.** Default Standard (tag A); switched to Articulated from research, or by a proxy that ranks lines by passengers per peak bus (tag P) (pipeline/scripts/nb1_build.py:561-566,585-587). Result: 229 Standard, 5 Articulated lines.
- **Charging strategy per line.** Depot if the daily km fit the range; otherwise Opportunity if a top-up of at most 5 minutes at a 360 kW terminal charger covers the shortfall; otherwise Not_feasible (pipeline/scripts/nb1_build.py:668-678). Result: 228 Depot, 6 Opportunity. The 360 kW value is a team choice, not a brief value.
- **Depot per line.** Least empty running, with road distance = straight line x 1.30 (A) and a cap of 10 % above each depot's 2021 share (A) (pipeline/scripts/nb2_depots_build.py:113-115,200,231).
- **Depot power needed.** Unmanaged peak = buses x 100 kW (pipeline/scripts/nb2_roadmap_build.py:939-940); managed peak = night energy spread over 7 hours at 90 % (pipeline/scripts/nb2_roadmap_build.py:219).
- **Ready or Critical.** Ready if the managed peak fits the depot's grid connection; Upgrade if it is at most 1.5 times the connection; Critical above (pipeline/scripts/nb2_depots_build.py:487-498). Result in File_3: Carabanchel and La Elipa Ready; Fuencarral, Entrevías and Sanchinarro Critical.
- **La Elipa.** Closed since 2022; assumed back in 2029; its 20 MW connection is a planned substation, tagged Estimated (pipeline/scripts/nb2_depots_build.py:119).
- **Order of conversion.** Depots are ordered by the year each can be Ready, then by enabling cost per bus (team decision AS-123 in pipeline/gates/assumptions_register.csv); lines inside a depot by CO2 avoided per euro (pipeline/scripts/nb2_roadmap_build.py:244-249).
- **Scenario S0 (business as usual).** Historical pace of 77.2 zero-emission buses a year (2021-2025), adjusted to 70 in 2026 and 65 in 2027 (pipeline/scripts/nb2_roadmap_build.py:394-400).
- **Scenario S1 (100 % by 2030).** Lines may convert in 2026-2030 (pipeline/scripts/nb2_roadmap_build.py:159); the notebook checks the zero-emission share is 100 % from 2030 (pipeline/scripts/nb2_roadmap_build.py:962).
- **Other roadmap settings.** Bus service life 15 years (A) and Critical depots usable from 2028 after reinforcement (A) (pipeline/scripts/nb2_roadmap_build.py:165-166); grid cost per MW is a proxy (P) (pipeline/scripts/nb2_roadmap_build.py:121).
- **Uncertainty.** One-at-a-time sweeps and 1,000 random draws (pipeline/scripts/nb2_roadmap_build.py:756,789).
- **Day simulation.** Usable battery 390 kWh (standard) and 444 kWh (articulated), derived from range x consumption; empty-run speed 20 km/h (A) (pipeline/scripts/nb4_build.py:393,401).
- **Assumptions register.** 167 rows in `pipeline/gates/assumptions_register.csv`: 96 open, 56 tested and holding, 14 decided by the team, 1 tested and failing (service life of 15 years, AS-119).

## Your trace
<!-- The user's own explanation, pasted verbatim. Groundwork never writes this. -->
> Note: on 2026-11-16 the user directed Groundwork to write this up from their spoken explanation ("you don't make up your own ideas, but you expand on my ideas"), see decision D-002. The written-up version comes first; the user's original words are kept below it.

**Written up at my direction:**

The first layer is the lines and the fleet. We start from the fleet Madrid has today: 2,210 buses at the end of 2025, most of them running on gas, 452 already battery-electric and 10 hydrogen. Everything is measured on one reference weekday. For every bus line we look at how far its buses travel in a day, how many buses the line needs out at the same moment (peak buses), how much gas it burns today, and how much electricity and battery charge each bus would need if it were electric.

The brief fixes two types of electric bus, a standard 12 m bus and an articulated 18 m bus, with fixed prices of 615,000 and 800,000 euros. Today the code only gives each line one of those two types. The real makers are already in our research from EMT's contracts (Irizar, Mercedes-Benz, Solaris), but what EMT actually paid per bus and a comparison between makers are not in the project yet, and I want that looked at.

Almost every line can run a full day on one overnight charge. The exceptions are 6 lines that cannot, and they need quick top-ups at the end of the route.

The second layer is the depots, because they have to become overnight charging stations. Each line is given a depot, and for each depot we work out how much power it needs at night and whether its grid connection is big enough. Some depots need their power upgraded: three of the five are Critical. Then we look at what it all costs: buses, chargers, depot works and grid upgrades.

Solar panels are not part of the project today. I want solar explored as a way to supply the extra power the depots need, in one of the notebooks or in the report, and that task has to be delegated to someone.

After the depots comes the timing: which line converts in which year, under two scenarios (carry on at today's pace, or 100 % zero-emission by 2030), and how much CO2 that avoids. Madrid is then compared with Helsinki, Berlin, Brussels and Paris using the same method. One weekday is replayed bus by bus to check that batteries last, depot power holds and the four output files agree. The web page, the report and the pitch show those numbers. Every assumption is logged in a register and a separate reviewer re-checks each stage.

**My original words (verbatim):**

"I would say that the very first layer is that the data comes from, we look at all the possible buses in Madrid. We look at how much they travel, like, in a day, how much electricity they burn, how much battery needs to charge every single one. Uh, And then based on that, which ones are the, like, which ones are the best type of bus to invest in and which type, and then we look at charging costs and what we have to do in terms of power to the charging depots that we have, because you have to convert them into, like, overnight charging stations essentially. um, And that would be like the first step, that we clearly have that entire process mapped out. What types of buses are we going to get, um, and how much is it going to cost, and then what type of, like, what are we thinking in terms of power? Because I know some stations need their power upgraded."

"notice solar panels is not a part of the project, but it's something that should be talked about in terms of exploration in maybe one of the notebooks or the research report. We need to delegate that task to go somewhere."

"add the starting fleet, which they count how many buses the line needs, exceptions, gas used today."

## Confirmed by you
- [x] The module map is correct
- [x] The data flow is correct
- [x] The walkthroughs match how I think it works
