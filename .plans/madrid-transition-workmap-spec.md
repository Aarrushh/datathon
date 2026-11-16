# Madrid bus transition: workmap and build spec

Written 14 November 2026 from an interview with the team lead, the official brief
(`IE_Datathon_Kearney_EMT_updated.pdf`) and the state of the project folder on that date.
The brief always wins where this document and the brief disagree.

## 1. What we are building

Three things, in this order of authority:

1. **The mandatory package**: four Colab notebooks (executed, outputs saved), `File_1.csv` to
   `File_4.csv`, one self-contained HTML file, a 3-5 page report with annexes, a five-minute pitch.
2. **The city simulation**: the HTML shows Madrid's bus network moving through a 24-hour day and
   through the years 2026-2035 under two scenarios. It is a viewer of numbers computed in the
   notebooks. It never calculates anything the notebooks did not calculate.
3. **The workmap**: one interactive HTML page plus a printable one-page figure that shows every
   dataset, model and output, which notebook builds it, and how it reaches the simulation. It is a
   blueprint for briefing the team and doubles as the methodology figure for the report and pitch.

## 2. Decisions from the interview

| Topic | Decision |
|---|---|
| Time and people | 1-2 weeks left, 1-2 people writing Colab code. Nothing is dropped from scope, so work is ordered so the mandatory package freezes first. |
| Notebooks | Four: NB1 Lines and fleet, NB2 Depots and roadmap, NB3 Benchmark, NB4 Integration and visualisation. |
| Handoffs | One shared Google Drive folder. Each notebook writes its tables there and prints what it loaded. |
| Core hypothesis | Three layers of one argument: range is not the constraint (line), depot power is (depot), so timing is a cost trade-off (city). |
| "Convenient" | For passengers (no lost trips, busiest lines benefit early), for EMT operations (overnight-only charging, current depots), and for implementation (one depot at a time, purchases aligned with retirements). |
| Generalisability | Every city-specific input sits in one settings block. Proof: the same timetable-to-km-to-energy stage runs on Helsinki. |
| Analysis depth | All four: reconciliation against published figures, statistical tests, one-at-a-time sensitivity sweeps, uncertainty ranges from random draws. |
| Bus size per line | Researched list of articulated lines; remaining articulated fleet share goes to the lines with most passengers per bus. Each line tagged evidenced or proxy. |
| Depot allocation | Minimise empty running from line terminals to depot, capped by capacity weights from the 2021 depot bus counts. Alternative for sensitivity: nearest depot with no cap. |
| Depot connection MW | Main: chargers publicly reported at each depot x 100 kW x a stated simultaneity factor. Alternative: spare capacity at the nearest distribution-grid node. |
| Priority ranking | Depot-led: order depots by readiness and enabling cost, then rank lines inside each depot by CO2 avoided per euro and range margin. |
| S0 on the map | Same ranking as S1, converted only as fast as S0's deliveries allow. Labelled as our assumption. |
| Fleet size 2026-2035 | Follows EMT's announced plans where a sourced figure exists; constant at the 31 Dec 2025 total otherwise. |
| Las Tablas | Not in the mandatory files. Shown as a labelled what-if in the simulation and report. |
| Peer cities | Helsinki (fully recomputed from its feed), Berlin, Brussels, Paris. |
| Moving dots | One dot is one vehicle duty (timetable block), carrying a battery level. |
| Empty battery | The dot turns red and keeps running; the shortfall is counted. No terminal charging or bus swap in the main simulation. |
| Two clocks | A year slider with S0/S1 toggle sets the fleet; a separate 24-hour scrubber plays that year's day and night. |
| Visual tone | The map's sky follows the clock: light city by day, dark city at night, depots light up as they charge. |
| Key moment | A guided tour of three: the depot turning red at night, the S0/S1 flip, the full evidence chain on click. Free exploration stays available. |
| Workmap form | Interactive page plus a printable one-page figure. |

## 3. Architecture: five layers

| Layer | Contents | Rule |
|---|---|---|
| L0 Sources | Raw public downloads and documents | Never edited. Each has URL, download date, period, licence. |
| L1 Foundations | Cleaned, joined tables with agreed keys | One row meaning per table. Every join prints coverage before and after. |
| L2 Models | The calculations | Mandatory outputs use only the brief's fixed parameters. Alternatives are supplementary. |
| L3 Outputs | `File_1`-`File_4` and the simulation tables | The four files follow the brief's schemas exactly. |
| L4 Presentation | HTML, static captures, report, pitch | Displays stored results only. |

Two things cut across all layers: the **assumptions register** (every value tagged V verified,
D derived, P proxy, A assumption) and the **settings block** (reference dates, fixed parameters,
emission factors, city identifiers) that makes the pipeline reusable for another city.

## 4. The hypothesis chain and how it is tested

| Step | Claim | Tested by | Evidence so far |
|---|---|---|---|
| H1 Line | Battery range is not what limits electrification. | M3 duties, M5 strategy, M7 tests | 226 of 232 lines fit depot charging with a standard bus on the average-km screen; 205 with an articulated bus. Duty-level check still to be reported. |
| H2 Depot | Depot grid power is the binding constraint. | M8 allocation, M9 power, M10 readiness, M15 stress tests, M20 day simulation | Not yet computed. |
| H3 City | So the 2030 date is a cost trade-off, not a technical wall. | M11 ranking, M12 ledger, M13 CO2, M14 capex | Not yet computed. |

The three success criteria become measurable quantities:

- **Cost-efficient**: euros of capex per tonne of CO2 avoided, per line and per depot; the extra
  cost S1 pays over S0 per extra tonne avoided; value of CNG buses retired before end of life.
- **Convenient for passengers**: duties flagged as running short of battery; passengers on
  converted lines per year.
- **Convenient for EMT**: share of duties covered by overnight depot charging only; change in
  empty running under the depot allocation.
- **Convenient to implement**: depots under works at the same time; share of purchases that
  replace buses already due for retirement.
- **Optimal**: the depot-led ranking beats a naive city-wide ordering on these measures. This is a
  claim the stress tests must support, not an assumption.

## 5. Notebooks

### NB1 Lines and fleet (extends `EMT_lines_buses1.ipynb`)

| Model | What it does | Status on 14 Nov |
|---|---|---|
| M1 Service km per line | Active reference-day trips x shape distance, summed by line | Exists |
| M2 Peak buses | Maximum buses across time bands in the official supply data | Exists |
| M3 Vehicle duties | Chain trips into duties by block; duty km mean and max; duties over range | Exists |
| M4 Bus size per line | Researched list, then demand fallback | To build (column empty) |
| M5 Energy and strategy | km per bus, kWh per bus, Depot / Opportunity / Not_feasible | Partly (computed for both sizes, not finalised) |
| M6 Line CO2 avoided | CNG emissions minus electricity emissions over 365 days | Partly (electric side only) |
| M7 Line checks and tests | Reconcile km and fleet with EMT's published totals; test which line features explain range risk; duty-level range sensitivity | To build |

Also builds: 31 Dec 2025 fleet baseline by technology, size and age; year-end zero-emission stock
2020-2025; ridership by line; route shapes for the map.

Hands off: `lines_core.csv`, `duties.csv`, `route_shapes.geojson`, `fleet_baseline.csv`,
`fleet_history.csv`, `params.json`.

### NB2 Depots and roadmap

| Model | What it does |
|---|---|
| M8 Depot allocation | Capacity-capped minimum empty running; uncapped nearest as alternative |
| M9 Depot energy and power | Night MWh, unmanaged MW, managed MW under the full-electric screening case |
| M10 Connection and readiness | Connection estimate, Evidenced/Estimated flag, Ready / Upgrade / Critical |
| M11 Rank and years | Depot-led ranking; unique rank; electrification year 2025-2030; depot conversion year |
| M12 Fleet ledger | Year-end stock, purchases and retirements for S0 and S1; S0 pace unadjusted and adjusted |
| M13 Energy, fuel, CO2 | Annual electricity, CNG, CO2 and avoided CO2 against the fixed-2025-share counterfactual |
| M14 Capex and premium | Buses, chargers, depot works, grid; cost of acceleration; early-retired CNG value |
| M15 Stress tests and ranges | Sweeps on allocation, connection MW, reserve ratio, bus size; random-draw bands on energy, MW, capex, CO2 |
| M16 Las Tablas what-if | Pressure relieved on critical depots if the new depot opens |

Writes `File_2.csv`, `File_3.csv`, `File_4.csv`, and hands off `line_year_state.csv`.
Final cell reads the three files back and prints columns, types, row counts, first 10 rows and
the cross-file checks.

### NB3 Benchmark

| Model | What it does |
|---|---|
| M17 Timetable engine on peers | The NB1 km functions, driven by a city settings block, run on Helsinki in full and on Berlin, Brussels and Paris as far as each feed allows |
| M18 Benchmark KPIs and lessons | File 1 fields, normalised comparisons, lessons register |

Writes `File_1.csv` and `peer_run_helsinki.csv`. Madrid's row is read from `File_2.csv` and the
fleet baseline, so it is filled after NB2; peer work can start immediately.

### NB4 Integration and visualisation

| Model | What it does |
|---|---|
| M19 Cross-file checks | Reads all four files as saved; prints every Rule 3 check and File 4 identity |
| M20 Day simulation | Plays duties through 24 hours per year and scenario; battery level per duty; hourly depot load, unmanaged and managed, against the connection estimate |

Builds the simulation tables, the four static views, and the single HTML file with all data embedded.

## 6. The four files, column by column

**File_2.csv**, one row per line (232 on the current reference day)

| Column | Model | Notebook |
|---|---|---|
| line_id | line crosswalk | NB1 |
| daily_km | M1 | NB1 |
| peak_buses | M2 | NB1 |
| km_per_bus_day | M5 | NB1 |
| bus_type | M4 | NB1 |
| energy_kwh_bus_day | M5 | NB1 |
| charging_strategy | M5 | NB1 |
| co2_avoided_t_year | M6 | NB1 |
| depot_name | M8 | NB2 |
| priority_rank | M11 | NB2 |
| electrification_year | M11 | NB2 |

**File_3.csv**, one row per depot (five)

| Column | Model | Notebook |
|---|---|---|
| depot_name, latitude, longitude | depot register | NB2 |
| n_lines_assigned, buses_assigned | M8 | NB2 |
| night_energy_mwh, peak_mw_unmanaged, peak_mw_managed | M9 | NB2 |
| connection_mw_estimate, connection_evidence, readiness_status | M10 | NB2 |
| conversion_year | M11 | NB2 |

**File_4.csv**, exactly 20 rows (2026-2035 x S0, S1)

| Column | Model | Notebook |
|---|---|---|
| year, scenario | fixed | NB2 |
| fleet_total, n_bev, n_h2, n_cng, ze_share_pct | M12 | NB2 |
| electricity_mwh, cng_t, co2_t, co2_avoided_t | M13 | NB2 |
| capex_meur | M14 | NB2 |

**File_1.csv**, one row per city (five)

| Column | Model | Notebook |
|---|---|---|
| city, operator | brief's perimeter table | NB3 |
| reference_date, n_bus_lines, daily_bus_km | M17 (Madrid: from File 2) | NB3 |
| fleet_total, ze_fleet, ze_share_pct, fleet_data_year | research (Madrid: fleet baseline) | NB3 |
| ze_target_year, charging_model | research | NB3 |
| energy_full_bev_mwh_day | M18 | NB3 |
| grid_co2_g_kwh | research (Madrid: the fixed factor) | NB3 |
| source_urls | source register | NB3 |

## 7. Simulation data and behaviour

Tables embedded in the HTML alongside Files 1-4, all labelled as modelled:

| Table | Grain | From |
|---|---|---|
| route_shapes | line, direction | NB1 |
| duties | duty: line, depot, bus size, timed positions | NB1 + M8 |
| line_year_state | line x scenario x year: CNG or electric | M11, M12 |
| duty_battery | duty x time: kWh remaining, shortfall flag | M20 |
| depot_hourly_load | depot x scenario x year x hour x charging mode: MW | M20 |
| las_tablas_whatif | depot x year | M16 |

Behaviour:

- Year slider and S0/S1 toggle choose a row set; the 24-hour scrubber plays it.
- A dot is one duty. Electric duties drain using the fixed kWh/km; usable battery is the fixed
  range x fixed consumption (390 kWh standard, 444 kWh articulated) so the simulation agrees with
  the mandatory numbers.
- A duty that would run out turns red, keeps running, and adds to a shortfall counter.
- At night buses return to their depot; the depot load curve is drawn against the connection
  estimate, in unmanaged and managed modes.
- In S0 a line counts as converted once cumulative electric stock covers its peak buses in rank order.
- The sky shifts with the clock.
- Required views: (i) routes by strategy or year, (ii) depots with readiness and evidence flag,
  (iii) benchmark chart, (iv) scenario comparison. Each also exported as a static image.
- A "play story" button runs the three key moments in order.

## 8. Build order

| Gate | Work | Done when |
|---|---|---|
| A Foundations | Drive folder, settings block, NB1 finished (bus size, fleet baseline, ridership, CO2 avoided). In parallel: test the four peer feeds, start depot research. | `lines_core.csv` complete for all lines; no empty mandatory column. |
| B Madrid model | NB2: allocation, File 3, ranking, File 2, ledger, File 4. | Files 2-4 saved and cross-checks pass. |
| C Benchmark | NB3: Helsinki in full, three others, File 1. | File 1 saved; Madrid row matches File 2 and the baseline. |
| D First HTML | NB4: checks, four required views, year slider with S0/S1. | A compliant submission exists. |
| E Simulation | Day playback, battery, depot load curves, sky, guided tour. | The three key moments work. |
| F Depth | Statistical tests, sweeps, uncertainty bands, Las Tablas what-if. | Robust and assumption-sensitive conclusions are separated. |
| G Freeze | Notebooks executed with outputs, static captures, report, pitch. | A fresh reader can follow evidence to recommendation. |

Gates A-D are the mandatory package. E-G are in scope and come after it.

## 9. Research inputs needed (no code)

1. Lines with published evidence of articulated buses.
2. Lines already fully zero-emission on 31 Dec 2025 (needed before any line may use year 2025).
3. Depot coordinates and chargers reported per depot.
4. Spare capacity at distribution-grid nodes near each depot, with operator match.
5. EMT's announced tenders, deliveries and fleet-size plans, by year.
6. Unit costs: chargers, depot civil works, grid connection; sourced CNG bus price if S0 buys any.
7. For Helsinki, Berlin, Brussels, Paris: fleet, zero-emission fleet, target year, charging model, grid CO2 factor, each with URL.
8. Las Tablas timeline and capacity.
9. The MITECO CNG factor and the 2025 annual electricity factor, with unit and boundary.

## 10. Open issues found while reading the folder

1. **Two reference dates.** The line dataset uses the timetable of Wednesday 18 Nov 2026 and bus
   supply of Wednesday 30 Sep 2026. The brief allows the closest equivalent weekday when supply
   for the reference date is not published, but it must be documented, and a single date with
   both sources would be cleaner if the feed's validity allows it.
2. **Electricity factor file.** The REE file in the folder covers 4-11 Nov 2026 daily values.
   The mandatory factor is the 2025 annual average. The dataset tags its factor as coming from
   the REE API; the value, unit and boundary need confirming and citing.
3. **Lines over range.** Six lines (standard) or 27 (articulated) exceed the range screen. Each
   needs a justified Opportunity or Not_feasible label.
4. **Fleet size rule.** "Follow EMT's announced plans" needs a sourced figure per year; where
   none exists the ledger holds the fleet constant and says so.
5. **HTML content rule.** The brief says the data shown must be exactly Files 1-4. Simulation
   layers must be visibly labelled as modelled and must be derivable from the four files plus
   the documented simulation tables.
6. **Load.** Full scope with 1-2 coders in 1-2 weeks is tight. The gate order protects the
   mandatory package; it does not create time.
