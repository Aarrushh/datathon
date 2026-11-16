# Hydrogen baseline: EMT Madrid at 31 December 2025

Author: research-fleet. Sources opened on 14 November 2026.
Evidence table with every quote and URL: `pipeline/research/hydrogen_baseline_evidence.csv` (31 rows; all quotes checked against the saved source text).
Class tags: V verified from a cited source, D derived from source data, P proxy, A assumption.

## Answer

EMT had **10 hydrogen fuel-cell buses** on 31 December 2025. They are fuelled at EMT's own station in the Entrevías depot, which makes hydrogen on site by water electrolysis.

## How many (three sources agree)

| Source | Figure | Class |
|---|---|---|
| EMT 2025 annual accounts note, 25 Mar 2026 | "diez de hidrógeno" at the end of 2025 | V |
| EMT fleet register (open data `vehicles.csv`) | 10 active on 31 Dec 2025: vehicle ids 9261 to 9270, CAETANO CITYGOLDH2, standard 12 m, 74 places | D |
| EMT "Nuestra flota" page, 30 Jul 2026 | Hydrogen 0.47% of 2,150 buses = 10 | V |

- Model: CaetanoBus H2.City Gold with a Toyota fuel cell (V).
- Delivered in late December 2024 (V, trade press). In the register they enter service between 1 February and 22 March 2025 (D). The city's note of 18 Nov 2024 said they would start "during November"; the register date is later.
- Line: 145 Conde de Casal - Ensanche de Vallecas (V; city notes of 3 Dec 2025 and 18 Feb 2026). Peak buses on line 145 in the team line dataset: 8. Ten buses for a peak of 8 is a spare ratio of 1.25.
- No hydrogen bus left or joined the fleet between 31 Dec 2025 and the last register record (22 Sep 2026).

## How they are fuelled

| Item | Value | Class |
|---|---|---|
| Place | Entrevías depot. Station opened 18 Nov 2024 | V |
| Production | On site. PEM electrolyser, about 18 kg of hydrogen per hour | V |
| Equipment | Two compressors, three storage tanks (low, medium, high pressure), two dispensers | V |
| Filling pressure | 350 bar | V |
| Refuelling time | Nine minutes (mayor), under ten minutes (press note) | V |
| Electricity | Roof of 2,780 solar panels on the depot. The share drawn from the grid is not published | V / not_found |
| Station cost | 11.3 million EUR, of which 2.65 million from the EU regional fund (ERDF). The 2023 budget was 10.86 million | V |
| Station output at most | 18 kg/h x 24 h = 432 kg per day = 11.5 full bus tanks | D |
| Solar roof size | 2,780 x 550 W = 1.53 MW peak. The note prints "550 kW por cada panel"; read as 550 W | D |

## The buses

| Item | Value | Class |
|---|---|---|
| Hydrogen on board | 37.5 kg in five tanks (1,560 litres) | V |
| Range per fill | At least 280 km, or 20 hours in service | V |
| Battery | Three LTO batteries, 43.8 kWh, can also be plugged in | V |
| Hydrogen use | At most 13.4 kg per 100 km (37.5 kg / 280 km). Real use is lower; no measured figure found | D |
| Price | 639,000 EUR per bus in the tender (640,000 in the March 2023 note). 39.12% paid by NextGenerationEU. Award price not found | V |

## Plans for more hydrogen

- The station was built for 10 buses "in a first phase" and can be extended to 20 (V).
- EMT's 2024 planning table shows 20 hydrogen buses from 2026 (V). This did not happen: the register still has 10 in September 2026.
- No tender or budget line for more hydrogen buses was found. The 2026 and 2027 budget notes mention electric buses only.
- A news item of July 2026 reports a separate green-hydrogen plant of Canal de Isabel II (the regional water company) that could refuel urban buses. It names no EMT buses. Read once through a summary tool, not saved: treat as a lead only (P).

## How to use this in the model

1. `n_h2` = 10 in every year of S0 and S1. The brief allows existing hydrogen buses to stay in the baseline. (A, recorded in the assumptions register.)
2. Hydrogen buses have zero tailpipe emissions in the mandatory outputs, as the brief states. Do not add hydrogen production emissions to `co2_t`.
3. If the report discusses production emissions, show them apart and apply them to both scenarios. Two numbers are missing for that: kWh per kg of hydrogen and the grid share of the station's electricity. Neither is published.
4. Line 145 can carry `electrification_year` 2025 only if the team accepts hydrogen as "electrified". EMT says the line "runs on hydrogen buses"; it does not say "only". Reliability: medium.
5. A sourced hydrogen bus price is needed only if a scenario buys hydrogen buses: 640,000 EUR (2022 tender amount, VAT status not stated).

## Not found

Where looked: city press notes, EMT news index to 30 Oct 2026, EMT European-funds pages, CaetanoBus release, trade press, web search of TED.

- Hydrogen produced or used per year.
- Electricity per kg of hydrogen and the share taken from the grid.
- Kilometres run by the hydrogen buses.
- Award price of the ten buses.
- Any order for more hydrogen buses.

## Sources

| Source | Date | URL |
|---|---|---|
| City press note: hydrogen station opened | 18 Nov 2024 | https://diario.madrid.es/blog/notas-de-prensa/el-ayuntamiento-pone-en-marcha-la-primera-hidrogenera-de-autobuses-de-europa-un-hito-en-la-descarbonizacion-del-transporte-publico/ |
| City press note: station under construction | 8 Mar 2023 | https://diario.madrid.es/blog/notas-de-prensa/la-hidrogenera-de-la-emt-en-entrevias-estara-construida-a-finales-de-2023/ |
| City press note: EMT 2025 annual accounts | 25 Mar 2026 | https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-aprueba-sus-cuentas-anuales-que-arrojan-resultado-positivo-en-2025/ |
| City press note: 450 electric buses | 2 Jul 2025 | https://diario.madrid.es/blog/notas-de-prensa/madrid-alcanza-una-flota-de-450-autobuses-electricos-y-45-lineas-100-electrificadas/ |
| City press note: tender for 120 electric buses (names line 145) | 3 Dec 2025 | https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-licita-el-suministro-de-120-nuevos-autobuses-electricos-para-2026-y-2027/ |
| City press note: six years of zero-emission lines | 18 Feb 2026 | https://diario.madrid.es/?p=175897 |
| EMT page "Nuestra flota" | 30 Jul 2026 | https://www.emtmadrid.es/Empresa/Somos/NuestraFlota?lang=es-ES |
| EMT open data: fleet history | register to 22 Sep 2026 | https://datos.emtmadrid.es/api/3/action/package_show?id=historico-de-flota-de-autobuses |
| Madrid digital-project sheet 204 (planning table) | 15 Oct 2024 | https://www.madrid.es/UnidadesDescentralizadas/OficinaDigital/Nav_OfDigital/ficheros/proyectosMCD/204.pdf |
| Sustainable Bus: delivery of the ten buses | not shown | https://www.sustainable-bus.com/fuel-cell-bus/caetanobus-hydrogen-emt-madrid-delivery/ |
| Hydrogen Central: dispensers, line 145 | 4 Dec 2024 | https://hydrogen-central.com/madrid-municipal-transport-company-inaugurated-the-first-public-hydrogen-refuelling-station-for-buses-in-europe-cetil-dispensers-at-europes-first-public-hydrogen-station-for-buses/ |
| hibridosyelectricos.com: Canal de Isabel II hydrogen plant (lead only) | 3 Jul 2026 | https://www.hibridosyelectricos.com/autobuses/madrid-se-convierte-en-pionera-descarbonizacion-con-planta-hidrogeno-verde-cambiara-futuro-transporte-publico_87744_102.html |

## Link to the story

This leaves H1, H2 and H3 untested. Ten buses are 0.5% of the fleet. They sit outside the battery model and do not change any conclusion.
