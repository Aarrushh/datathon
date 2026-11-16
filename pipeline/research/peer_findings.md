# Peer benchmark: data quality (label research-peers)

Tables: `peers.csv` (28 rows), `peer_lessons.csv` (20 rows), `peer_feed_notes.md`,
`../data_raw/SOURCES_peers.csv` (7 rows), `../gates/assumptions/research-peers.csv` (15 rows).
Sources opened 2026-11-14; quotes re-checked against the saved texts on 2026-11-15.

| City | fleet_total | ze_fleet | ze_share | ze_target_year | charging_model | grid g/kWh (EEA 2025) |
|---|---|---|---|---|---|---|
| Helsinki | 1,304 **P** | 600 V | 46.0% P | 2035 V (judgement) | Depot D | 24 V |
| Berlin | 1,532 V | 277 V | 18.1% D | empty | Depot D | 291 V |
| Brussels | 862 V | 93 V | 10.8% D | 2035 V | Mixed V | 160 V |
| Paris | 4,700 **P** | 1,100 **P** | 23.4% P | empty | Depot V | 35 V |

**Helsinki.** Feed is the best of the four: one agency, km in `shape_dist_traveled`. Fleet is weak.
HSL buys service and publishes no total bus count. The total 1,304 is a proxy (600 electric / 46%
share in a December 2025 board paper). HSL's own table prints 52% for 2025, which would give 1,154.
The electric count 600 has a year, not a day; the same page says "approximately 650" in the text.
The 2035 target says "public transport ... completely emission-free"; we read it as covering buses.

**Berlin.** Fleet figures are exact (BVG in Zahlen, stock 31.12.2025). One mismatch: the feed filter
(agency 796) includes about 8% of service run by subcontractors, whose buses are not in 1,532.
No subcontractor fleet count was found. The feed has no `shape_dist_traveled`; km from geometry.
The 2030 law target allows non-fossil fuels (HVO), so ze_target_year is left empty.

**Brussels.** Exact fleet (STIB statistics report 2025, 862 incl. 12 TaxiBus). Clean feed with
block_id, but only four weeks of validity: keep the saved zip. Charging Mixed is documented.

**Paris.** Weakest. The perimeter needs a dated line list because operators changed in 2025-26;
two readings (A 254, B 303 routes in the current feed) await a decision. Fleet and electric counts
are rounded press-kit figures ("environ") of 16 Dec 2025 and probably still include lots moved on
1 Nov 2025 (fits reading B). Target "100% propre" includes biomethane, so ze_target_year is empty.

**Grid factors.** All four use one method (EEA indicator, country 2025 estimates, g CO2e/kWh
generated). Madrid uses REE's factor; EEA gives Spain 116 against REE 108.4, about 7% apart.

**Story.** The peers support H2: Paris needs "environ 10 à 15 MW par centre"; STIB's CEO says buses
cannot all charge at once; Berlin's 2030 target failed mainly on depot construction. They qualify
H1: Brussels (81 of 93 electric buses articulated) and Berlin add terminus charging for long or
articulated duties. They bear on H3 timing: Berlin slipped from 2030 to 2035, Brussels and Helsinki
set 2035, Paris converted a depot in about three years (2021 to August 2024).
