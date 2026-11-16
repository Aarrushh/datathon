# Depot findings (research-depots, 2026-11-15)

Detail and sources: depots.csv, depot_supply_points.csv, grid_nodes.csv, depot_line_evidence.csv, las_tablas.md.

## Solid (V)
- Addresses of the five centres (EMT syllabus, 31 Mar 2025); coordinates are OSM site polygons that land on the named depots (D).
- Contracted access power per supply point, Feb 2025, from EMT's own electricity tender annex (24/141/2): Carabanchel 17.3 MW (15.0 on two e-bus lines of 7.5 MW), Fuencarral 7.75, Sanchinarro 3.235, Entrevias 2.65, La Elipa 0.04 (closed). EMT says the contracted power per tariff period "debe ser repartida entre todos los autobuses" that charge at once (enerTIC file, Sept 2025). So contracted power is the working limit EMT manages to.
- Chargers: Carabanchel 320 points (230 inverted pantograph + 90 plug); Fuencarral 20 pantographs (smart-charging bay); Sanchinarro 20 plugs; Entrevias 10 chargers.
- Planned: Sanchinarro 114 pantographs with an 8 MW main connection plus 5 MW backup (29 Mar 2026); La Elipa 318 pantographs and a substation of up to 20 MW (works awarded 30 Sep 2026, 32 months).
- La Elipa has held no buses since 7 Mar 2022; its fleet runs from Fuencarral.
- Distributors: i-DE at Carabanchel and Fuencarral (V, BOE 2013); UFD at Entrevias, Sanchinarro, La Elipa (D, CUPS prefix ES0022).

## Thin
- Fuencarral plug count (about 40) is a residual of EMT's network total; two EMT totals disagree on plugs (160 vs 63).
- Electric buses per depot: not published; proxy from fully electric lines (P).
- Grid-node spare capacity is indicative, non-binding, and not the depot's own connection.
- No in-service dates for Sanchinarro's new connection, Fuencarral's closure or Las Tablas.

## Test of H2 (D, brief parameters, all-standard buses, so a lower bound)
Managed need = weekday network km 338,946 x 1.30 / 0.9 / 7 h = 69.9 MW, shared by 2021 bus counts. Unmanaged = buses x 100 kW at 23:00.

| Depot | Need managed MW | Need unmanaged MW | Contracted today MW | Reading |
|---|---|---|---|---|
| Carabanchel | 15.3 | 45.8 | 17.3 | Ready only if managed |
| Fuencarral (with La Elipa fleet) | 16.2 (26.7) | 48.6 (80.0) | 7.75 | Critical |
| La Elipa | 10.5 | 31.4 | 20 planned, ~2029 | Ready from reopening |
| Entrevias | 13.3 | 39.9 | 2.65 | Critical |
| Sanchinarro | 14.6 | 43.8 | 3.2 (8 planned) | Critical, Upgrade after 2027 |

H2 is supported: the binding limit is power, and management alone separates Ready from Critical at Carabanchel (15.3 vs 45.8 MW against 17.3). The team's main method (chargers x 100 kW x 0.58) understates today's contracts where chargers are few: Fuencarral 3.5 vs 7.75 MW, Sanchinarro 1.2 vs 3.2, Entrevias 0.6 vs 2.65.

## Connection hypothesis I would defend (MW for charging and site load, by 2030)
| Depot | Low | Base | High | Basis |
|---|---|---|---|---|
| Carabanchel | 15.0 | 17.3 | 20.0 | e-bus lines only / all contracts (V) / 20 MVA distribution centre (V, press) |
| Fuencarral | 7.3 | 7.75 | 10.3 | main + north / all contracts (V) / + 2.5 MW indicative spare at DEPORTIV T2, 0.6 km (P) |
| La Elipa | 0 until 2030 | 20 from mid-2029 | 20 | slip one year (A) / announced substation (V) |
| Entrevias | 2.2 | 2.65 | 10.2 | main only / all contracts (V) / + 7.6 MW indicative at BARRIO DE LA PAZ 45 kV, 0.3 km (P) |
| Sanchinarro | 3.2 | 8.0 from 2027 | 13.0 | works slip (A) / announced main (V) / main + backup used together (A, press says backup) |

Published versus inferred: the base values are published figures; the load-need column, the readiness reading and every low or high bound that is not a contract are inferences.
