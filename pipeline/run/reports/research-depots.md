# research-depots report (2026-11-15)

## Files (pipeline/research/ unless noted)
- depots.csv: 6 rows (5 centres + Las Tablas planned). Existing from an earlier run, checked, kept.
- depot_supply_points.csv: 16 rows, supplementary (contracted kW per CUPS, metered hourly max). Kept.
- grid_nodes.csv: 98 rows (i-DE table 2026-11-04, UFD table 2026-11-01; nearest substations per depot, both distributors). Kept.
- depot_line_evidence.csv: 443 rows (234 EMT open-data rows via decoded depot code, 205 Wikipedia rows, 4 official press rows). Kept.
- las_tablas.md: new this run.
- depot_findings.md: new this run.
- pipeline/gates/assumptions/research-depots.csv: 22 rows (19 kept, 3 added, 1 updated).

## Key numbers
- Contracted access power Feb 2025 [V, EMT tender 24/141/2 annex]: Carabanchel 17.3 MW (15.0 on e-bus lines), Fuencarral 7.75, Sanchinarro 3.235, Entrevias 2.65, La Elipa 0.04 (closed since 7 Mar 2022).
- Chargers [V]: Carabanchel 320 (230 pantograph + 90 plug); Fuencarral 20 pantographs (+ about 40 plugs, D residual); Sanchinarro 20 plugs (114 pantographs contracted Mar 2026); Entrevias 10; La Elipa 0 (318 planned).
- Planned connections [V]: Sanchinarro 8 MW main + 5 MW backup (2027 earliest, D); La Elipa substation up to 20 MW (about mid-2029, D); Las Tablas substation and HV line, MW not published.
- Las Tablas [V]: 620 buses (650 in 2024, 680 in Sept 2025 EMT file), 95,000 m2, design awarded 28 Mar 2026 for 12 months. Opening not published; A: 2030/2031/2032.
- H2 test [D, brief parameters, all-standard]: managed overnight need Carabanchel 15.3 MW vs 17.3 contracted (Ready if managed; 45.8 MW unmanaged); Fuencarral 16.2 (26.7 with La Elipa fleet) vs 7.75; Entrevias 13.3 vs 2.65; Sanchinarro 14.6 vs 3.2 (8 planned). H2 supported.
- Connection hypothesis low/base/high (MW): Carabanchel 15.0/17.3/20.0; Fuencarral 7.3/7.75/10.3; La Elipa 0 until 2030/20/20; Entrevias 2.2/2.65/10.2; Sanchinarro 3.2/8.0/13.0.

## Not found
- Electric buses based per depot (proxy only). Design capacity of Carabanchel, Fuencarral, Entrevias. Fuencarral closure date. Las Tablas MW, chargers, distributor, works dates. Per-depot plug split (two EMT totals disagree: 160 vs 63 plugs).

## Assumptions added this run
- depot_charging_need_managed_mw (D with A), connection_mw_hypothesis_low_base_high (V base, A/P bounds), contracted_power_is_working_limit (V practice, A as 2030 cap); las_tablas_opening_year updated to 2030/2031/2032.
