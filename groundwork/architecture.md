# Architecture

> The target shape of the code. Every row is the user's decision.
>
> Draft written by Groundwork on 2026-11-17 because the user said "draft it". It is built from the user's decisions in vision.md, feature-map.md and audit.md. Nothing here is final until the user confirms it at the bottom.

## Layers
<!-- A layer is a folder with one job. At least 2. "Must never": the thing this layer is banned from doing. -->
| ID | Layer | Folder | Owns | Must never |
|---|---|---|---|---|
| L-01 | Settings | `pipeline/settings/` | The one settings file: the brief's fixed values, the reference dates, the CO2 factors and every city-specific input | Calculate a result or read data |
| L-02 | Shared helpers | `pipeline/common/` | One copy of each helper: download, PDF and HTML to text, distance, checksum, finding the project folder, reading and writing tables | Hold analysis logic or any number about Madrid |
| L-03 | Evidence | `pipeline/evidence/` | Downloading public data, the saved raw copies, and the evidence tables with their sources | Run inside a notebook or the story page; write any of the four files |
| L-04 | Analysis | `pipeline/analysis/` | The logic of the four notebooks, one sub-folder per topic (`lines/`, `depots/`, `plan/`, `benchmark/`) plus `integration/` for the cross-checks and day replay; the handoff tables; the four files; the new studies | Download from the internet while running; type in a fixed value; edit another topic's folder |
| L-05 | Register | `pipeline/register/` | The single assumptions register and the one script that merges each topic's assumptions into it | Be edited by hand or written by a check script |
| L-06 | Checks | `pipeline/checks/` | Independent checks, stage verdicts, notebook sign-offs, the brief requirements checklist and the new-person test | Write or change project data; reuse the code it is checking |
| L-07 | Deliverables | `pipeline/deliverables/` | Showing the numbers: `page/` (story page), `report/`, `pitch/` | Calculate a number or type one in |
| L-08 | Run | `pipeline/run/` | The one command that rebuilds everything in order, the agent runner and its task prompts, and the project documents | Contain analysis logic |

## Import rules
<!-- One row per layer. May import: layer IDs, comma-separated, or "-" for none. No cycles. -->
| Layer | May import |
|---|---|
| L-01 | - |
| L-02 | L-01 |
| L-03 | L-01, L-02 |
| L-04 | L-01, L-02 |
| L-05 | L-02 |
| L-06 | L-01, L-02 |
| L-07 | L-01, L-02 |
| L-08 | L-03, L-04, L-05, L-06, L-07 |

Layers that are not allowed to import each other still pass results as tables on disk: Evidence writes tables that Analysis reads, Analysis writes the four files that Deliverables read, and Checks read everything without changing it.

## Layer diagram
```mermaid
flowchart TD
  common["L-02 Shared helpers"] --> settings["L-01 Settings"]
  evidence["L-03 Evidence"] --> settings
  evidence --> common
  analysis["L-04 Analysis"] --> settings
  analysis --> common
  register["L-05 Register"] --> common
  checks["L-06 Checks"] --> settings
  checks --> common
  deliverables["L-07 Deliverables"] --> settings
  deliverables --> common
  run["L-08 Run"] --> evidence
  run --> analysis
  run --> register
  run --> checks
  run --> deliverables
```

## Core interfaces
<!-- The few functions or classes that layers talk through. -->
| Name | Layer | What it does |
|---|---|---|
| `load_settings` | L-01 | Returns the one set of settings: the brief's fixed values, dates, CO2 factors and city inputs |
| `project_root` | L-02 | Finds the project folder on any computer and on Google Colab, so no script holds a personal path |
| `fetch` | L-02 | The only way to download: saves a dated raw copy with its checksum and writes one line to the fetch log |
| `read_table`, `write_table` | L-02 | The only way to read or write an evidence table, a handoff table or one of the four files |
| `pdf_to_text`, `html_to_text`, `distance_km`, `file_checksum` | L-02 | The single copy of each small helper |
| `merge_register` | L-05 | Builds the assumptions register from each topic's assumptions file |
| `check` | L-06 | Records one pass or fail with its detail, and makes the script stop with an error if anything failed |
| `rebuild_all` | L-08 | Runs evidence, the four notebooks, the register, the checks and the deliverables in order |

## Data and state flow
Public data enters through Evidence only: each download is saved as a dated raw copy with a checksum, and turned into evidence tables with their sources. Analysis reads those tables and the settings. The four topics pass handoff tables to each other in one direction: lines, then depots, then the plan; benchmark runs beside them; integration cross-checks the results and replays one day. Analysis writes the four files. Each topic writes its own assumptions, and Register merges them into the single register. Checks read everything and change nothing. Deliverables read only the four files, the day-replay tables and the register, and show them in the story page, the report and the pitch. Everything is stored as files in the shared repository; there is no database.

## Boundaries
<!-- Each external thing (file store, API, database, model service) is wrapped in exactly one module. If there are none: | None | - | - | -->
| External thing | Wrapped in | Layer |
|---|---|---|
| Public websites and open-data APIs | `pipeline/common/fetch.py` | L-02 |
| Tables and files on disk | `pipeline/common/tables.py` | L-02 |
| Google Colab and Google Drive folders | `pipeline/common/paths.py` | L-02 |
| The Codex agent command line | `pipeline/run/handoff.mjs` | L-08 |
| The browser used to print the report PDF and capture images | `pipeline/deliverables/render.py` | L-07 |

## Nuance bans
<!-- Risky or tricky tools that may only be used inside one wrapper. If there are none: | None | - | - | -->
| Tool or pattern | Only allowed in | Why |
|---|---|---|
| Typing a brief value or a CO2 factor as a number in code or text | `pipeline/settings/` | Audit A-01 and A-02: typed copies go out of date |
| Direct web requests (`requests.get`, curl) | `pipeline/common/fetch.py` | Audit A-03 and A-14: many download helpers, and notebooks that silently fetch newer data |
| A path to one person's computer or Drive | `pipeline/common/paths.py` | Audit A-10 and A-26: the project must run on five computers and on Colab |
| Writing the assumptions register | `pipeline/register/merge_register.py` | Audit A-04 and A-16: check scripts must not change what they check |
| Calculating or typing a number that is shown to the jury | `pipeline/analysis/` | Audit A-11, A-12 and A-13: the page, report and pitch must show exactly the data of the four files |

## Config, errors and logging
<!-- One way each. Keep these three rows. -->
| Concern | The one way |
|---|---|
| Config | Every script and notebook calls `load_settings`; there is no other source of settings |
| Errors | A missing input or a failed check stops the run with an error and a plain message; nothing passes silently |
| Logging | Each step prints one plain line saying what it loaded or saved, with row counts, so the executed notebooks show every step to the jury; downloads also go to the fetch log |

## Feature homes
<!-- One row per feature in feature-map.md. Layers: the layer IDs the feature passes through. -->
| Feature | Layers |
|---|---|
| F-01 | L-02, L-03 |
| F-02 | L-01, L-02, L-04 |
| F-03 | L-01, L-02, L-04 |
| F-04 | L-01, L-02, L-04 |
| F-05 | L-01, L-02, L-03, L-04 |
| F-06 | L-01, L-02, L-04 |
| F-07 | L-04 |
| F-08 | L-04 |
| F-09 | L-03, L-04 |
| F-10 | L-03, L-04 |
| F-11 | L-03, L-04 |
| F-12 | L-05 |
| F-13 | L-06 |
| F-14 | L-06 |
| F-15 | L-07 |
| F-16 | L-07 |
| F-17 | L-07 |
| F-18 | L-06 |
| F-19 | L-08 |

## Current to target mapping
<!--
Adopt mode only. Delete this whole section in new mode.
One row per path in current-state.md's module map.
Action: keep | move | split | merge | delete. For delete, Target and Layer are "-".
-->
| Current path | Action | Target | Layer |
|---|---|---|---|
| `AGENTS.md` | keep | `AGENTS.md` | L-08 |
| `.plans/madrid-transition-workmap-spec.md` | move | `pipeline/run/docs/madrid-transition-workmap-spec.md` | L-08 |
| `tmp/pdfs/brief.txt` | move | `pipeline/run/docs/brief.txt` | L-08 |
| `EMT_lines_buses1.ipynb` (root) | keep | `EMT_lines_buses1.ipynb` | L-04 |
| `FINAL BUSSES DATASET.csv` (root) | keep | `FINAL BUSSES DATASET.csv` | L-03 |
| `vehicles.csv` (root) | keep | `vehicles.csv` | L-03 |
| `pipeline/codex/handoff.mjs` | move | `pipeline/run/handoff.mjs` | L-08 |
| `pipeline/codex/gates.json`, `verdict.schema.json` | move | `pipeline/run/` | L-08 |
| `pipeline/codex/tasks/` | move | `pipeline/run/tasks/` | L-08 |
| `pipeline/workflow/madrid-gated-build.js` | move | `pipeline/run/madrid-gated-build.js` | L-08 |
| `pipeline/data_raw/` | move | `pipeline/evidence/data_raw/` | L-03 |
| `pipeline/scripts/src_madrid_*` (10) | split | `pipeline/evidence/madrid/`, shared helpers to `pipeline/common/` | L-03 |
| `pipeline/scripts/depots_*` (12) | split | `pipeline/evidence/depots/`, shared helpers to `pipeline/common/` | L-03 |
| `pipeline/scripts/rf_*` (9) | split | `pipeline/evidence/fleet/`, shared helpers to `pipeline/common/` | L-03 |
| `pipeline/scripts/peers_*` (14) | split | `pipeline/evidence/peers/`, shared helpers to `pipeline/common/` | L-03 |
| `pipeline/research/` | move | `pipeline/evidence/tables/` | L-03 |
| `pipeline/scripts/nb1_build.py` | split | `pipeline/analysis/lines/`, settings to `pipeline/settings/` | L-04 |
| `pipeline/scripts/nb2_depots_build.py`, `nb2_roadmap_build.py` | split | `pipeline/analysis/depots/`, `pipeline/analysis/plan/` | L-04 |
| `pipeline/scripts/nb3_build.py`, `nb3_engine_src.py` | move | `pipeline/analysis/benchmark/` | L-04 |
| `pipeline/scripts/nb4_build.py` | move | `pipeline/analysis/integration/` | L-04 |
| `pipeline/notebooks/` | move | `pipeline/analysis/notebooks/` | L-04 |
| `pipeline/handoff/` (+ `sim/`, `params.json`) | split | `pipeline/analysis/handoff/`, `params.json` to `pipeline/settings/` | L-04 |
| `pipeline/files/File_1-4.csv` | move | `pipeline/analysis/files/` | L-04 |
| `pipeline/scripts/check_A..D_*` (27) | split | `pipeline/checks/`, register merging to `pipeline/register/` | L-06 |
| `pipeline/gates/` | split | `pipeline/checks/verdicts/`, register and assumptions to `pipeline/register/` | L-06 |
| `pipeline/presentation/build_simulation.py` + `template.html` | move | `pipeline/deliverables/page/` | L-07 |
| `pipeline/report/build_report.py` + `report_body.md` | move | `pipeline/deliverables/report/` | L-07 |
| `pipeline/pitch/build_deck.py` | move | `pipeline/deliverables/pitch/` | L-07 |
| `output/`, `outputs/`, `tmp/` (root) | delete | - | - |

## Confirmed by you
- [x] I walked every feature through the layers and this is the structure I want
