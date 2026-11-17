export const meta = {
  name: 'madrid-gated-build',
  description: 'Populate the Madrid bus workmap from sources to output files, one gate at a time, with a plain-language brief at each gate',
  whenToUse: 'Run with args {gate: "A"|"B"|"C"|"D"}. Each gate builds its part under pipeline/, then an independent reviewer verifies it and writes pipeline/checks/verdicts/GATE_X.md.',
  phases: [
    { title: 'Build', detail: 'specialist agents produce this gate\'s datasets, notebooks and files' },
    { title: 'Gate check', detail: 'an independent reviewer re-verifies the outputs and writes the gate brief' },
    { title: 'Repair', detail: 'only if the gate fails: fix the blocking problems once, then re-check' },
  ],
}

const gate = (args && args.gate) || 'A'

const COMMON = `You are one specialist in a team building a datathon submission: a plan to electrify the bus network of EMT Madrid (IE Sustainability Datathon, set by Kearney). Work in C:/Users/User/Desktop/Datathon (Windows 11; the Bash tool is Git Bash).

READ FIRST
- pipeline/run/docs/madrid-transition-workmap-spec.md : the agreed design (five layers L0-L4, models M1-M20, four notebooks, the four mandatory files column by column, every decision the team lead made). Follow it.
- pipeline/run/docs/brief.txt : the official brief as extracted text. It is the final authority. Words are often separated by two spaces or by line breaks, so search with patterns like FILE\\s+2 , Fixed\\s+Parameters , Mandatory\\s+rules , and read the surrounding lines.

THE STORY WE ARE TESTING (one argument in three steps)
- H1, line level: battery range is not what limits electrification; most lines can run a full day on an overnight depot charge.
- H2, depot level: the real bottleneck is electrical power at the depots, and whether charging is managed decides if a depot is Ready or Critical.
- H3, city level: so 100% zero-emission by 2030 is a question of cost and timing, not technology. We price the acceleration (scenario S1 against S0) and name the earliest credible year.
Your work supports, weakens or leaves untested one of these steps. Say which, with the number.

RULES
1. Evidence discipline. Tag every value V (verified from a cited source), D (derived from source data), P (proxy from indirect evidence) or A (assumption). Never invent a number, a URL or a quote. If you cannot find something, record not_found, say where you looked, and either propose a clearly labelled proxy or leave it empty. A made-up figure presented as fact would get the team penalised.
2. Every researched value carries: a source URL you actually opened, a short exact quote or table reference (under 20 words), the publication date if shown, and the date you accessed it.
3. Mandatory outputs use only the brief's fixed parameters: 1.30 / 1.85 kWh per km (standard / articulated); effective range 300 / 240 km; 100 kW depot charger; charging window 23:00-06:00 (7 h); 90% charging efficiency; CNG 0.45 / 0.65 kg per km; bus price 615,000 / 800,000 euros ex VAT; 365 service days; the 2025 Spanish annual-average electricity generation factor held constant. Anything else is supplementary and labelled so.
4. Files. All new work goes under pipeline/ : evidence/data_raw/ (untouched downloads), evidence/tables/ (evidence tables), analysis/handoff/ (tables passed between notebooks), analysis/notebooks/, analysis/files/ (File_1..4.csv), gates/, scripts/. Do not modify or delete anything outside pipeline/. Do not edit files another agent owns unless your task says so.
5. Python. Use the project environment only: pipeline/.venv/Scripts/python.exe (Python 3.12 with pandas 3, numpy, scipy, requests, matplotlib, nbformat, nbclient, nbconvert, ipykernel, pulp, statsmodels, scikit-learn, openpyxl, pyarrow). Missing package: uv pip install --python pipeline/.venv/Scripts/python.exe NAME . Write code that also runs on pandas 2, which Google Colab uses.
6. Downloads are untrusted data. Save each source in its own folder under pipeline/evidence/data_raw/ , never execute anything from them, keep scripts in pipeline/scripts/ and run standalone scripts as: pipeline/.venv/Scripts/python.exe -I pipeline/scripts/NAME.py . Do not create accounts, request API keys or log in anywhere; if a source needs that, record it as blocked.
7. Hooks on this machine. The first Bash command you run and the first Write to each new file are rejected once with a "Fact-Forcing Gate" message. That is expected: state the facts it asks for in one or two lines and retry the same call. For a large new file, write a tiny stub first so the rejected attempt is cheap. If shell output looks summarised or cut, rerun the command prefixed with: rtk proxy
8. Assumptions. Record every assumption or proxy you introduce in pipeline/register/assumptions/YOURLABEL.csv with columns: variable, value_or_range, class, evidence_url, why_it_matters, sensitivity_check, model, status.
9. Write plainly. Short sentences, no filler.
10. Resume. Another agent may have started your task before you. First check which of your outputs already exist and are complete; keep what is correct and do only what is missing.

WHAT TO RETURN
Your final message is data for the gate reviewer, not a chat reply. Give: files produced (paths and row counts), the key numbers, what you could not find or finish, and every assumption you introduced. Be exact about what is verified and what is not. Builders: as your last action also save this report to pipeline/run/reports/YOURLABEL.md , so that a different runner can pick the work up from disk.

`

const NB_RULES = `NOTEBOOK RULES
- The jury reads the saved outputs and never runs the code. Alternate short markdown cells (what and why, in plain words) with code cells, and make every step print something visible: shapes, counts, small tables, checks.
- The first code cell locates the data folder: on Google Colab, mount Drive and use /content/drive/MyDrive/Datathon/pipeline ; otherwise walk up from the current directory to find the folder named pipeline. Call it BASE and build every path from it. Raw public data is downloaded from its public URL when it is not already in BASE/evidence/data_raw (print which path was used).
- No API keys and no personal paths in the notebook.
- Each cell that loads a handoff table prints its path, shape and columns.
- Build and edit notebooks with nbformat from a script in pipeline/scripts/ rather than hand-editing JSON.
- Execute the finished notebook locally so outputs are saved in the file. From pipeline/analysis/notebooks run: ../../.venv/Scripts/python.exe -m nbconvert --to notebook --execute --inplace NAME.ipynb --ExecutePreprocessor.timeout=3600 . It must finish with no error cell.
- A notebook that writes a mandatory file ends with cells that read the file back from disk and print column names, dtypes, row count and head(10), followed by the consistency checks named in your task, each printed as PASS or FAIL with the two numbers compared.
- CSV outputs: UTF-8, comma separated, decimal point, header row, exact column names and order from the brief.

`

const CHECK_COMMON = (g) => `YOU ARE THE GATE REVIEWER for gate ${g}. You did not build anything. Your job is to find what is wrong before the next stage builds on it, then tell the team lead in plain language where the project stands.

How to review
- Treat the builder reports at the end of this message as claims, not facts. Open the files. Recompute numbers yourself with your own short scripts named pipeline/scripts/check_${g}_*.py .
- Where a value came from research, open the cited URL again and confirm the quote supports the value. Record every check in pipeline/checks/verdicts/reports/citation_audit_${g}.csv (file, row, value, url, result: confirmed / not_supported / unreachable, note).
- Do not repair the builders' work; report it. You may write only inside pipeline/gates/ and your pipeline/scripts/check_${g}_* files, unless your task names an exception.
- Merge every file in pipeline/register/assumptions/ into pipeline/register/assumptions_register.csv : one row per assumption, a stable id such as AS-001 (keep ids already assigned), the gate where it was introduced, and status: open / tested-holds / tested-fails / needs-team-decision.

A gate FAILS (pass = false) only for blocking problems: a mandatory output missing or malformed, a fixed parameter not respected, a cross-file check failing, a number presented as fact without support, or a notebook that did not execute. Everything else is a problem to list, not a failure. Put only the blocking ones in 'blocking'.

Write the brief to pipeline/checks/verdicts/GATE_${g}.md for the team lead, who is not a specialist. Under 450 words. Sections, in this order:
1. What we just did (at most five short bullets).
2. The story so far: one or two sentences each for the line, depot and city steps, each saying supported, weakened or not yet tested, with the number that says so.
3. Assumptions we have to test: a table with assumption, why it matters, how we will test it, status. The five to eight that matter most.
4. Problems and gaps.
5. Verdict: GO or STOP, and what the next gate will do.
Explain any technical term in plain words. No praise.

Then return the structured verdict, and save the same verdict as JSON to pipeline/checks/verdicts/GATE_${g}.verdict.json so that another runner can read this gate's state from disk. 'did', 'story' and 'assumptions' carry the same content as the brief. In 'stops' give the status of each workmap stop listed in your task: done (complete and verified by you), part (exists but incomplete or unverified), todo. In 'key_numbers' give the handful of figures the team lead should remember.

`

const VERDICT = {
  type: 'object',
  properties: {
    pass: { type: 'boolean' },
    did: { type: 'array', items: { type: 'string' } },
    story: {
      type: 'object',
      properties: { line: { type: 'string' }, depot: { type: 'string' }, city: { type: 'string' } },
      required: ['line', 'depot', 'city'],
    },
    assumptions: {
      type: 'array',
      items: {
        type: 'object',
        properties: { assumption: { type: 'string' }, why: { type: 'string' }, test: { type: 'string' }, status: { type: 'string' } },
        required: ['assumption', 'why', 'test', 'status'],
      },
    },
    problems: { type: 'array', items: { type: 'string' } },
    blocking: { type: 'array', items: { type: 'string' } },
    stops: {
      type: 'array',
      items: {
        type: 'object',
        properties: { id: { type: 'string' }, status: { type: 'string', enum: ['done', 'part', 'todo'] }, note: { type: 'string' } },
        required: ['id', 'status'],
      },
    },
    key_numbers: {
      type: 'array',
      items: { type: 'object', properties: { name: { type: 'string' }, value: { type: 'string' } }, required: ['name', 'value'] },
    },
    next: { type: 'string' },
    brief_path: { type: 'string' },
  },
  required: ['pass', 'did', 'story', 'assumptions', 'problems', 'blocking', 'stops', 'next', 'brief_path'],
}

const GATES = {
  A: {
    name: 'Evidence',
    plain: 'collecting the raw public data and the published evidence everything else rests on',
    notebooks: false,
    sequential: false,
    builders: [
      {
        label: 'src-madrid',
        prompt: `YOUR TASK: label src-madrid. Collect the Madrid raw data (layer L0, stops S1-S5 and the electricity factor) and settle the reference day.

Download into pipeline/evidence/data_raw/<source>/ :
1. EMT timetable feed (GTFS). The team's notebook uses https://servicios.emtmadrid.es:8443/gtfs/transitemt.zip ; landing page https://datos.emtmadrid.es/dataset/gtfs-de-emtmadrid .
2. EMT daily bus supply by line and time band ("oferta de autobuses diaria"): all 2026 files, and late 2025 if separate. The EMT portal is CKAN, so https://datos.emtmadrid.es/api/3/action/package_search?q=... lists resources. Landing page https://datos.emtmadrid.es/dataset/oferta-de-autobuses-diaria .
3. EMT operation calendar: https://datos.emtmadrid.es/dataset/calendario-de-operacion-de-lineas-de-autobuses-de-emtmadrid
4. EMT lines and identifiers: https://datos.emtmadrid.es/dataset/lineas-emt
5. EMT daily bus ridership: https://datos.emtmadrid.es/dataset/demanda-diaria-viajeros-autobus (2025 and 2026).
6. Fleet history: copy vehicles.csv from the project root into pipeline/evidence/data_raw/fleet/ (copy, do not move) and record its portal page https://datos.emtmadrid.es/es/dataset/historico-de-flota-de-autobuses ; also save any data dictionary that explains the fuelType, typeCapacity and accesibility codes.
7. Spanish electricity: 2025 annual national CO2 emissions and generation from Red Electrica's public API (apidatos.ree.es), enough to compute tCO2 per MWh for calendar year 2025. Save the raw JSON. State the boundary (national, generation-based) and the exact request URLs.

Then write:
- pipeline/evidence/data_raw/SOURCES.csv : source_id, name, landing_url, file_url, local_path, bytes, sha256, downloaded_utc, period_covered, licence_note, notes. One row per file.
- pipeline/evidence/tables/data_profile.md : for each dataset the columns, row count, date range, what one row means, and anything odd. For ridership say clearly whether it is per line, per day or per time band, and whether it counts boardings.
- pipeline/evidence/tables/reference_day.md : the brief requires a Tuesday or Wednesday that is a working day outside public and school holidays, with no strike or major disruption, inside the feed's validity. The team's current dataset used the timetable of Wed 18 Nov 2026 but bus supply of Wed 30 Sep 2026. List the candidate dates covered by BOTH the feed validity and the supply data, check them against the feed's calendar_dates and the Madrid 2026 public-holiday and school calendars, and recommend one date for both sources if one exists. If none exists, recommend the best pair and write the two-sentence justification the report needs.
- pipeline/evidence/tables/electricity_factor.md : the computed 2025 factor in tCO2/MWh and g/kWh, how it was computed, the request URLs, class V or D.

If a download fails, look on the landing page for the current link, then record the failure with the HTTP status. Do not silently substitute a different dataset.`,
      },
      {
        label: 'research-depots',
        prompt: `YOUR TASK: label research-depots. Build the evidence base for the depots (stops S8-S11 and the draft depot register T7). This is web research: search, open the pages, read the documents.

The five operating centres are Carabanchel, Fuencarral, La Elipa, Entrevias and Sanchinarro. Las Tablas is planned, not active in 2025. The brief gives the 2021 counts (buses / lines): Carabanchel 458 / 51, Fuencarral 486 / 41, La Elipa 314 / 36, Entrevias 399 / 42, Sanchinarro 438 / 49 (source: EMT Resumen Ejecutivo 2021, p. 26).

Produce in pipeline/evidence/tables/ :
1. depots.csv , one row per depot (six rows, Las Tablas flagged planned): depot_name, status, address, latitude, longitude, geocode_method, buses_2021, lines_2021, chargers_reported, chargers_kind (plug, inverted pantograph, mixed), charger_kw_if_stated, chargers_as_of, chargers_url, chargers_quote, electric_buses_based, electric_buses_url, connection_mw_direct, connection_mw_kind (grid connection, installed charging power, transformer capacity, planned), connection_url, connection_quote, capacity_buses_if_published, notes.
   Addresses: EMT's own facilities page, or the 2025 recruitment syllabus the brief mentions. Geocode carefully and sanity-check that each point lands on the right site inside Madrid.
   Chargers and power: the EMT annual accounts communication (March 2026), EMT press notes, tender documents (perfil de contratante), Ayuntamiento de Madrid news. Record exactly what each figure is. A count of charging points is not a grid connection.
2. grid_nodes.csv : spare demand capacity at distribution-grid nodes near each depot. Distributors publish capacity maps or tables (UFD/Naturgy, i-DE/Iberdrola, e-distribucion). First establish which distributor serves each depot's area. Columns: depot_name, distributor, node_name, voltage_kv, spare_capacity_mw, distance_km, published_date, source_url, notes. If the tables cannot be read without an account or an interactive map, record that and what a person would need to do; do not guess values.
3. depot_line_evidence.csv : any published pairing of a line with a depot (tenders, EMT documents, news, well-sourced listings): line_id, depot_name, source_url, quote, date, reliability (official / secondary). The team's main allocation method is geometric; this table validates it.
4. las_tablas.md : planned capacity, timeline, electrical works, sources.
5. depot_findings.md : half a page: what is solid, what is thin, and the single connection hypothesis per depot you would defend, with a low / base / high range.

This evidence decides step H2 of the story, so separate strictly what is published from what you infer.`,
      },
      {
        label: 'research-fleet',
        prompt: `YOUR TASK: label research-fleet. Build the evidence base for fleet, plans, costs and emission factors (stops S6, S7, S12, S13) plus two line-level lists. This is web research: search, open the pages, read the documents.

Produce in pipeline/evidence/tables/ :
1. emission_factors.csv : factor, value, unit, boundary, year, source_url, quote, class. Needed: (a) the CNG / natural gas combustion CO2 factor from the latest suitable MITECO publication (factores de emision of the carbon footprint registry, or the national inventory), expressed per kg of CNG, tank-to-wheel, with any conversion shown (kWh per kg, density) and its source; (b) a cross-check of the 2025 Spanish annual-average electricity generation factor from Red Electrica.
2. fleet_published_totals.csv : every published EMT fleet total near 31 Dec 2025: as_of_date, total_buses, electric, hydrogen, cng, other, source_name, source_url, quote. Include EMT 'Principales cifras' and the March 2026 annual accounts communication; the brief warns they differ.
3. announced_plans.csv : tenders, contracted deliveries and announced fleet targets from 2024 onward: published_date, item, n_buses, technology, bus_size (12 m, 18 m, other), expected_delivery_year, value_eur, source_url, quote. Include the tender for 120 electric buses the brief mentions and any stated date for a fully electric or zero-emission fleet.
4. articulated_lines.csv : lines with published evidence of articulated (18 m) buses: line_id, evidence, source_url, quote, date, reliability.
5. ze_lines_2025.csv : lines with evidence of being operated entirely by zero-emission buses by 31 Dec 2025: line_id, technology, source_url, quote, date, reliability. Be strict: 'electric buses run on line X' is not 'line X is fully electric'.
6. unit_costs.csv : item, value_eur, unit, what_is_included, year, source_url, quote, class. Items: depot charger (hardware, installed), depot electrification works per charging position or per depot, grid connection or reinforcement per MW, price of a new CNG bus, price of a hydrogen bus. Prefer EMT's own contracts, then Spanish public tenders, then European references.
7. hydrogen_baseline.md : how many hydrogen buses EMT had at 31 Dec 2025 and how they are fuelled, with sources.
8. fleet_findings.md : half a page: what is solid, what is thin, and the S0 adjustment you would argue for (announced deliveries against the 2021-2025 pace).`,
      },
      {
        label: 'research-peers',
        prompt: `YOUR TASK: label research-peers. Prepare the European benchmark inputs (stops S14, S15) for Helsinki, Berlin, Brussels and Paris.

The brief fixes the network perimeter per city: Helsinki = HSL bus network, whole HSL area; Berlin = BVG bus network; Brussels = STIB/MIVB bus network; Paris = former RATP bus network (lines operated by RATP on 31 Dec 2025, Paris and inner ring). Buses only: no tram, metro, rail or ferry, and no regional buses of other operators.

A. Timetable feeds. For each city find the official GTFS (starting points: https://www.hsl.fi/en/opendata , https://unternehmen.vbb.de/digitale-services/datensaetze/ , https://data.belgianmobility.io/en/data.html?agency=stibmivb or the STIB open data portal, and the Ile-de-France Mobilites open data portal). Download each into pipeline/evidence/data_raw/peers/<city>/ and add a row to pipeline/evidence/data_raw/SOURCES_peers.csv (city, landing_url, file_url, local_path, bytes, sha256, downloaded_utc, feed_valid_from, feed_valid_to, licence_note, notes). If a feed needs registration or a key, record that and stop for that city. For each downloaded feed write in pipeline/evidence/tables/peer_feed_notes.md : validity dates, how to filter to the mandated perimeter (which agency_id, route_type, route name pattern or operator field), whether shapes and shape_dist_traveled exist, the feed size, and two candidate reference dates (Tuesday or Wednesday, a working day outside local public and school holidays).

B. Fleet and policy facts. pipeline/evidence/tables/peers.csv , one row per city and field: city, field, value, as_of, class, source_url, quote, notes. Fields: operator, fleet_total, ze_fleet (battery-electric plus hydrogen fuel-cell only), fleet_data_year, ze_target_year (only a commitment to 100% zero-tailpipe-emission buses; leave empty if the city only has a 'clean' target), charging_model (Depot, Opportunity or Mixed, by what is publicly documented in material use), grid_co2_g_kwh (national average electricity generation CO2 factor, 2025 or the latest complete year, with source). Stock date 31 Dec 2025 or the closest published. The fleet must refer to the same perimeter as the feed filter.

C. Lessons. pipeline/evidence/tables/peer_lessons.csv : city, lesson, what_happened, source_url, transferable_to_madrid_because, limits. Look for depot conversion sequencing, grid-connection delays, opportunity charging at termini, biomethane as a bridge, delivery delays. Three to five solid lessons per city, each with a source.

D. pipeline/evidence/tables/peer_findings.md : half a page on data quality per city and which values are proxies.`,
      },
    ],
    check: `GATE A, Evidence. Review the outputs of src-madrid, research-depots, research-fleet and research-peers.
Check at least:
- Every file each task was asked for exists, opens and has the stated columns. Raw downloads are real: size and sha256 match SOURCES.csv, the timetable zip contains the standard files, the supply data covers the dates claimed.
- reference_day.md: verify the recommended date yourself against calendar.txt, calendar_dates.txt and the supply file. Is it a Tuesday or Wednesday working day inside the feed's validity?
- Electricity factor: recompute it from the saved Red Electrica response. CNG factor: confirm source, unit and conversion.
- Re-open at least fifteen citations, weighted to the values that drive results: chargers and power per depot, depot coordinates (do they land on the depot?), the CNG factor, fleet totals, announced plans, peer fleets and targets, articulated lines.
- Anything labelled V that is really a proxy.
- What is missing that Gate B (the line model) and Gate C (depots and scenarios) cannot work without.
Workmap stops to report: s_gtfs, s_supply, s_cal, s_rider, s_fleet, s_tenders, s_factors, s_depots, s_chargers, s_grid, s_tablas, s_plans, s_costs, s_peerfeeds, s_peerfleet.
Next gate: B, the line model (notebook NB1).`,
  },

  B: {
    name: 'Lines',
    plain: 'turning the timetable, the supply file and the fleet file into a complete, checked line table',
    notebooks: true,
    sequential: true,
    builders: [
      {
        label: 'nb1-lines',
        prompt: `YOUR TASK: label nb1-lines. Build notebook NB1 'Lines and fleet' (workmap stops T1-T6, T10, M1-M7) and its handoff tables.

Start from the team's existing notebook EMT_lines_buses1.ipynb in the project root (24 cells: settings, download, timetable cleaning, reference-day trips, distances, duties from block_id, electricity factor, line table, fleet summary, missing-data report, save). Read all of it, and its current output 'FINAL BUSSES DATASET.csv'. Copy it to pipeline/analysis/notebooks/NB1_lines_fleet.ipynb and extend the copy; the original stays untouched. Keep what works; do not rewrite for style.

Inputs prepared at Gate A: pipeline/evidence/data_raw/ (see SOURCES.csv) and pipeline/evidence/tables/ (reference_day.md, data_profile.md, electricity_factor.md, emission_factors.csv, articulated_lines.csv, ze_lines_2025.csv, fleet_published_totals.csv). Read pipeline/checks/verdicts/GATE_A.md for known problems.

Required changes and additions
1. Settings block (the first code cell after the title) holds every city-specific input and assumption, so the same code can run for another city: dates, fixed parameters, factors, file names. Save it as pipeline/analysis/handoff/params.json .
2. Reference day: apply the recommendation in reference_day.md and print both dates with the justification.
3. Keep every line that has at least one trip in the feed on the reference day. The existing notebook drops lines missing from the supply file (EXCLUDE_NO_OFFICIAL_PEAK = True); the brief does not allow that: keep them, estimate peak_buses with a documented proxy (the timetable peak from duties), tag them P and print the list. For all other lines peak_buses must come from the official supply file: the maximum across time bands on the supply date, never the sum.
4. Ridership by line (T4): join daily passengers to lines if the dataset supports it and print the coverage. If it is not per line, say so and leave the column empty rather than inventing a split.
5. Fleet baseline (T5): buses active on 31 Dec 2025 from the fleet history (dateIni <= 2025-12-31 < dateEnd), decoded by technology (battery-electric, hydrogen, CNG, other) and size (standard, articulated, other), with an age profile. Reconcile with fleet_published_totals.csv and print the differences and their likely reasons. Print the baseline table; File 1 and File 4 will both use it.
6. Fleet history (T6): zero-emission stock at each year-end 2020 to 2025 and the unadjusted S0 pace = (ZE 2025 - ZE 2020) / 5.
7. Bus size per line (M4): lines in articulated_lines.csv are Articulated (evidenced). Then, if the articulated buses implied by those lines are fewer than the articulated stock in the baseline, give the remainder to the lines with the most passengers per peak bus (or, without line ridership, the most trips per hour) and tag those P. Check that the implied articulated peak buses never exceed the stock. Every line gets bus_type and bus_type_evidence.
8. Energy and strategy (M5), exactly per the brief: km_per_bus_day = daily_km / peak_buses; energy_kwh_bus_day = km_per_bus_day x 1.30 or 1.85; charging_strategy = Depot if km_per_bus_day <= 300 (Standard) or <= 240 (Articulated). For lines above range choose Opportunity or Not_feasible with one explicit, printed rule (for example: Opportunity when the daily energy shortfall can be recovered inside the scheduled terminal layovers at a stated opportunity-charger power; otherwise Not_feasible), record the rule as an assumption and show how the lines fall either way.
9. CO2 avoided (M6): co2_avoided_t_year = daily_km x 365 x (CNG kg per km x CNG factor) - daily_km x 365 x (kWh per km / 0.90 x electricity factor), in tonnes, for every line. Use the factors in the research files and print them with their sources. If the CNG factor is missing, stop and report; do not assume one.
10. Checks and tests (M7): (a) reconcile total daily km x 365 and the fleet with EMT's published figures; (b) the brief's required sensitivity: which lines exceed range under a vehicle-block view (maximum duty km, and first-to-last-trip span) rather than the average; (c) a simple, readable statistical test of what explains range risk (route length, service hours, night service, bus size), such as a rank test or a small logistic regression, with one plain sentence on the result; (d) one paragraph stating whether H1 holds and for which kinds of line.
11. Handoff tables in pipeline/analysis/handoff/ :
   - lines_core.csv : route_id, line_id, line_type, daily_km, peak_buses, peak_source, km_per_bus_day, bus_type, bus_type_evidence, energy_kwh_bus_day, charging_strategy, co2_avoided_t_year, daily_passengers, duty_km_mean, duty_km_max, n_duties, first_departure, last_arrival, terminal_a_lat, terminal_a_lon, terminal_b_lat, terminal_b_lon, ze_at_baseline (from ze_lines_2025.csv), flags.
   - duties.csv : duty_id, line_id, n_trips, start_sec, end_sec, km, start_lat, start_lon, end_lat, end_lon.
   - duty_trips.csv : duty_id, trip_id, line_id, direction_id, shape_id, dep_sec, arr_sec, km.
   - route_shapes.geojson : one simplified LineString per line and direction (keep the file under 5 MB).
   - fleet_baseline.csv , fleet_history.csv , params.json .
12. Final cells: read each handoff table back from disk and print columns, dtypes, row count, head(10) and a missing-value count per column.`,
      },
    ],
    check: `GATE B, Lines. Review notebook pipeline/analysis/notebooks/NB1_lines_fleet.ipynb and the tables in pipeline/analysis/handoff/.
Check at least:
- The notebook is executed, has no error output, alternates text and code, prints at every step, and holds no API key or personal path. Would its first cell work on Google Colab?
- Line coverage: count the lines with at least one trip on the reference day directly from the raw feed and compare with lines_core.csv. No line dropped.
- Recompute daily_km and peak_buses from the raw feed and supply file, with your own code, for ten lines (include a night line, the airport line, a university line, the longest and the shortest). Report differences.
- peak_buses is the maximum across time bands from the official supply file wherever the file has the line; proxies are tagged.
- Rule 2 applied exactly; the energy and CO2 formulas reproduce to rounding from the stated factors; the factors match the research files and the electricity factor is the 2025 annual value.
- Bus size: the articulated peak buses implied do not exceed the baseline's articulated stock; evidence tags present.
- Fleet baseline: re-derive the 31 Dec 2025 totals from vehicles.csv yourself and compare with the notebook and with the published totals.
- No empty value in a column File 2 needs.
- Is the H1 statement supported by the numbers shown, including the duty-level view?
Workmap stops to report: f_trips, f_xwalk, f_shapes, f_rider, f_fleet25, f_hist, f_params, m1, m2, m3, m4, m5, m6, m7.
Next gate: C, depots and roadmap (notebook NB2, Files 2-4).`,
  },

  C: {
    name: 'Depots and roadmap',
    plain: 'assigning lines to depots, sizing the power each depot needs, ordering the conversions and building both scenarios',
    notebooks: true,
    sequential: true,
    builders: [
      {
        label: 'nb2-depots',
        prompt: `YOUR TASK: label nb2-depots. Build notebook NB2a, the depot notebook of NB2 'Depots and roadmap' (workmap stops T7, M8, M9, M10, M16). Create pipeline/analysis/notebooks/NB2a_depots.ipynb . A second agent builds the roadmap notebook NB2b after you, and it reads the tables you save, so finish with clean, saved tables.

Inputs: pipeline/analysis/handoff/ (lines_core.csv, duties.csv, fleet_baseline.csv, params.json), pipeline/evidence/tables/ (depots.csv, grid_nodes.csv, depot_line_evidence.csv, las_tablas.md, depot_findings.md), and pipeline/checks/verdicts/GATE_A.md and GATE_B.md for known problems.

Standing choices until the team lead says otherwise (state each as an assumption needing a team decision, and show the alternative as a sensitivity):
- Mandatory files keep all five established depots, as the brief lists them. The evidence that La Elipa is closed for works until about mid-2029 with its fleet running from Fuencarral is modelled as a labelled sensitivity (four active depots, La Elipa back from 2029), not in File 3.
- Use the real contracted power per depot found at Gate A as the connection estimate where it exists (it is direct evidence, so Evidenced), and say which tariff period it refers to; the charger-count proxy becomes the alternative hypothesis.
- Add depot pull-out and pull-in distance to each duty for the block-level range check, as Gate B asked.
- Keep Gate B's Opportunity labels for the six over-range lines and print what changes if they were Not_feasible.

Build, in this order, each with a short plain explanation and printed results:
1. Depot register (T7) from depots.csv: the five active depots with coordinates and 2021 counts. Print it.
2. Depot allocation (M8). Main rule, agreed with the team lead: assign each line to one primary depot so that total empty running is smallest, subject to a capacity cap per depot. Empty running for a line and a depot = straight-line distance from each terminal to the depot, times a stated detour factor, weighted by the line's peak buses. Caps = each depot's share of the 2021 bus counts applied to the total of peak buses, with a stated tolerance. Solve it transparently (a small assignment model with PuLP, or a clearly explained greedy with regret); print the objective, the load of each depot against its cap, and a per-line table. Alternative rule, required as the sensitivity: nearest depot with no cap. Show how many lines and buses change depot between the two, and compare both with the 2021 shares and with depot_line_evidence.csv (share of evidenced pairings matched).
   File 3 standard: buses_assigned = sum of peak_buses of the assigned lines; n_lines_assigned = their count.
3. Fleet and reserve reconciliation: the baseline fleet against the sum of line peaks; the implied reserve ratio; a justified rule to spread reserve buses over depots. This is documentation; reserves are never added into buses_assigned.
4. Depot energy and power (M9), exactly: night_energy_mwh = sum over assigned lines of peak_buses x energy_kwh_bus_day / 1000 (all lines, whatever their strategy); peak_mw_unmanaged = buses_assigned x 100 / 1000; peak_mw_managed = night_energy_mwh / (7 x 0.90).
5. Connection and readiness (M10). Main estimate per depot, agreed with the team lead: chargers publicly reported x 100 kW x a stated simultaneity factor (state the value and why). Where direct evidence of a depot's grid connection in MW exists, use it and set connection_evidence = Evidenced; otherwise Estimated. Where no charger figure exists, build a clearly labelled proxy and say so. readiness_status: Ready if peak_mw_managed <= connection; Upgrade if <= 1.5 x connection; Critical above. Alternative hypothesis, required as the sensitivity: spare capacity at the nearest relevant grid node (grid_nodes.csv) if available, otherwise a low / base / high range. Print readiness under each hypothesis and say which depots change label.
6. Opportunity-charging adjusted case (supplementary): depot energy if the lines labelled Opportunity take part of their energy at termini.
7. Las Tablas what-if (M16, supplementary): re-run the allocation with a sixth site from its sourced opening year and show the load removed from the most constrained depots. Never mix it into the mandatory tables.
8. One paragraph: does H2 hold? Which depot is the bottleneck, by how much, and how sure are we given the connection evidence?
Save to pipeline/analysis/handoff/ : depot_alloc.csv (line_id, depot_name, depot_alt_rule, deadhead_km_est), depots_model.csv (all File 3 columns except conversion_year, plus the alternative-hypothesis columns), las_tablas_whatif.csv . Execute the notebook.`,
      },
      {
        label: 'nb2-roadmap',
        prompt: `YOUR TASK: label nb2-roadmap. Build notebook NB2b, the roadmap notebook of NB2 'Depots and roadmap': create pipeline/analysis/notebooks/NB2b_roadmap.ipynb (workmap stops T8, M11-M15) and write the three mandatory files File_2.csv, File_3.csv and File_4.csv to pipeline/analysis/files/ . Read the depot notebook pipeline/analysis/notebooks/NB2a_depots.ipynb and load the tables it saves in a set-up cell; do not rewrite it and do not import from it.

Inputs: everything in pipeline/analysis/handoff/ , pipeline/evidence/tables/ (announced_plans.csv, unit_costs.csv, fleet_published_totals.csv, hydrogen_baseline.md, fleet_findings.md, emission_factors.csv, ze_lines_2025.csv), and the gate briefs so far. Re-read the brief's sections on Objective 3, FILE 2, FILE 3, FILE 4 and the six mandatory rules before coding.

Build, each with a short plain explanation and printed results:
1. Unit costs (T8) from unit_costs.csv with their classes; constant 2025 euros, ex VAT, undiscounted.
2. Rank and conversion years (M11), depot-led as agreed: order depots by readiness and cost to enable (Ready first; among equals, lower enabling cost per bus); inside a depot rank lines by CO2 avoided per euro of capex, then range margin, with daily passengers as tie-break. priority_rank unique 1..N. electrification_year 2025-2030: 2025 only for lines with line-level evidence of being fully zero-emission at the baseline (ze_at_baseline); the rest spread over 2026-2030 so that S1 reaches 100% by 31 Dec 2030, a better rank never has a later year, and the yearly bus requirement is as even as depot sequencing allows. Lines labelled Not_feasible still get a year (the brief says so). Depot conversion_year = the latest year among its lines.
3. Fleet ledger (M12) for S0 and S1, 2026-2035: year-end stock of battery-electric, hydrogen and CNG buses with explicit purchases and retirements each year (retire the oldest CNG first using the age profile; state the assumed service life). Both start from the same printed 31 Dec 2025 baseline. S0: the unadjusted pace from the fleet history, then an adjusted pace argued from announced_plans.csv; print both. S1: 100% zero-emission by 31 Dec 2030, held to 2035. The fleet total follows EMT's announced plans where a sourced figure exists, otherwise it stays constant; say which applies. Existing hydrogen buses are retained; no new hydrogen. If the baseline has another technology (hybrid, diesel), state how it is counted so that n_bev + n_h2 + n_cng = fleet_total.
   Line state: in S1 lines convert in their electrification_year; in S0 the same rank order applies, a line converting once cumulative electric stock covers its peak buses. Save pipeline/analysis/handoff/line_year_state.csv (line_id, scenario, year, tech).
4. Energy, fuel and CO2 (M13) per year and scenario, 365 service days: service km by technology and bus size (from the line states; also print the comparison with a simple fleet-share split for S0), electricity_mwh at grid input (battery energy / 0.90), cng_t, co2_t (CNG combustion + electricity generation; hydrogen zero tailpipe), and co2_avoided_t against the brief's counterfactual: the same fleet and service km as the scenario that year, with the zero-emission share of fleet and of service km held at the 31 Dec 2025 level, same factors.
5. Capex (M14): every bus purchased at the fixed prices (a sourced price for any CNG bus bought in S0), chargers at one 100 kW position per added electric bus, depot works and grid reinforcement where readiness is Upgrade or Critical, timed before the depot's conversion year. Print the components per year. Then the acceleration premium: the extra cumulative capex of S1 over S0 and the extra CO2 avoided, in euros per extra tonne; and the value of CNG buses retired before the end of their service life in S1. State the earliest credible year for 100% given delivery rates and depot works, with the reasoning.
6. Stress tests and ranges (M15), supplementary and labelled so: one-at-a-time sweeps on the depot allocation rule, the connection hypothesis, the reserve ratio, the bus-size assignment and the charger cost; then 1,000 random draws over the uncertain proxies (state each distribution) giving low / central / high bands for depot managed MW, readiness labels, total capex and cumulative CO2 avoided. Also compare the depot-led ranking with a plain city-wide ranking by CO2 per euro on capex timing, depots under works at the same time, and CO2 avoided. Say which conclusions are robust and which flip.
7. Write pipeline/analysis/files/File_2.csv (line_id, daily_km, peak_buses, km_per_bus_day, bus_type, energy_kwh_bus_day, charging_strategy, depot_name, priority_rank, electrification_year, co2_avoided_t_year), File_3.csv (depot_name, latitude, longitude, n_lines_assigned, buses_assigned, night_energy_mwh, peak_mw_unmanaged, peak_mw_managed, connection_mw_estimate, connection_evidence, readiness_status, conversion_year) and File_4.csv (year, scenario, fleet_total, n_bev, n_h2, n_cng, ze_share_pct, electricity_mwh, cng_t, co2_t, co2_avoided_t, capex_meur; exactly 20 rows, scenario 0 and 1). Exact names, order and types; ze_share_pct to one decimal.
8. Final cells: read the three files back from disk; print columns, dtypes, row counts and head(10); then PASS or FAIL for: File 3 n_lines_assigned, buses_assigned, night_energy_mwh and conversion_year reproduced from File 2; every File 2 depot_name present in File 3; priority_rank unique and consistent with electrification_year; n_bev + n_h2 + n_cng = fleet_total and ze_share_pct = 100 x (n_bev + n_h2) / fleet_total in every row; S1 share 100 and n_cng 0 for 2030-2035; and print the 31 Dec 2025 baseline.
9. One paragraph each: does H3 hold, and what is the recommended path with its conditions.
Execute NB2a and then NB2b, each from the top, so the two notebooks run in order.`,
      },
    ],
    check: `GATE C, Depots and roadmap. Review pipeline/analysis/notebooks/NB2a_depots.ipynb , pipeline/analysis/notebooks/NB2b_roadmap.ipynb and pipeline/analysis/files/File_2.csv, File_3.csv, File_4.csv.
Check at least, with your own code reading the saved files:
- Schema: exact column names, order, types and allowed category values from the brief; File 4 has exactly 20 rows; File 3 has the five active depots (Las Tablas only if substantiated); no empty mandatory cell.
- Rule 3: recompute File 3 n_lines_assigned, buses_assigned, night_energy_mwh, peak_mw_unmanaged, peak_mw_managed and conversion_year from File 2. Recompute the Rule 2 and Rule 4 labels. priority_rank unique and consistent with the years.
- File 4 identities in every row; S1 at 100 from 2030; both scenarios consistent with the printed baseline; purchases and retirements shown explicitly; the S0 unadjusted and adjusted pace both printed and argued; capex components visible; the counterfactual built as the brief defines it.
- Allocation: is any depot implausibly loaded against its 2021 size? Is the alternative rule shown with its effect?
- Connection estimates: does each trace to a row in depots.csv? Is anything marked Evidenced that is really a proxy? Is the alternative hypothesis shown with the label changes?
- At least two sensitivity tests present and labelled supplementary; the mandatory files use only the fixed parameters.
- Sanity of magnitudes: energy per bus, MW per depot, capex per bus, tonnes avoided. Flag anything a transport engineer would not believe.
- Are the H2 and H3 statements supported by the numbers, and do they survive the stress tests?
Workmap stops to report: f_depots, f_costs, m8, m9, m10, m16, m11, m12, m13, m14, m15, file2, file3, file4.
Next gate: D, benchmark and integration (NB3, NB4, File 1, simulation tables).`,
  },

  D: {
    name: 'Benchmark and integration',
    plain: 'comparing Madrid with four European capitals, cross-checking the four files and computing the day simulation tables',
    notebooks: true,
    sequential: false,
    builders: [
      {
        label: 'nb3-benchmark',
        prompt: `YOUR TASK: label nb3-benchmark. Build notebook pipeline/analysis/notebooks/NB3_benchmark.ipynb (workmap stops T9, M17, M18) and write pipeline/analysis/files/File_1.csv .

Inputs: pipeline/evidence/data_raw/peers/ and SOURCES_peers.csv, pipeline/evidence/tables/ (peer_feed_notes.md, peers.csv, peer_lessons.csv, peer_findings.md, electricity_factor.md), pipeline/analysis/files/File_2.csv, pipeline/analysis/handoff/fleet_baseline.csv and params.json, and NB1 for the distance method.

Build:
1. A timetable engine (M17): one function that takes a city settings block (feed path, reference date, perimeter filter, route types) and returns the bus lines active that day and their scheduled in-service km, using the same method as NB1 (active services from calendar and calendar_dates; distance from shape_dist_traveled when valid, otherwise from shape or stop geometry; no trip counted twice). The feeds are large: read stop_times in chunks and keep only what is needed. This reuse is the team's proof that the method generalises, so everything city-specific must live in the settings block, not in the code.
2. Run it on Helsinki in full, printing every filter step and count, and save pipeline/analysis/handoff/peer_run_helsinki.csv (line, trips, km). Validate against any published HSL annual bus km (annualise and compare, with the caveat stated).
3. Run it on Berlin, Brussels and Paris as far as each feed allows, with the perimeter filters from peer_feed_notes.md. Where a perimeter cannot be isolated exactly (Paris: the former RATP lines), state the proxy and its likely bias. Where a feed is unavailable, use a documented published figure and label it.
4. As a consistency test, run the same engine on the Madrid feed and compare with the File 2 totals.
5. File 1 (M18), one row per city (Madrid, Helsinki, Berlin, Brussels, Paris), columns in this order: city, operator, reference_date, n_bus_lines, daily_bus_km, fleet_total, ze_fleet, ze_share_pct, fleet_data_year, ze_target_year, charging_model, energy_full_bev_mwh_day, grid_co2_g_kwh, source_urls. Madrid: reference_date, n_bus_lines and daily_bus_km from File 2; fleet_total and ze_fleet from the 31 Dec 2025 baseline; grid factor = the fixed 2025 factor. energy_full_bev_mwh_day = daily_bus_km x 1.30 / 1000 for every city. ze_share_pct = ze_fleet / fleet_total x 100, one decimal. source_urls semicolon-separated, never empty. A value with no defensible estimate stays empty, not zero, and is listed.
6. Normalised comparisons (supplementary): km per bus per day, zero-emission share against target year, full-electric energy per bus; one chart.
7. Lessons for Madrid from peer_lessons.csv: a short table of the lessons that bear on our three-step story, each with its source and limits.
8. Final cells: read File_1.csv back; print columns, dtypes, rows and head(10); PASS or FAIL for Madrid daily_bus_km = sum of File 2 daily_km, Madrid n_bus_lines = File 2 row count, Madrid fleet = baseline.`,
      },
      {
        label: 'nb4-simulation',
        prompt: `YOUR TASK: label nb4-simulation. Build notebook pipeline/analysis/notebooks/NB4_integration_sim.ipynb (workmap stops M19, M20 and the simulation tables). The interactive HTML is NOT part of this task; you produce the checked data it will later display.

Inputs: pipeline/analysis/files/ (File_2, File_3, File_4; File_1 may not exist yet because the benchmark is being built in parallel), pipeline/analysis/handoff/ (duties.csv, duty_trips.csv, route_shapes.geojson, line_year_state.csv, depot_alloc.csv, depots_model.csv, las_tablas_whatif.csv, params.json).

Build:
1. Cross-file checks (M19): read each mandatory file exactly as saved; print columns, dtypes, rows and head(10); then every check of the brief's Rule 3 and the File 4 identities as PASS or FAIL with the two numbers. Checks that need File 1 run when the file exists and print SKIPPED otherwise; the gate reviewer re-executes the notebook once it does.
2. Day simulation (M20), supplementary and labelled as modelled. For a given scenario and year: each duty of a line that is electric that year starts the day full and drains at the fixed kWh per km of its line's bus type as its trips run. Usable battery = fixed range x fixed consumption (300 x 1.30 = 390 kWh standard, 240 x 1.85 = 444 kWh articulated), so the simulation agrees with the mandatory screening. A duty whose battery would go below zero is flagged, keeps running, and its shortfall in kWh is recorded; no terminal charging and no bus swap. After its last trip the bus returns to its depot. Charging in the 23:00-06:00 window in two modes: unmanaged (every bus draws 100 kW from 23:00, or from its arrival if later, until full) and managed (the depot's energy spread evenly over the window, per-bus power capped at 100 kW). Grid energy = battery energy / 0.90.
   Outputs in pipeline/analysis/handoff/sim/ : duty_battery.csv (scenario, year, duty_id, line_id, depot_name, bus_type, km, energy_kwh, min_soc_kwh, shortfall_kwh, flag), depot_hourly_load.csv (scenario, year, depot_name, mode, time_step, mw, connection_mw_estimate), duty_timeline.json (per duty: time and position breakpoints along its line shapes, compact, under 15 MB) and sim_summary.csv (scenario, year, depot_name, electric_duties, duties_short, peak_mw_unmanaged_sim, peak_mw_managed_sim, connection_mw_estimate, over_connection_unmanaged, over_connection_managed).
   Run it for S0 and S1 for every year 2026-2035 (the per-duty tables may keep only the years where a line's state changes).
3. Validation: for a fully converted depot, the daily battery energy in the simulation against File 3 night_energy_mwh (they should agree to rounding; explain any gap, such as duties not matching peak buses); the simulated managed MW against File 3 peak_mw_managed.
4. Two static charts saved under pipeline/analysis/handoff/sim/ : the depot load through the night for the most constrained depot in S1 2030, both modes, with the connection line; and the number of flagged duties by line.
5. One paragraph: what the simulation adds to H1 (how many duties run short, on which lines) and to H2 (which depots exceed their connection, in which mode, from which year).`,
      },
    ],
    check: `GATE D, Benchmark and integration. Review NB3_benchmark.ipynb, NB4_integration_sim.ipynb, pipeline/analysis/files/File_1.csv and pipeline/analysis/handoff/sim/.
First re-execute NB4 now that File 1 exists (from pipeline/analysis/notebooks: ../../.venv/Scripts/python.exe -m nbconvert --to notebook --execute --inplace NB4_integration_sim.ipynb --ExecutePreprocessor.timeout=3600) and confirm no check prints SKIPPED or FAIL. This re-execution is the one exception to the rule that you do not touch builders' files.
Check at least:
- File 1: schema, five rows, no empty source_urls, the Madrid row equal to the File 2 totals and the baseline, the energy formula, the share to one decimal, empty rather than zero where unknown, target years only for genuine zero-emission commitments.
- Helsinki: rerun the perimeter filter and the km for a sample of lines with your own code; is the comparison with the published figure fair? For the other cities, is every proxy stated?
- Re-open the citations behind fleet_total, ze_fleet and ze_target_year for each peer city.
- Simulation: the energy and MW validation against File 3; flagged duties consistent with duty km against range; tables complete for both scenarios; file sizes reasonable.
- Is the generalisability claim honest: is the city-specific logic really in the settings block?
Then write, in addition to GATE_D.md, pipeline/checks/verdicts/STORY.md (under 500 words, plain language): the three-step story with the final numbers, the recommendation and its conditions, what is robust and what depends on an assumption, and the full list of assumptions still open with who must decide each.
Workmap stops to report: f_peertrips, m17, m18, file1, m19, m20, o_sim, f_register.
Next: the HTML simulation (layer L4), the report and the pitch.`,
  },
}

const G = GATES[gate]
if (!G) throw new Error('Unknown gate "' + gate + '". Use A, B, C or D.')
const pre = COMMON + (G.notebooks ? NB_RULES : '')
const run = (b) => agent(pre + b.prompt, { label: b.label, phase: 'Build', agentType: 'general-purpose', model: 'opus' })

phase('Build')
log('Gate ' + gate + ' (' + G.name + '): ' + G.plain + '.')
let built = []
if (G.sequential) {
  for (const b of G.builders) {
    log('Starting ' + b.label + '.')
    built.push(await run(b))
  }
} else {
  built = await parallel(G.builders.map((b) => () => run(b)))
}
const reports = G.builders
  .map((b, i) => '### Report from ' + b.label + '\n' + (built[i] || '(this agent returned nothing: treat all its outputs as missing until you see them on disk)'))
  .join('\n\n')

phase('Gate check')
log('Gate ' + gate + ': an independent reviewer is now re-checking the outputs and writing the brief.')
const checkPrompt = (extra) =>
  COMMON + CHECK_COMMON(gate) + G.check + '\n\n' + extra + '\n\nBUILDER REPORTS (claims to verify)\n\n' + reports
let verdict = await agent(checkPrompt(''), { label: 'gate-' + gate + '-check', phase: 'Gate check', schema: VERDICT, agentType: 'general-purpose', model: 'opus' })

let repair = null
if (verdict && !verdict.pass && verdict.blocking && verdict.blocking.length) {
  phase('Repair')
  log('Gate ' + gate + ' did not pass. One repair pass on ' + verdict.blocking.length + ' blocking problem(s), then a re-check.')
  repair = await agent(
    pre +
      'YOUR TASK: label gate-' + gate + '-repair. The gate reviewer found blocking problems in the work of this gate. Fix exactly these in the files that own them, nothing else. Re-execute any notebook you change and confirm each fix with a printed check. If a problem cannot be fixed without inventing data, do not fix it: say so.\n\nBLOCKING PROBLEMS\n- ' +
      verdict.blocking.join('\n- ') +
      '\n\nOTHER PROBLEMS (fix only if trivial and safe)\n- ' +
      (verdict.problems || []).join('\n- ') +
      '\n\nReport what you changed, file by file, and anything you could not fix.',
    { label: 'gate-' + gate + '-repair', phase: 'Repair', agentType: 'general-purpose', model: 'opus' }
  )
  verdict = await agent(
    checkPrompt('THIS IS A RE-CHECK after one repair pass. Verify each earlier blocking problem is really fixed, check nothing else broke, and overwrite the brief. Earlier blocking problems:\n- ' + verdict.blocking.join('\n- ') + '\n\nRepair report (claims to verify):\n' + (repair || '(none)')),
    { label: 'gate-' + gate + '-recheck', phase: 'Repair', schema: VERDICT, agentType: 'general-purpose', model: 'opus' }
  )
}

log('Gate ' + gate + ' verdict: ' + (verdict ? (verdict.pass ? 'GO' : 'STOP') : 'no verdict returned') + '.')
return { gate: gate, name: G.name, verdict: verdict, repaired: !!repair, builderReports: built }
