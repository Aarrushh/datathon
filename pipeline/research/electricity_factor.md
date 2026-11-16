# Electricity CO2 factor for the mandatory outputs (Spain, calendar year 2025)

Label: src-madrid. Written 14 Nov 2026. Data accessed 14 Nov 2026 (17:38 UTC, re-checked 19:28 UTC).
Classes: V verified from the source, D derived from source data, P proxy, A assumption.

## Result

| Item | Value | Class |
|---|---|---|
| Factor to use | **0.1084 tCO2eq/MWh = 108.4 gCO2eq/kWh** | V |
| Same factor, unrounded, as returned on 14 Nov 2026 | 0.108392909 tCO2eq/MWh | V |
| Emissions of generation, Spain, 2025 | 29,526,808.344 tCO2eq | V |
| Total generation, Spain, 2025 | 272,405,349.550 MWh | V |
| Our own division of the two | 0.108392909 tCO2eq/MWh (differs from the published factor by 3e-16) | D |
| Renewable share of that generation | 55.5 % | D |

Source: Red Eléctrica de España (REE), REData public API. No token, no login.
Series: "Emisiones y factor de emisión de CO2 en generación no renovables" (id gen7) and "Generación por tecnología" (id gen1).
The API response carries "last-update" 2026-05-11 for both annual totals.

Evidence opened on 14 Nov 2026:

| What | URL | Quote | Date shown |
|---|---|---|---|
| REE page for the series | https://www.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2 | "Conoce el factor de emisión de cada sistema, expresado en t CO2 eq/MWh" | none |
| REE method document | https://api.esios.ree.es/documents/580/download?locale=es | "tienen en cuenta únicamente las emisiones directas asociadas a la producción de electricidad" | March 2021 |
| Same document, gases | same | "se tienen en cuenta las emisiones de CO2 y de N2O" | March 2021 |
| Same document, unit | same | "expresados en tCO2-eq por MWh eléctrico producido" | March 2021 |

## Boundary and unit

- **Year**: calendar year 2025. One annual value (`time_trunc=year`), not an average of months or days.
- **Geography**: national. The request has no geographic filter. The response includes technologies that exist only outside the
  peninsula (diesel engines, gas turbines, steam turbines, hydro-wind) and its total (272.4 TWh) is larger than the peninsular
  total (258.2 TWh). Class D: we infer "national" from this; the response does not print the word.
- **Generation-based (production-based)**: emissions from power plants divided by all electricity generated, renewables and
  nuclear included. We checked the denominator by arithmetic: total generation reproduces REE's factor exactly (D).
  It is not a consumption factor: no imports or exports, no grid losses.
- **Emissions covered**: direct emissions from generating electricity only. No plant construction, fuel transport or
  maintenance. Gases: CO2 and N2O, as CO2-equivalent (V, REE method document).
- **Unit**: tonnes of CO2-equivalent per MWh produced. The same number reads as kg/kWh; multiply by 1000 for g/kWh.
- **Held constant** for 2026-2035 in the mandatory files, as the brief requires.

## Exact request URLs

1. Emissions and factor, national, annual (the value used):
   `https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year`
2. Generation by technology, national, annual (the denominator):
   `https://apidatos.ree.es/es/datos/generacion/estructura-generacion?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year`
3. Same two series by month (cross-check): replace `time_trunc=year` with `time_trunc=month`.
4. Same two series for the peninsular system only (supplementary): add
   `&geo_trunc=electric_system&geo_limit=peninsular&geo_ids=8741` to URLs 1 and 2.

Raw files, untouched, in `pipeline/data_raw/ree/`: six JSON responses, the REE page and the method PDF
(ids REEa-REEh in `pipeline/data_raw/SOURCES.csv`, with sha256).
Computation: `pipeline/scripts/src_madrid_elec_factor.py` writes `pipeline/research/electricity_factor_facts.json`.
Independent re-computation with the standard library only: `pipeline/scripts/src_madrid_verify.py`.

## How it was computed

1. Read "Total tCO2 eq." from URL 1: 29,526,808.344. It equals the sum of the eight technologies listed (D).
2. Read "Generación total" from URL 2: 272,405,349.550 MWh. It equals the sum of the sixteen technologies listed (D).
3. Divide: 0.108392909. REE's own series "tCO2 eq./MWh" in URL 1 gives 0.108392909. They agree.
4. Round to four decimals: 0.1084 tCO2eq/MWh.

Emissions by technology (tCO2eq, V): combined cycle 17,919,821; cogeneration 5,676,016; steam turbine 1,744,181;
diesel engines 1,731,192; coal 1,463,525; gas turbine 736,958; non-renewable waste 255,116; fuel+gas 0.

## Cross-checks

| Check | Result | Class |
|---|---|---|
| Twelve monthly emissions summed vs the annual value | equal (difference 4e-9 t) | D |
| Twelve monthly generations summed vs the annual value | equal (difference 4e-7 MWh) | D |
| Generation-weighted mean of the monthly factors | 0.108392909, same as annual | D |
| Simple mean of the monthly factors (do not use) | 0.108395734 | D |
| Lowest and highest month | 0.0830 (March) and 0.1370 (October) | V |
| Live API body at 19:28 UTC vs the saved file | identical sha256 | D |

## Supplementary only (not for the mandatory files)

- **Peninsular system 2025**: 22,233,861.301 tCO2eq / 258,202,784.754 MWh = **0.0861 tCO2eq/MWh (86.1 g/kWh)**, class V.
  Madrid is on the peninsular system. This factor is 20.6 % lower than the national one. Use it as a labelled sensitivity.
- **Per-km electricity emissions with the brief's fixed parameters** (class D), if emissions are charged on grid draw
  (battery energy / 0.90): standard bus 1.30 / 0.90 x 0.1084 = 0.1566 kgCO2eq/km; articulated bus 1.85 / 0.90 x 0.1084 = 0.2228 kgCO2eq/km.
  Whether to apply the 0.90 here is the model owner's call; the brief says the efficiency translates battery demand to grid draw.
- **Order of magnitude for the whole network** (class D, illustrative): 338,946 km on the reference day x 365 x 1.30 / 0.90
  = 178,700 MWh a year of grid draw if every bus were standard, hence about 19,400 tCO2eq a year from electricity.

## Things to know

1. **The value moves.** The team notebook called the same URL earlier in November 2026 and printed 0.108423523.
   On 14 Nov 2026 the API returns 0.108392909 (-0.028 %). Several technology series show "last-update" 2026-11-11.
   Both values round to 0.1084. Fix the number in the settings block. Do not call the API live in the final notebooks.
2. **The CSV in the project root** ("Emisiones y factor de emisión de CO2 eq. de la generación_04-11-2026_11-11-2026.csv")
   holds daily values for 4-11 Nov 2026. It is not the 2025 annual average. Do not use it for the mandatory factor.
3. **File 1, Madrid row**: `grid_co2_g_kwh` = 108.4.
4. **The method document is from March 2021.** It says the factors are updated "con periodicidad anual". We did not find a
   later edition. The per-technology factors behind the 2025 values may differ from the tables printed in 2021.

## Not found

- A licence statement for REData. None is shown in the API response or on the API help page
  (https://www.ree.es/es/apidatos, opened 14 Nov 2026).
- A statement in the API response that the default scope is national. Inferred, see above.

## What this means for the story

This number belongs to step H3 (city level). By itself it leaves H3 untested. It sets the size of the gain: at 108.4 g/kWh a
standard electric bus emits about 0.157 kgCO2eq per km at the plug. The national-versus-peninsular choice moves the
electricity side by 20.6 %. That is the sensitivity to report.
