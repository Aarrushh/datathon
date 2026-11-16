# nb4-simulation report (NB4: M19 cross-file checks, M20 day simulation)

## Files produced
- `pipeline/notebooks/NB4_integration_sim.ipynb`: 43 cells, executed with nbconvert, 0 error cells, 0 stderr outputs. 75 checks: 75 PASS, 0 FAIL, 0 SKIPPED (File_1.csv appeared during the task, so its 11 checks ran and passed).
- `pipeline/scripts/nb4_build.py`: builds the notebook with nbformat. `pipeline/scripts/nb4_text.md`: section 5 paragraph, inserted by the build. `pipeline/scripts/nb4_dump.py`: prints a notebook's outputs (helper).
- `pipeline/handoff/sim/` (all supplementary, labelled modelled):
  - `duty_battery.csv`: 25,852 rows (electric duties x scenario x year, all years 2026-2035 kept). Brief columns first (scenario, year, duty_id, line_id, depot_name, bus_type, km, energy_kwh, min_soc_kwh, shortfall_kwh, flag), then extras: depot_run_km, energy_total_kwh, usable_kwh, arrive_depot, in_window, unmet_managed_kwh. `km` and `energy_kwh` are service only (comparable with File 3); `min_soc_kwh`/`shortfall_kwh`/`flag` include depot runs.
  - `depot_hourly_load.csv`: 8,000 rows (2 scen x 10 years x 5 depots x 2 modes x 40 steps of 15 min, 23:00-09:00). Columns as specified; `time_step` is "HH:MM".
  - `sim_summary.csv`: 100 rows. Specified columns, then extras: battery_mwh_service, battery_mwh_window, grid_mwh_unmanaged, grid_mwh_managed, shortfall_mwh, outside_window_mwh, unmet_managed_mwh, unmanaged_after_0600_mwh, connection_mw_committed, over_committed_managed.
  - `duty_timeline.json`: 2,106 duties, 38,396 trips, 1.13 MB. Per duty: line, depot index, bus type, [leave depot, first dep], [last arr, back at depot], per trip [shape index into route_shapes.geojson, dep s, arr s, kWh at trip end]. 100% of trip shapes found in the geojson.
  - `m19_checks.csv` (75 rows), `first_year_over_connection.csv` (10), `sens_pullout_deadline_S1_2030.csv` (5).
  - `chart_depot_night_load.png` (Entrevías, S1 2030, both modes, connection line), `chart_flagged_duties_by_line.png`.
- `pipeline/gates/assumptions/nb4-simulation.csv`: 12 rows.

Rebuild: `pipeline/.venv/Scripts/python.exe -I pipeline/scripts/nb4_build.py`, then from pipeline/notebooks:
`../.venv/Scripts/python.exe -m nbconvert --to notebook --execute --inplace NB4_integration_sim.ipynb --ExecutePreprocessor.timeout=3600` (about 10 s).

## M19 checks (all PASS)
Columns and order of Files 1-4 against the brief; Rule 3 per depot (n_lines, buses, night MWh, conversion_year from File 2); all File 2 depots in File 3; rank unique 1..234 and years non-decreasing by rank; Madrid File 1 daily_bus_km 338,944.68 = sum File 2, n_bus_lines 234, fleet 2,210 and ze 462 = baseline, reference_date 2026-11-18 = File 2, grid factor 108.4 vs 108.39 g/kWh; File 1 ze_share and energy formula; File 2 km/bus, energy, Rule 2; File 3 unmanaged/managed formulas, Rule 4 labels; File 4: 20 rows, n_bev+n_h2+n_cng = fleet_total, ze_share, S1 = 100% 2030-2035, co2_t = CNG x 2.787 + MWh x 0.10839 (max gap 0.002 t), co2_t + co2_avoided_t = 130,410.6 t every row, S1 2030 electricity 180,235.383 vs (File 3 MWh - line 145) x 365/0.9 = 180,235.426.

## M20 key numbers
- Validation, every line electric: simulated service battery energy = File 3 night_energy_mwh at all five depots (gap 0.000). Window energy = service + depot runs (+4.0 to +7.1 MWh) - shortfall (0.2 to 4.1) - night-line energy outside the window (1.3 to 3.6). Managed peak vs File 3: +3.8% Carabanchel, +2.4% Entrevías, +2.4% Fuencarral, +3.9% La Elipa, -4.7% Sanchinarro. Unmanaged peak is 12-22% below File 3 (staggered returns; 2,106 duties vs 2,000 peak buses).
- S1 2030: line 145 (hydrogen, Entrevías) is not charged, so the Entrevías gap is -2.726 MWh = its File 3 energy (PASS).
- H1: S1 2030, 93 of 2,098 duties (4.4%) short with depot runs, 72 on service km alone, on 30 of 233 lines; shortfall 7.55 MWh/day = 1.6% of energy. 6 Opportunity lines (203, 200, 164, 179, 112, 88) hold 25 short duties; 24 Depot-labelled lines hold 68 (A 9 of 16, 162 6, 115 6, 165 5, E5 5...). One articulated duty (line 70). Short-duty counts equal NB2's over-range counts (95 / 74 all duties).
- H2: first year the simulated peak exceeds the File 3 connection:
  - S1 unmanaged: Carabanchel 2026, Entrevías 2026, Sanchinarro 2027, Fuencarral 2028, La Elipa 2030.
  - S1 managed: Sanchinarro 2027, Fuencarral 2028, Entrevías 2029; Carabanchel (16.07 vs 17.3 MW in 2030) and La Elipa (11.93 vs 20) never.
  - S0 managed: Sanchinarro 2029, Fuencarral 2033, Entrevías 2035. S0 unmanaged: Carabanchel and Entrevías 2026, Sanchinarro 2028, Fuencarral 2033. S0 never converts La Elipa lines by 2035.
  - Most constrained in S1 2030: Entrevías, managed 13.12 MW = 4.95 x 2.65 MW; unmanaged 32.1 MW.
- Sensitivity (each bus must finish by its own next pull-out, 503 of 2,106 duties leave before 06:00): no managed peak changes in S1 2030; unmet energy +0.10 MWh at Fuencarral.

## Verdict
- H1 supported: range limits a named 4.4% of duties (1.6% of energy), mostly on lines the peak-bus screen labels Depot. This is the Rule 2 vehicle-block sensitivity.
- H2 supported: unmanaged charging breaks every depot's connection; managed charging keeps Carabanchel and La Elipa inside it, and Sanchinarro, Fuencarral and Entrevías exceed it from the year their lines convert.

## Not done or open
- Not run on pandas 2 (Colab); code avoids pandas 3-only features. Not run on Colab itself.
- No researched values were introduced; everything is D from the handoff tables or A (register). The connection timeline column reuses NB2's V/D values without re-opening sources.
- File_1.csv was written by NB3 while this task ran; the File 1 checks were executed on that version. If File_1 changes, re-execute NB4.
- The HTML is not part of this task.

## Assumptions introduced (gates/assumptions/nb4-simulation.csv)
Usable battery = range x kWh/km (D); depot-run speed 20 km/h (A); depot runs drain the battery (D); recharge capped at usable battery, shortfall not charged at night (A); 85 night-line duties returning after 06:00 charge outside the window (A); window ends 06:00 for every bus (A, sensitivity run); unmanaged 100 kW grid side (A, File 3 definition); managed rule = flattest feasible load, 100 kW cap, 15-min steps, arrival rounded up (A); one bus per duty (D); electric state from line_year_state, hydrogen line never charged (D); committed-works connection timeline from NB2 (V/D, supplementary column); 15-minute time step (A).
