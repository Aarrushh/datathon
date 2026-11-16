# src-madrid report (layer L0: Madrid raw data, reference day, electricity factor)

Status: complete. Work done 14 Nov 2026; resumed and re-checked 15 Nov 2026 (no output changed except one re-check note in reference_day.md).

## Files produced
- pipeline/data_raw/SOURCES.csv : 46 rows (one per file, with bytes, sha256, UTC time, period, licence).
- pipeline/data_raw/emt_gtfs/ : transitemt.zip (notebook URL, 17,615,317 B, validity 14 Nov 2026 - 31 Dec 2027), gtfs_emt.zip (portal, validity 12 Nov 2026 - 31 Dec 2027), CKAN package JSON.
- pipeline/data_raw/emt_supply/ : 2026busoferta.zip/.csv (1 Jan - 30 Sep 2026), 202509ccr.csv, 202511ccr.csv, 202512ccr.csv (late 2025; no October 2025 file on the portal), field notes, CKAN JSON.
- pipeline/data_raw/emt_calendar/calendar.csv (1 Jan 2024 - 31 Dec 2027) + field notes.
- pipeline/data_raw/emt_lines/ : linesemt.csv, lines_detail.zip, field notes.
- pipeline/data_raw/emt_ridership/ : 2026demdialineafranjaanual.csv (1,026,041 rows, 1 Jan - 30 Sep 2026), 2019_2025_dem_linea_franja.zip (2025: 1,383,641 rows).
- pipeline/data_raw/fleet/ : vehicles.csv (copy of root file), vehicles_portal_download.csv (same rows), datastore_fields_vehicles.json (code dictionary for fuelType, typeCapacity, accesibility, colour).
- pipeline/data_raw/ree/ : six REE API JSON responses (national and peninsular, year and month), REE page, REE method PDF.
- pipeline/data_raw/madrid_calendars/, press_disruptions/, emt_published_figures/ : evidence for the reference day.
- pipeline/research/data_profile.md (+ data_profile_facts.json)
- pipeline/research/reference_day.md (+ reference_day_candidates.csv 32 rows, reference_day_line_check.csv 234 rows, reference_day_facts.json)
- pipeline/research/electricity_factor.md (+ electricity_factor_facts.json)
- pipeline/research/supply_daily_summary_2026.csv and ridership_daily_summary_2026.csv (273 rows each)
- pipeline/gates/assumptions/src-madrid.csv : 21 rows
- Scripts: pipeline/scripts/src_madrid_download.py, src_madrid_refday.py, src_madrid_elec_factor.py, src_madrid_verify.py, src_madrid_recheck.py

## Key numbers
- Electricity factor, Spain 2025, national, generation-based, direct emissions (CO2 + N2O as CO2eq): 0.1084 tCO2eq/MWh = 108.4 g/kWh. Class V (REE publishes it; our division 29,526,808.344 t / 272,405,349.550 MWh reproduces it, D). Request URL: https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year ; denominator: same with /estructura-generacion. Peninsular sensitivity 0.0861 (supplementary). Value drifted from 0.108423523 (earlier Nov call) to 0.108392909; both round to 0.1084. Hard-code it.
- Reference day: no date is covered by both feed and supply (feed starts 14 Nov 2026; supply ends 30 Sep 2026; gap 45 days). Recommended pair: timetable Wed 18 Nov 2026 (D), supply Wed 30 Sep 2026 (P). Both checked against feed calendar_dates (no exceptions on 17-18 Nov), city holiday CSV (working days), BOCM school order 2034/2026 (school days), EMT calendar (LA, winter season IV, no flag), CRTM status page (no strike as of 14 Nov). Two-sentence justification is in reference_day.md.
- Proxy check: 2025 late-Sep vs mid-Nov Tue/Wed median sum of line peaks differ by +0.07 % (D).
- 18 Nov 2026: 234 lines, 38,396 trips, 338,946.3 service km (D). 30 Sep 2026: 232 lines with supply, sum of line peaks 1,998 buses (D). SE730 and SE766 are in the feed but not in supply: proxy 1 bus each, so File 2 has 234 rows.
- Fleet active 31 Dec 2025: 2,210 buses (matches EMT published 2,210, V); 462 zero-emission (20.9 %); all 85 articulated are CNG.
- Ridership grain: per line, per day, per hour band; counts passengers per line (boardings, a transfer counted on each line; P). 2025 total 512,085,714 equals EMT published figure (V).

## Story
- H1 supported (D, average screen only): 226 of 232 lines average under 300 km per peak bus on the recommended pair; 224-226 on any late-September regular day. 22 lines within one bus of the limit need duty-level checking.
- H2: untested by this work.
- H3: untested; the factor sets the size of the emission gain (standard bus about 0.157 kgCO2eq/km at the plug with 0.90 efficiency, D).

## Not found or not finished
- October 2026 supply file: not yet published (re-checked 14 Nov 2026 23:56 UTC). If it appears before freeze, switch supply date to Wed 21 Oct 2026 (not 28 Oct, flagged EV).
- October 2025 supply file: not on portal.
- An older feed build covering September 2026: not found on EMT portal; third-party archives need accounts (not tried).
- Meaning of EMT calendar flag "BBB", day type EV cause on 28 Oct, depo and grpLin code dictionaries: not_found.
- REData licence statement: not_found.
- 18 Nov is in the future at time of analysis; re-check disruptions after that date.

## Assumptions introduced (all in pipeline/gates/assumptions/src-madrid.csv)
reference_date_timetable (D); supply_proxy_date (P); no_disruption_on_reference_date (A); peak_buses_SE730_SE766 = 1 (D); file2_row_count 234 (D); frozen_feed_snapshot (D); gtfs_frequencies_ignored (D); shape_distance_unit metres (D); emt_calendar_code_meaning; emt_calendar_flag_BBB treated as not regular (A); school_calendar_scope (A); day_after_holiday_excluded (A); electricity_factor_2025 (V); electricity_factor_scope_national (D); ridership_counts_boardings (P); ridership_M_bands (D); fleet_active_rule (D); depot_code_in_lines_file (P); temporary_lines_group_171 (P); supply_is_observed_service (V); annualisation_overstates_km (D: 123.7 M km vs 101.9 M published for 2025).
