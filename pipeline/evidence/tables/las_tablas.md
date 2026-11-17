# Las Tablas: planned operating centre (research-depots)

Status: planned. Not in the mandatory files. Used only in the M16 what-if.
Accessed: all sources 2026-11-14 (copies in pipeline/data_raw/depots_press/).

## What is published

| Item | Value | Class | Source | Exact quote (under 20 words) | Published |
|---|---|---|---|---|---|
| Why it exists | Replaces Fuencarral, which closes for Madrid Nuevo Norte | V | [S1] | "por el cierre del Centro de Operaciones de Fuencarral, con motivo del proyecto ... Madrid Nuevo Norte" | 2026-03-28 |
| Planning approval | Special plan approved by the City plenary | V | [S2] | "El Pleno del Ayuntamiento de Madrid ha aprobado de manera definitiva el plan especial" | 2024-09-24 |
| Plot | 95,000 m2 (94,877 m2 in the plan note), main access on the M-603 | V | [S1], [S2] | "ocupará una superficie de 95.000 m² y tendrá un aforo de 620 autobuses" | 2026-03-28 |
| Capacity, latest | 620 buses | V | [S1] | "tendrá un aforo de 620 autobuses de EMT Madrid" | 2026-03-28 |
| Capacity, earlier | about 650 buses | V | [S2] | "preparado para alojar a aproximadamente 650 autobuses" | 2024-09-24 |
| Capacity, earlier | 680 buses | V | [S3] p. 26 | "tendrá una capacidad de aparcamiento de 680 autobuses" | 2025-09 (upload folder) |
| Charging concept | Covered parking platform carries the charging installation and PV | V | [S1] | "sustentará la instalación para la recarga eléctrica de los autobuses" | 2026-03-28 |
| Electrical works | Design contract includes the substation and high-voltage line projects | V | [S1] | "la redacción del proyecto de la subestación y la línea de alta tensión eléctrica" | 2026-03-28 |
| Design contract | Basic + construction design awarded to UTE Martinez Segovia, Fernandez Pallas y Asociados / Segula; base budget 1,665,065.62 euros ex VAT | V | [S1] | "plazo máximo de 12 meses para la ejecución de los trabajos comprendidos en esta fase" | 2026-03-28 |
| Design phases | 3 months basic design, 5 months construction design, 4 months documentation and licence | V | [S1] | "proyecto básico (tres meses), ... proyecto de construcción (cinco meses) ... (se prolongarán cuatro meses)" | 2026-03-28 |
| 2026 budget | Budget covers urban works for the future centre, no amount for the depot itself found | V | [S4] | "avances en los trabajos urbanísticos relacionados con el futuro Centro de Operaciones de Las Tablas" | 2025-10-30 |
| Smart charging | Future centres will use the Fuencarral smart-charging design | V | [S5] | "los centros futuros como Las Tablas y la Elipa integrarán en su diseño los avances" | 2025-03-18 |

Sources
- [S1] https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-adjudica-el-proyecto-para-construir-el-nuevo-centro-de-operaciones-de-las-tablas/
- [S2] https://diario.madrid.es/blog/notas-de-prensa/aprobado-el-plan-que-permitira-la-construccion-del-nuevo-centro-de-operaciones-de-emt-madrid-nuevas-dotaciones-y-zonas-verdes-en-las-tablas/
- [S3] https://enertic.org/wp-content/uploads/2025/09/Premio-Enertic-EMT-Madrid.pdf (EMT's enerTIC award file)
- [S4] EMT 2026 budget press note, copy at pipeline/data_raw/depots_press/emt_presupuesto_2026_2025-10-30.txt (URL in pipeline/data_raw/depots_fetch_log.csv)
- [S5] https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-avanza-en-su-estrategia-de-electrificacion-con-la-nueva-carga-inteligente-para-autobuses/

## Not found

- Connection power in MW, substation rating, distributor: not_found. Searched the two diario.madrid.es notes, the enerTIC file, the 2026 budget note, the MCD 204 slide deck (it shows only the heading "Nuevos centros de Operaciones: Elipa, Las Tablas") and the EMT tender annexes already on disk.
- Charger count and type: not_found (only "instalación para la recarga eléctrica" on the canopy).
- Works tender, works award, start date, opening date, Fuencarral closure date: not_found.
- Street address: none published; access is from the M-603 (Carretera de Fuencarral a Alcobendas).

## Grid context (indicative, from grid_nodes.csv)

- Nearest published node: i-DE substation FUENCARR (132 / 66 kV, transformers FUENCA.M T2-T5 at 20 kV), about 0.33 km from the approximate site point. The i-DE demand-capacity table of 2026-11-04 shows 0 MW spare at every one of these entries [D from the table].
- Next nodes (EQUINIX 66 kV at 2.3 km, SANCHINA T1 at 3.1 km) also show 0 MW, except SANCHINA T32 (12.82 MW at 20 kV, about 3 km).
- Reading: the dedicated substation and high-voltage line in the design contract are consistent with no spare medium-voltage capacity nearby. This is an inference, not an EMT statement.
- The serving distributor is not established. Fuencarral (next door) is served by i-DE, so i-DE is the likely one [A].

## Derived timeline (A, for M16 only)

- Design: 12 months from contract formalisation. If formalised in April-May 2026, design and licence end about April-May 2027 [D].
- Works: no tender yet. La Elipa (318 buses) was awarded with a 32-month limit (5 + 24 + 3) [V, see depots.csv]. A larger site plus a new HV line suggests at least that long [A].
- Earliest plausible opening: late 2029 to 2030 if the works tender runs in 2027; base 2031; late case 2032 [A].
- Consequence for H2/H3: Las Tablas cannot be relied on for the 2030 target. It relieves Fuencarral only if it opens before Fuencarral closes. Treat it as a what-if from 2031 (base), sensitivity 2030 / 2032.

## Capacity for the what-if

- Base 620 buses (latest official figure). Range 620-680 [V for each figure; the choice is A].
- Indicative charging need at full electrification with the brief's parameters, flat over the 7 h window: about 3.3 MW per 100 standard buses, so 620 buses need about 21 MW managed [D: weekday network km 338,946 x 1.30 / 0.9 / 7 h = 69.9 MW, shared over the 2,095 buses of 2021; all-standard, so a lower bound; see depot_findings.md]. Unmanaged (every bus at 100 kW at 23:00) would be 62 MW [D].
