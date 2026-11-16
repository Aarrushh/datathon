# Peer timetable feeds: notes (label research-peers)

Stops S14 and S15. Downloads listed in `pipeline/data_raw/SOURCES_peers.csv` (sizes, sha256, licence).
Facts below come from `pipeline/scripts/peers_feed_notes_facts.py`, `peers_perimeter_stats.py`
and `peers_refday_candidates.py`, run on 2026-11-14/15. Counts: `pipeline/research/peer_feed_stats.csv`.
No feed needed a key, an account or a login.

Proposed reference dates for all four cities: **Tuesday 2026-11-17** and **Wednesday 2026-11-18**
(same week as Madrid's 18 Nov 2026). Every feed covers them. Checked against school calendars
saved in `pipeline/data_raw/peers/web_text/cal_*.txt`:
- Helsinki: autumn break 12-16 Oct 2026, Christmas from 21 Dec (hel.fi, oph.fi). No public holiday in November.
- Berlin: Herbstferien 19-31 Oct 2026 (kalenderpedia, KMK). Buss- und Bettag (18 Nov) is a holiday only in Saxony, not Berlin. The feed shows normal weekday service (29,207 trips, same as 25 Nov).
- Brussels: French-community autumn break 19-30 Oct 2026, Armistice 11 Nov (jeminforme.be). Flemish-community calendar not checked; 17-18 Nov is not a known Flemish holiday.
- Paris: Toussaint 17 Oct - 2 Nov 2026 (service-public.fr, onisep). Armistice 11 Nov.
Fallback pair: Tue 24 / Wed 25 Nov 2026. Trip counts differ by at most 1.3% between the two weeks.

| City | Feed file | Size (bytes) | Valid from | Valid to |
|---|---|---|---|---|
| Helsinki (HSL) | `data_raw/peers/helsinki/hsl.zip` | 88,353,564 | 2026-11-13 | 2027-01-11 (feed_info) |
| Berlin (VBB) | `data_raw/peers/berlin/vbb_gtfs.zip` | 84,358,537 | 2026-11-13 | 2027-12-11 (calendar files; no feed_info) |
| Brussels (STIB) | `data_raw/peers/brussels/stib_gtfs.zip` | 12,369,427 | 2026-11-09 | 2026-12-06 (feed_info) |
| Paris (IDFM) | `data_raw/peers/paris/IDFM-gtfs.zip` | 114,307,951 | 2026-11-11 | 2026-12-13 (calendar files; no feed_info) |
| Paris snapshot | `data_raw/peers/paris_snapshot_20251231/IDFM-gtfs_20251231.zip` | see SOURCES | 2025-12-28 | 2026-01-29 |

## Helsinki: HSL feed
- One agency (`HSL`), so no operator filter is needed. The whole HSL area is in the feed.
- Filter: `route_type` 700-799. Present: 701 (346 routes), 702 (14, trunk), 704 (46, local/service). 406 bus routes in the feed; 390 active on 17-18 Nov, 19,286 trips.
- Exclude: 0 tram, 1 metro, 4 ferry, 109 commuter rail, 900.
- `shapes.txt` has `shape_dist_traveled` in **km** (values 0.000 ... 6.475). `stop_times.txt` also has `shape_dist_traveled`. No `block_id` in trips, so duties cannot be read from the feed.
- Line count caveat: letter variants (22, 22B) are separate route_ids. HSL itself reports fewer bus routes. Decide the counting rule in NB3 (assumption `peer_line_count_rule`).
- The feed also ships `emissions.txt` (not used).

## Berlin: VBB feed (whole Berlin-Brandenburg region)
- 32 agencies. BVG is `agency_id = 796` ("Berliner Verkehrsbetriebe").
- Filter: `agency_id == "796"` and `route_type == "700"`. BVG also has 27 tram (900), 9 U-Bahn (400) and 6 ferry (1000) routes: exclude. 223 bus routes; 215 active on 17-18 Nov, 29,209 trips on the Tuesday.
- Other agencies' type-700 routes (for example agency 846, 93, 241) are regional buses: exclude.
- Subcontracted BVG routes run under agency 796, so they are in the filter (see fleet caveat in peers.csv).
- `shapes.txt` has **no** `shape_dist_traveled`; `stop_times.txt` neither. Km must come from shape geometry (haversine). `block_id` on 12.5% of trips only.
- Large file: `shapes.txt` 200 MB, `stop_times.txt` 406 MB uncompressed. Read with column selection in Colab.

## Brussels: STIB feed
- One agency (`STIB/MIVB`).
- Filter: `route_type == "3"`. 65 bus routes in the feed; 52 active on Tue 17 Nov, 53 on Wed 18 Nov (11,013 / 11,153 trips). Exclude 0 tram (18) and 1 metro (4).
- `shapes.txt` has `shape_dist_traveled` in **km**. `stop_times.txt` has none. `block_id` on 100% of trips, so vehicle duties can be rebuilt.
- Feed validity is only four weeks. Keep the saved zip; a later download will not cover 17-18 Nov.

## Paris: IDFM feed (whole Ile-de-France)
- 64 agencies. The current feed no longer labels lines by RATP: since the competitive lots began (1 Nov 2025 onward) agencies are named after the contract lots ("Rive Droite", "Bord de Marne", ...). Two RATP agencies still exist (`IDFM:Operator_100` RATP, `IDFM:Operator_1047` RATP Cap Arc Sud et Ouest), but they hold mostly metro and tram routes and only 5 routes of type 3 (short names 6, T13, 12, 13, 7B), so an agency filter cannot give the brief's perimeter.
- Filter: a fixed route_id list built from the feed archived on 2025-12-31 (`pipeline/research/peer_paris_ratp_lines_20251231.csv`, script `peers_paris_perimeter.py`). Bus routes (`route_type 3`) whose agency on that day was:
  - Reading A (strict, RATP itself): 260 routes, 254 still in the current feed.
  - Reading B (RATP Group: adds the RATP Cap lots Bord de Marne 29 and Boucles Nord de Seine 20): 309 routes, 303 in the current feed.
  - 6 routes are gone from the current feed (V4, V6, 291, 564, ROISSYBUS, BUS T1).
- Active on 17 Nov: A 253 routes / 44,809 trips; B 302 routes / 53,024 trips. Team lead must choose A or B (assumption `paris_perimeter_reading`).
- `shapes.txt` has **no** `shape_dist_traveled`; km from geometry. `block_id` column exists but is empty (0%).
- Largest feed: `stop_times.txt` 691 MB uncompressed.

## Preliminary daily km (feasibility only, not the File 1 value)
Trips x full shape length on Tue 17 Nov 2026: Helsinki 288,528 km (feed's own distance 289,727);
Berlin 291,782; Brussels 95,313 (feed 95,475); Paris B 522,929; Paris A 449,563.
Where both exist, haversine and feed distance differ by 0.2-0.4%.
