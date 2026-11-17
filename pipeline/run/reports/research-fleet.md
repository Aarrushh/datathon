# research-fleet report (resume run, 2026-11-15)

Status: complete. A previous run built all outputs; this run checked them, re-ran
`pipeline/scripts/rf_validate.py` (all checks passed) and `rf_findings_numbers.py`
(numbers below reproduce), and wrote this report. No new web research this run.

## Files (pipeline/research/ unless noted)
| File | Rows | Classes |
|---|---|---|
| emission_factors.csv | 16 | V 12, D 4 |
| fleet_published_totals.csv | 16 | V 13, D 3 |
| announced_plans.csv | 28 | V 28 |
| articulated_lines.csv | 14 | V 6, P 8 |
| ze_lines_2025.csv | 46 | V 46 |
| unit_costs.csv | 29 | V 7, D 20, P 2 |
| hydrogen_baseline.md (+ hydrogen_baseline_evidence.csv, 31 rows) | 1,135 words | V 21, D 5, not_found 5 |
| fleet_findings.md | 521 words | |
| Supplementary: fleet_history_crosscheck (8), fleet_register_snapshots (9), fleet_age_profile_2025 (14), fleet_cng_retirement_age (5), s0_pace_options (40) | | |
| pipeline/gates/assumptions/research-fleet.csv | 19 | A 8, D 5, P 3, V 3 |
Scripts: pipeline/scripts/rf_*.py. Raw sources: pipeline/data_raw/.

## Key numbers
- CNG factor: 2.787 kg CO2e per kg CNG, TTW, buses M2/M3, 2025 (MITECO carbon-footprint calculator V32, sheet 10, row 168) V. Given per kg, so no density conversion needed. CO2-only alternative 2.719 V. Gives 1.254 / 1.812 kg CO2e per km at 0.45 / 0.65 kg/km.
- Electricity 2025, Spain national: 0.108393 t CO2e/MWh (Red Electrica) V; recomputed D matches; peninsular 0.086110 is an alternative only.
- Baseline 31 Dec 2025: 2,210 buses = 452 electric + 10 hydrogen + 1,748 CNG (D from EMT open-data register; Carta de Servicios 2026 leaflet prints 2,210, V). Other published totals: Principales cifras 2,150 (register after 60 CNG left in early 2026), accounts note 2,239 (456 / 10 / 1,773; probably buses owned, A), tender note 2,215 (mid-2025 register).
- Hydrogen: 10 fuel-cell buses, refuelled at EMT's Entrevias station with on-site electrolysis (opened 18 Nov 2024, about 11.3 M EUR) V.
- Fully zero-emission lines end 2025: 46 (45 electric, line 145 hydrogen) V from EMT/city statements; they carry 20.9% of peak buses, same as the ZE share of the fleet (D).
- Announced: 120-bus tender (Dec 2025) awarded Mar 2026: 50 Irizar 12 m + 40 eCitaro 12 m + 30 Solaris 18 m (line 34), at 615,000 / 800,000 EUR V. Budgets: 70 buses 2026, 65 in 2027 V. Targets: 100% ZE in 2033 (Aug 2023) then 2030 (Aug and Nov 2024) V; no purchase schedule after 2027.
- Unit costs: depot all-in per charging position 96k (Carabanchel 2024) to 152k (Sanchinarro estimate); 110,363 at Sanchinarro 2026 incl. grid (D). Plug-in depot charger installed 26,333 EUR (D). Grid per MW: no Spanish figure, proxy 150,000 EUR/MW (Germany, P). CNG bus 291,346 EUR (2021, D). Hydrogen bus 640,000 EUR (2022 tender, V).
- S0 argued: 70 (2026) + 65 (2027) then 76/yr (2021-2025 pace) gives 825 ZE buses in 2030 (37.3%; range 36.1-40.6%), 1,205 in 2035 (A).
- S1: 1,748 CNG to replace by 2030 = 350/yr = 4.6x pace; bus capex about 1,091 M EUR at fixed prices (D).

## Hypotheses
- H3 supported: the gap is pace and money (4.6x the historic rate; ~1.09 bn EUR buses), not technology.
- H2 indirect support: EMT's delivery timing follows depot works (Sanchinarro 2027, La Elipa 2029 earliest).
- H1 not tested here.

## Not found / thin
- Spanish grid connection cost per MW: not_found (no regulated EUR/MW above 250 kW); proxy used.
- Articulated lines: official evidence for line 34 only; 27 trade press plus Wikipedia (medium); 70 Wikipedia infobox only (P).
- 2026 deliveries of the 120 buses: none visible in register or news as of access date.
- CNG and hydrogen bus prices are 2021/2022 euros, not deflated.
- Five hydrogen detail items not_found (see hydrogen_baseline_evidence.csv).
- Minor wording mismatch: assumptions row articulated_lines says "27 and 34 evidenced"; fleet_findings rates 27 medium. Treat 34 as the only official one.

## Assumptions (pipeline/gates/assumptions/research-fleet.csv, 19 rows)
cng_co2_factor (V), electricity_co2_factor_2025 (V), baseline_fleet 2,210 (D), fleet_total_reconciliation (D), accounts_fleet_definition (A), ze_stock_2020 81 or 76 (D), articulated_lines (P), fully_ze_lines_2025 means every scheduled bus (A), s0_deliveries 70/65 (A), s0_pace_2028_2035 76/yr (A), cng_retirement_age 13-15 y (D), buses_per_charging_point 1.44 (V), hydrogen_upstream_emissions zero (A), hydrogen_fleet_constant 10 (A), s0_no_cng_purchases (A), depot_electrification_unit_cost 110k (P), grid_connection_cost_per_mw 150k (P), prices_not_deflated (A), la_elipa_opening_year 2029 (D).
