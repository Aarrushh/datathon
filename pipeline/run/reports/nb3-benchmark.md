# nb3-benchmark report (workmap T9, M17, M18)

## Files produced
- `pipeline/notebooks/NB3_benchmark.ipynb`: 33 cells, executed locally with nbconvert, 0 error cells, about 1.5 min run time. Built by `pipeline/scripts/nb3_build.py`; the engine source is `pipeline/scripts/nb3_engine_src.py` (embedded in the notebook).
- `pipeline/files/File_1.csv`: 5 rows, 14 columns in the brief's order.
- `pipeline/handoff/peer_run_helsinki.csv`: 390 rows (line, trips, km).
- Supplementary: `handoff/peer_run_lines.csv` (1,449 line rows, 6 runs incl. Paris_A and Madrid), `handoff/peer_run_summary.csv` (6), `handoff/peer_run_steps.csv` (110 filter-step rows), `handoff/file1_field_evidence.csv` (37 field-level V/D/P/A tags with sources), `handoff/nb3_lessons.csv` (14), `handoff/nb3_benchmark_chart.png`.
- `pipeline/gates/assumptions/nb3-benchmark.csv`: 12 rows.

## File 1 (reference date 2026-11-18 for every city)
| city | lines | daily_bus_km | fleet | ze | ze % | target | charging | MWh/day | g/kWh |
|---|---|---|---|---|---|---|---|---|---|
| Madrid | 234 D | 338,944.68 D | 2,210 D | 462 D | 20.9 | 2030 V | Depot D | 440.628 | 108.4 V |
| Helsinki | 390 D | 289,726.94 D | 1,304 P | 600 V | 46.0 | 2035 V | Depot D | 376.645 | 24 V |
| Berlin | 215 D | 291,769.91 D | 1,532 V | 277 V | 18.1 | empty | Depot D | 379.301 | 291 V |
| Brussels | 53 D | 96,576.95 D | 862 V | 93 V | 10.8 | 2035 V | Mixed V | 125.550 | 160 V |
| Paris (reading B) | 303 P | 523,071.20 P | 4,700 P | 1,100 P | 23.4 | empty | Depot V | 679.993 | 35 V |

Empty by design: ze_target_year for Berlin (2030 law allows non-fossil fuels, HVO) and Paris ("100 % propre" includes biomethane). Peer fleet, target, charging and grid values come unchanged from `research/peers.csv` (research-peers); their proxies (Helsinki 1,304; Paris 4,700 / 1,100) are registered in `gates/assumptions/research-peers.csv`.

## Checks (all PASS in the final notebook cell)
Madrid daily_bus_km 338,944.68 = File 2 sum; n_bus_lines 234 = File 2 rows; fleet 2,210 and ze 462 = baseline; reference date = params GTFS_DATE; grid 108.4 = REE fixed; column order; 5 rows; energy formula (max gap 0.0004); ze_share (max gap 0.019); source_urls in every row; no zero in place of missing values.
Engine on Madrid: 234 lines, 338,944.76 km against File 2 338,944.68 (gap +0.08 km, 0 lines differ by more than 0.01 km). This shows the method generalises.

## Validation against published annual bus km (supplementary)
| city | day x365 | week mix x365/7 | published 2025 | ratio (week mix) |
|---|---|---|---|---|
| Helsinki | 105.75 M | 95.63 M | about 93 M line-km (HSL board 11.03.2025) | 1.028 |
| Berlin | 106.50 M | 98.33 M | 89.7 M Nutzwagen-km (BVG in Zahlen 2025) | 1.096 (about 1.01 without the 8% subcontracted service) |
| Brussels | 35.25 M | 31.92 M | 29.23 M (STIB statistics 2025) | 1.092 |
| Madrid | 123.71 M | 110.37 M | 101.90 M (EMT) | 1.083 |
| Paris B | 190.92 M | 174.52 M | not_found | - |
Caveat: November is a winter week and the published figures are whole years, which include lighter summer timetables. Ratios a few percent above 1 are expected.

## Story
- H1 supported at network level only: fleet-average km per bus per day is 111 to 222 km in all five cities, below the 240 km articulated range (Madrid 153 km, 51% of the 300 km standard range). Battery kWh per bus per day is 145 to 289, against 630 kWh per 100 kW charger per night. Qualified by Berlin and Brussels, which add terminus charging for articulated or long duties. This is not a duty-level test.
- H2 supported by the lessons, not by new numbers: 6 lessons (Paris 10-15 MW per depot, STIB "cannot all charge at once", Berlin depots set the pace, load management and smart charging, grid lead times of 6 months to 5 years).
- H3: no peer with a zero-emission target has a date before 2035. Madrid's 2030 needs +15.8 percentage points a year from 20.9%, against 5.4 (Helsinki) and 8.9 (Brussels). Berlin slipped from 2030 to 2035. A Paris depot conversion took about 3 years.

## Not found or not finished
- Paris published annual bus km: not_found in the saved RATP and IDFM documents. Paris km are not validated.
- Paris perimeter is a proxy (reading B). Reading A gives 254 lines and 449,719 km (-14.0%). The team lead's A/B decision is still open (GATE_A).
- Helsinki line count: 390 by the brief's rule, against HSL's published 268 routes (260 after merging letter suffixes).

## Assumptions introduced (gates/assumptions/nb3-benchmark.csv)
peer_reference_date (Wed 18 Nov); paris_perimeter_reading_file1 (B); peer_line_count_rule; peer_trip_km_without_stop_distance (full shape length); duplicate_trip_rule; frequencies_not_expanded; madrid_ze_target_year (2030, latest statement, earlier 2033); madrid_charging_model (Depot); annual_km_validation_method; bvg_nutzwagenkm_comparability; km_per_bus_fleet_denominator; paris_validation_not_found.
