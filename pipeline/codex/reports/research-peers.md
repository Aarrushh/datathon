# research-peers report (stops S14, S15)

## Status
Complete. A previous run did the downloads, the research and wrote `pipeline/scripts/peers_build_tables.py`,
but had not produced the output tables or the two markdown notes. This run executed the build script,
re-checked the key quotes against the saved source texts (all found), inspected the feeds, and wrote
the notes. No new web research in this run.

## Files
- `pipeline/data_raw/SOURCES_peers.csv`: 7 rows (4 feeds, Paris 2025-12-31 snapshot, EEA and Ember grid files; bytes and sha256 recomputed).
- `pipeline/research/peers.csv`: 28 rows (4 cities x 7 fields).
- `pipeline/research/peer_lessons.csv`: 20 rows (5 per city).
- `pipeline/research/peer_feed_notes.md`: validity, perimeter filter, shapes, sizes, reference dates.
- `pipeline/research/peer_findings.md`: data quality per city, proxies.
- `pipeline/gates/assumptions/research-peers.csv`: 15 rows.
- Supporting, already present: `peer_feed_stats.csv` (10 rows), `peer_refday_candidates.csv`, `peer_paris_ratp_lines_20251231.csv` (309 rows), `peer_refday_scan_*.csv`.
- New script: `pipeline/scripts/peers_feed_notes_facts.py`.
- Feeds: `pipeline/data_raw/peers/{helsinki/hsl.zip, berlin/vbb_gtfs.zip, brussels/stib_gtfs.zip, paris/IDFM-gtfs.zip, paris_snapshot_20251231/IDFM-gtfs_20251231.zip}`. None needed a key or login.

## Key numbers
| City | fleet_total | ze_fleet | ze_share | ze_target | charging | grid g/kWh |
|---|---|---|---|---|---|---|
| Helsinki | 1,304 P (range 1,154-1,304) | 600 V | 46.0% P | 2035 V (read as buses) | Depot D | 24 V |
| Berlin | 1,532 V (31.12.2025) | 277 V | 18.1% D | empty (2030 law allows HVO) | Depot D | 291 V |
| Brussels | 862 V | 93 V | 10.8% D | 2035 V | Mixed V | 160 V |
| Paris | 4,700 P | 1,100 P | 23.4% P | empty ("100% propre" incl. biomethane) | Depot V | 35 V |
Grid factors: EEA indicator, 2025 country estimates, g CO2e/kWh generated (published 2026-11-09).

Feed filters: Helsinki route_type 700-799 (390 active routes, 19,286 trips on Tue 17 Nov 2026);
Berlin agency_id 796 and route_type 700 (215 routes, 29,209 trips); Brussels route_type 3 (52-53 routes,
11,013 trips); Paris fixed route_id list from the 2025-12-31 snapshot, reading A 253 / B 302 active routes.
Preliminary km (trips x shape length, not File 1): HEL 288.5k, BER 291.8k, BRU 95.3k, PAR-B 522.9k, PAR-A 449.6k.
shape_dist_traveled: yes in Helsinki and Brussels (km), no in Berlin and Paris.
Reference dates proposed: Tue 2026-11-17 / Wed 2026-11-18, all cities (fallback 24/25 Nov).

## Story
Supports H2: Paris depots need "environ 10 à 15 MW par centre"; STIB says buses cannot all charge at once;
Berlin's 2030 target failed mainly on depot construction delays. Qualifies H1: Brussels (81 of 93 e-buses
articulated) and Berlin use terminus charging for articulated or long duties. Bears on H3 timing: Berlin
2030 -> 2035; Brussels and Helsinki 2035; Paris depot conversion about 3 years (2021 to Aug 2024).

## Not found / open
- HSL total bus fleet (proxy used). HSL electric count has year, not day.
- BVG subcontractor fleet (about 8% of service) not found.
- Paris exact fleet at 31 Dec 2025 (rounded press figures only); perimeter reading A vs B needs team lead.
- Flemish-community school calendar for Brussels not checked.
- Licence texts for IDFM (Licence Mobilite) and EEA not read in full; Belgian Mobility terms show a consent box that was not clicked (file taken from the direct link).

## Assumptions (pipeline/gates/assumptions/research-peers.csv)
peer_reference_date; paris_perimeter_reading; paris_line_list_source; paris_fleet_total; paris_ze_fleet;
helsinki_fleet_total; helsinki_ze_fleet_stock_date; berlin_fleet_excludes_subcontractors;
brussels_fleet_includes_taxibus; ze_target_year_rule; charging_model_rule; peer_grid_factor_source;
peer_km_method; peer_line_count_rule; helsinki_bus_route_types.

## Rebuild
`pipeline/.venv/Scripts/python.exe -I pipeline/scripts/peers_build_tables.py` rewrites the four CSVs.
