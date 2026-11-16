# nb1-lines report (Gate B builder)

Written 15 Nov 2026. Notebook executed locally (pandas 3.1.1), no error cell, every code cell has output. Also executed once in a scratch pandas 2.2.3 environment: same results (4 cells of duty_km_mean differ in the third decimal from rounding ties).

## Files produced
| Path | Rows | Note |
|---|---|---|
| pipeline/notebooks/NB1_lines_fleet.ipynb | 57 cells | built by pipeline/scripts/nb1_build.py from EMT_lines_buses1.ipynb (original untouched) |
| pipeline/scripts/nb1_build.py | - | nbformat builder; rebuild then run nbconvert from pipeline/notebooks |
| pipeline/handoff/lines_core.csv | 234 | exact columns from the task |
| pipeline/handoff/duties.csv | 2,106 | one row per GTFS block |
| pipeline/handoff/duty_trips.csv | 38,396 | every reference-day trip |
| pipeline/handoff/route_shapes.geojson | 468 features (234 lines x 2 directions) | 0.75 MB, Douglas-Peucker ~5 m, 192,921 -> 33,499 points |
| pipeline/handoff/fleet_baseline.csv | 6 | technology x size, with age bands |
| pipeline/handoff/fleet_history.csv | 6 | year-ends 2020-2025 |
| pipeline/handoff/params.json | 28 keys | settings + RESOLVED block (factors, totals, S0 pace) |
| pipeline/handoff/nb1_lines_full.csv | 234 x 89 | full working table (supplementary std12/art18 columns kept) |
| pipeline/handoff/nb1_exceptions.csv, nb1_action_items.csv, nb1_fleet_by_model.csv | 30 / 5 / 18 | from the team notebook logic |
| pipeline/gates/assumptions/nb1-lines.csv | 18 | every assumption and proxy below |

## Key numbers (class D unless marked)
- Reference pair: timetable Wed 18 Nov 2026 (D); supply Wed 30 Sep 2026 (P stand-in). Rule check (same weekday, EMT calendar LA, season IV, no BBB flag) picks 30 Sep: PASS.
- Lines: 234 (all with a trip on 18 Nov). 232 peak_buses from supply (V, max over hour bands, never the sum); SE730 and SE766 = 1 each (P, timetable peak). Line types: day 185, night 32, temporary 7 (grpLin 171), university 5, special 4, airport 1.
- daily_km total 338,944.7; sum of peak_buses 2,000; 2,106 duties.
- Ridership (T4): per line, per day, per hour band, so per line is supported. 30 Sep 2026: 1,804,139 passengers, coverage 232/234 (SE730, SE766 empty).
- Fleet baseline 31 Dec 2025 (dateIni <= d < dateEnd): 2,210 = CNG 1,748 (1,650 standard, 85 articulated, 13 other) + battery-electric 452 (408 standard, 44 other) + hydrogen 10. ZE 462 (20.9%). Mean age CNG standard 6.4 y, CNG articulated 10.2 y, BEV 2.8 y.
- Reconciliation: Carta de Servicios 2,210 (diff 0); 2025 accounts note 456/10/1,773 = 2,239 (ours -4 BEV, -25 CNG: accounts count buses owned); web page 2,150 (+60: count after 60 CNG retirements Jan-Mar 2026).
- Fleet history ZE stock: 2020 76, 2021 125, 2022 175, 2023 265, 2024 380, 2025 462. Unadjusted S0 pace = (462 - 76) / 5 = 77.2 per year. If the 5 plug-in CNG hybrids (coded EL and GN) count as ZE in 2020: 76.2. research/s0_pace_options.csv uses 76; NB2 must pick one and say so.
- Bus size (M4): Articulated 5 lines / 76 peak buses: 34 (V), 27 (V, 2012 trade press + Wikipedia), 70 (P, Wikipedia infobox only), 136 and 141 (P, demand proxy). Cap = floor(85 x 2,000/2,210) = 76. Checks: 76 <= 85 stock PASS; 76 <= 76 cap PASS. Standard 229 (46 ZE lines tagged D, 183 default A).
- Strategy (M5): Depot 228, Opportunity 6 (88, 112, 164, 179, 200, 203), Not_feasible 0. Rule: Opportunity if shortfall per bus / (trips_day / peak_buses) needs <= 5 min per terminal arrival at 360 kW x 0.90. Needed: 200 1.6 min, 203 1.9 min, others <= 0.3 min. At 150 kW and 3 min: 4 of 6 Opportunity. Brief extremes printed (6 Opportunity or 6 Not_feasible).
- Finding: the EMT feed has no measurable terminal layover (median gap between trips of a block 13 s; 1 of 36,290 gaps is 5-60 min). The task's example rule (layover-based) would make all 6 lines Not_feasible; it was replaced by the arrival-based rule above, recorded as assumption.
- CO2 (M6): CNG 2.787 kg CO2e/kg (V, MITECO calculator V32, sheet 10 row 168, 2025); electricity 0.108393 t CO2e/MWh (V, REE API tCO2 eq./MWh national 2025, read from the frozen JSON). Network avoided 137,911 t CO2e/yr (CNG 157,567 - electricity 19,656). All 234 lines positive. 27,036 t/yr sits on lines already ZE at baseline (brief: compute for all lines).
- M7a: daily km x 365 = 123.7 M km vs 101.9 M published (ratio 1.214); feed day mix (one week x 365/7) 110.4 M (1.083, supplementary). Lines 234 (227 without temporary) vs 228 published. Peak sum 2,000 = 90.5% of fleet (reserve 9.5%).
- M7b block view, lines over range: average 6; max duty km 26; first-to-last span 29; off-peak buses 29 (of 232). Duties within range: 2,032 of 2,106 (96.5%). Lines with every duty within range: 208 of 234. 20 lines are Depot on average but have a duty over range (e.g. 162 401 km, A 376 km, E5 355 km, 165 354 km).
- M7c test: at-risk lines (any duty over range) have longer routes (median 12.8 vs 8.9 km, Mann-Whitney p = 0.0001; logit odds x4.8 per SD). Service hours alone p = 0.19, but with route length held fixed odds x5.1 (p = 0.001). No night line (Fisher p = 0.031) and no articulated line (p = 1.0) at risk. Night and articulated were left out of the logit (separation).
- ze_at_baseline: 46 of 46 research lines matched by route_id (45 BEV + 145 hydrogen).

## Story verdict
H1 supported. 228 of 234 lines (97%) pass the brief's depot screen; 96.5% of duties and 208 of 234 lines (89%) pass the stricter block view. Range risk is concentrated in long routes (26 lines, median 12.8 km route length). Caveats: duty km excludes empty depot runs (NB2 must add them, which will push more lines over); articulated result rests on 5 lines, 3 proxy. H2 and H3 untested here.

## Not found / not finished
- No scheduled terminal layovers in the GTFS (structural; see above).
- Line-to-articulated evidence beyond 27, 34 (official) and 70 (Wikipedia) not found at Gate A; not searched again.
- October 2026 supply not published (per Gate A); not re-checked in this run.
- Nothing blocked; no downloads made (all raw files read from data_raw).

## Assumptions introduced (all in pipeline/gates/assumptions/nb1-lines.csv)
supply date stand-in (P); SE730/SE766 peak = 1 (P); ridership date = 30 Sep (P); articulated evidence selection (A); line 70 articulated (P); articulated cap with fleet reserve share, 76 (A); demand proxy lines 136, 141 (P); ZE lines Standard (D); opportunity rule 5 min per arrival (A); 360 kW opportunity charger (A); recovery time inside trip times usable for top-up (A, open); duty = GTFS block, no deadhead (A); span-proxy speed (A, sensitivity only); plug-in hybrids not ZE (D); age definition (D); temporary line type from grpLin 171 (P); CNG CO2e factor choice (V); x365 annualisation disclosure (V).

## Notes for NB2
- Read peak_buses, bus_type, energy from lines_core.csv; params.json RESOLVED holds the two factors, S0 pace 77.2 and baseline totals.
- duties.csv has no route_id column (task schema); join on line_id = route_short_name (unique).
- Column `flags` uses "none" when no flag.
