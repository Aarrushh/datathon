# Madrid raw data profile (layer L0)

Label: src-madrid. Written 14 Nov 2026. All files downloaded 14 Nov 2026 unless stated.
Every file is listed with URL, bytes, sha256 and download time in `pipeline/data_raw/SOURCES.csv` (46 rows).
Classes: V verified from the source, D derived from source data, P proxy, A assumption.
Numbers here are D (computed from the files) unless tagged otherwise.
Scripts: `pipeline/scripts/src_madrid_profile.py` (facts in `data_profile_facts.json`) and
`pipeline/scripts/src_madrid_verify.py` (independent re-count, `src_madrid_verify.json`). Both agree.

## Keys that join the datasets

| Dataset | Line key | Note |
|---|---|---|
| Timetable feed | `routes.route_id` (three characters, e.g. `027`) | public code is `route_short_name` (e.g. `27`, `C1`, `N26`) |
| Supply | `Linea` | same code as `route_id` |
| Ridership | `Linea` | same code as `route_id` |
| Lines file | `line` | same code; `label` is the public code |

Coverage on the reference pair (feed 18 Nov 2026, supply 30 Sep 2026): 232 of 232 supply lines match a feed `route_id`;
234 of 234 feed lines are in the lines file; 232 of 234 feed lines are in supply and in ridership (missing: 730 and 766).
`label` equals `route_short_name` for 233 of 234 lines (line 832: `SE` against `SE832`). Use `route_short_name` as `line_id`.

## 1. Timetable feed (GTFS)

Landing page: https://datos.emtmadrid.es/dataset/gtfs-de-emtmadrid . Licence on the portal: odc-by.

| File | From | Built | Validity | Bytes |
|---|---|---|---|---|
| `emt_gtfs/transitemt.zip` (use this one) | https://servicios.emtmadrid.es:8443/gtfs/transitemt.zip | 14 Nov 2026 | 14 Nov 2026 to 31 Dec 2027 | 17,615,317 |
| `emt_gtfs/gtfs_emt.zip` | portal resource | 13 Nov 2026 | 12 Nov 2026 to 31 Dec 2027 | 21,044,007 |

Tables in `transitemt.zip`:

| Table | Rows | One row is | Columns |
|---|---|---|---|
| calendar | 5 | a service pattern | service_id, monday..sunday, start_date, end_date |
| calendar_dates | 8 | one exception on one date | service_id, date, exception_type |
| routes | 239 | a line | route_id, agency_id, route_short_name, route_long_name, route_desc, route_type, route_url, route_color, route_text_color |
| trips | 86,635 | one bus trip in one direction | route_id, service_id, trip_id, trip_headsign, direction_id, block_id, shape_id |
| stop_times | 2,226,146 | one trip at one stop | trip_id, arrival_time, departure_time, stop_id, stop_sequence, stop_headsign, pickup_type, drop_off_type, shape_dist_traveled |
| shapes | 194,932 points, 474 shapes | one point of a route geometry | shape_id, shape_pt_lat, shape_pt_lon, shape_pt_sequence, shape_dist_traveled |
| stops | 4,933 | a stop | stop_id, stop_code, stop_name, stop_desc, stop_lat, stop_lon, zone_id, stop_url, location_type, parent_station |
| frequencies | 86,161 | a headway window attached to a trip | trip_id, start_time, end_time, headway_secs |

Services: LA Monday-Friday (36,069 trips, 194 lines); LJ Monday-Thursday (2,327 trips, 40 lines); VV Friday (2,639 trips, 38 lines);
SA Saturday (24,892 trips, 220 lines); FE Sunday and holidays (20,708 trips, 220 lines).

Reference day, Wed 18 Nov 2026 (services LA + LJ):

| Quantity | Value |
|---|---|
| Trips | 38,396 |
| Lines with at least one trip | 234 (of 239 in `routes`) |
| Vehicle blocks (`block_id`) | 2,106; no block serves two lines |
| Service km from `shape_dist_traveled` | 338,946.3 |
| Service km from geodesic length of the shapes | 339,053.2 (+0.03 %) |
| First departure, last departure, last arrival | 04:30, 29:50, 30:39 |
| Trips that start at or after 24:00 | 758 |

Other day types in the same feed (service km): Friday 345,852; Saturday 227,798; Sunday or holiday 187,354.

Checks:
- `shape_dist_traveled` is in metres and reliable. Per shape, geodesic length / last `shape_dist_traveled` runs from 0.987 to 1.010 (median 1.000).
- `block_id` and `shape_id` are filled on every trip. All 239 routes are `route_type` 3 (bus). Both directions are present.
- Every reference-day trip has its own stop times.
- Lines with no trip on a Tuesday or Wednesday: 172SF, SE702, SE704, SE721, SE6.

Anything odd:
1. **`frequencies.txt` must be ignored.** Trips are already listed one by one: 38,396 trips have 38,392 distinct combinations of line,
   direction, shape and departure minute. The frequencies rows describe the headway band the trip sits in
   (window / headway has a median of 15). A tool that expands frequencies would multiply the km many times over.
2. **Four pairs of trips leave at the same minute** on the same line and direction (line 39 once, line 114 three times), on different blocks.
   They are two buses leaving together. Keep them.
3. **No `feed_info.txt`.** The version is the build date inside the zip plus the sha256.
4. **The start date rolls forward with each build** (team copy 6 Nov, portal copy 12 Nov, this copy 14 Nov). A fresh download after
   18 Nov will not contain 18 Nov. Freeze this file.
5. **The service day runs past midnight.** Night-line trips after 24:00 belong to the same service day. They run inside the 23:00-06:00 charging window.
6. **Two seasonal lines** (SE730, SE766) are listed as active all winter, although supply data shows they start around 23 Nov. See `reference_day.md`.
7. The feed has no Christmas timetable although EMT's calendar marks 23 Dec to 6 Jan as a separate day type. LJ is not removed on the 7-8 Dec holidays.
8. The two copies give the same trips and lines on a Tuesday or Wednesday. Km differs on one line (`route_id` 524) by 1.6 km in total.
   The portal copy has 238 routes (no SE6) and names the agency as the regional transport consortium.
9. **Annualisation.** 338,946 km x 365 = 123.7 million km. EMT's published 2025 figure is "101.903.622,714 de kilómetros recorridos" (V,
   Carta de Servicios 2026, printed page 3 (PDF page 4)). A plain winter week from this feed gives about 110 million km a year (D). The x365 rule is mandatory
   in the brief; it overstates annual km, energy and CO2 in absolute terms. Whether EMT's figure includes empty running is not stated.

## 2. Bus supply ("Oferta de autobuses", buses in service)

Landing page: https://datos.emtmadrid.es/dataset/oferta-de-autobuses-diaria . Licence: odc-by.
The portal describes it as "dotación real diaria, por línea y franja horaria del año 2026 a mes vencido" (V).
Field description file: "Se define coche como una unidad logica en servicio que se encuentra en operacion comercial" (V).

| File | Rows | Dates | Lines | Note |
|---|---|---|---|---|
| `emt_supply/2026busoferta.zip` (use this one) | 1,057,303 | 1 Jan to 30 Sep 2026 (273 days) | 254 over the year | posted 15 Oct 2026 |
| `emt_supply/2026busoferta.csv` | 939,717 | 1 Jan to 31 Aug 2026 | 246 | older; first line blank; every row is also in the zip |
| `emt_supply/202509ccr.csv` | 118,661 | Sep 2025 | 241 | |
| `emt_supply/202511ccr.csv` | 117,046 | Nov 2025 | 239 | |
| `emt_supply/202512ccr.csv` | 119,326 | Dec 2025 | 239 | |

Columns (separator `;`): `Linea`, `FechaSer`, `TipoDiaMo`, `CodFranja`, `NumCCReal`.
**One row** = one line, one service date, one clock hour: the number of buses in commercial service on that line in that hour.
It is observed service, not the plan. So it carries day-to-day noise, and strike days show up in it.
`TipoDiaMo` is LA, SA or FE. `CodFranja` runs 0 to 31; hours after midnight of the same service day are 24, 25 and so on (V).
`NumCCReal` runs 1 to 30 in 2026. No missing values. No duplicate line-date-hour.

Supply date, Wed 30 Sep 2026: 232 lines; sum of line peaks 1,998 buses; highest hourly network total 1,837 (hour 9);
27,902 bus-hours; 3 lines with a single bus; largest line peak 29.
The sum of line peaks is 8.8 % above the buses on the road at the busiest hour, because lines peak at different hours.
Daily summary for every day of 2026: `pipeline/research/supply_daily_summary_2026.csv` (273 rows).

Anything odd:
1. **October 2025 is missing.** The portal lists the resource but it has no file. HTTP download not possible. Not substituted.
2. January to August 2025 monthly files and the 2022-2024 archives exist on the portal and were not downloaded (outside the task).
3. The 2025 monthly files have upper-case headers (`FECHASER`, `TIPODIAMO`) and a time part in the date.
4. October 2026 is not yet published (checked 14 Nov 2026, 19:28 UTC). Files are posted near the 15th of the following month.
5. One independent anchor: line 881 (S10) shows 15 buses at peak; the transport authority says "Dotación: 15 autobuses en hora punta" (V).

## 3. EMT operation calendar

Landing page: https://datos.emtmadrid.es/dataset/calendario-de-operacion-de-lineas-de-autobuses-de-emtmadrid . Licence: odc-by.
File `emt_calendar/calendar.csv`: 1,461 rows, 1 Jan 2024 to 31 Dec 2027, newest first. **One row** = one calendar date.
Columns: `Fecha`, `TipoDiaEs`, `TemporadaTG`, `DiaSemana`, `Semana`, `Mes`, `Trimestre`, `Clima`, `TemperaturaMax`, `TemperaturaMin`.

| Column | Values (count) | Meaning |
|---|---|---|
| TipoDiaEs | LA 936, FE 232, SA 188, NA 62, SS 28, EV 6, HU 5, PU 4 | day type. LA working day, SA Saturday, FE holiday match the supply file (V). NA Christmas, SS Easter week, HU strike, EV event, PU bridge day are our reading of the dates (A) |
| TemporadaTG | IV 1,189, VN 127, BJ 83, IM 62 | timetable season. IV is the winter timetable; VN August; BJ and IM the steps in between (A) |
| Clima | SPR 668, blank 571, LLU 166, BBB 55, "Pr " 1 | weather on past days; "BBB" on some recent and future days, meaning not documented |
| TemperaturaMax, Min | filled to 14 Sep 2026, 0.0 after | |

2026 seasons: IV 1 Jan-19 Jun; IM 20-30 Jun; IV 1-5 Jul; IM 6-10 Jul; BJ 11-31 Jul; VN 1 Aug-1 Sep; BJ 2-6 Sep; IM 7-13 Sep; IV 14 Sep-31 Dec.

Anything odd:
1. **No dictionary is published** for the codes. The portal only says "tipos de día de Explotación e información estadística asociada".
2. **The code "NA" is read as a missing value by pandas.** Read the file with `keep_default_na=False`.
3. One anchor for HU: 11 Nov 2026 is HU and was a general strike (V, press, see `reference_day.md`).

## 4. Lines and identifiers

Landing page: https://datos.emtmadrid.es/dataset/lineas-emt . Licence: cc-nc (non-commercial).

`emt_lines/linesemt.csv`: 430 rows, 323 line codes. **One row** = one version of a line.
Columns: `line`, `grpLin`, `dateIni`, `dateEnd`, `depo`, `label`, `nameTo`, `nameFrom`, `externalTo`, `externalFrom`.

`emt_lines/lines_detail.zip`: one member named `lines_detail.geojson` (35 MB). It is CSV text, not GeoJSON. 238 rows, one per line.
Columns: `_id`, `label`, `line`, `nameSectionA`, `nameSectionB`, `idLine`, `itinerary`, `stops`. The last two hold Python-style
dictionaries (single quotes) with the route geometry in both directions (101,648 segments) and the stops (11,988).

Anything odd:
1. **`dateIni` and `dateEnd` are not kept up to date.** Only 4 rows are valid on 18 Nov 2026 by their dates. Do not use them to pick active lines.
2. **`depo` holds five codes: 62825, 62835, 62845, 62865, 62875.** EMT has five depots. All 234 reference-day lines carry one code.
   Lines per code on the reference day: 44, 55, 29, 49, 57. Peak buses: 464, 435, 291, 387, 423 (the two lines without supply counted as 1 bus each).
   No dictionary says which code is which depot. Line 34 has 62835; the brief links line 34 with Carabanchel.
   Table: `pipeline/research/lines_depot_codes.csv` (323 rows). Twelve reference-day lines changed code over time.
   This is a lead for the depot work, class P until the codes are matched to depot names. The rows are old (most last changed 2017-2018).
3. **`grpLin` groups the lines.** On the reference day: 110 = 175 lines; 320 = 31 (night); 171 = 7; 120 = 6; 210 = 6 (university letters);
   160 = 5; 155 = 2; 410 = 1 (line 203); 420 = 1 (N27). Group meanings are our reading of the line names (P).
   Group 171 holds the temporary services: SE730, SE766, SE3, SC1, SC2, S10, SE2. They carry 5,533 km (1.6 %) and 51 peak buses (2.6 %).
4. EMT publishes "228 líneas: 191 diurnas 30 nocturnas 6 universitarias 1 exprés aeropuerto" (V, Carta de Servicios 2026). The feed has 234
   on the reference day; without group 171 it has 227.
5. The portal's data preview holds 250 rows; the CSV has 430.

## 5. Ridership

Landing page: https://datos.emtmadrid.es/dataset/demanda-diaria-viajeros-autobus . Licence: odc-by.
Portal description: "Demanda diaria total de viajeros por día, línea y franja" (V). Field note: "Número de viajeros para esa fecha, línea y franja horaria" (V).

| File | Rows | Dates | Lines | Passengers |
|---|---|---|---|---|
| `emt_ridership/2026demdialineafranjaanual.csv` | 1,026,041 | 1 Jan to 30 Sep 2026 | 254 | 363,163,960 |
| `2025_dem_linea_franja.csv` (inside the zip) | 1,383,641 | all 2025 | 255 | 512,085,714 |
| 2019 to 2024 (inside the zip) | 1.24 to 1.33 million each | full years | 223 to 247 | 439.8, 241.6, 296.5, 372.9, 454.6, 476.1 million |

Columns (separator `;`): `Fecha`, `Linea`, `Franja`, `TotalViajeros`.

**Grain: per line, per day and per hour band.** One row = passengers on one line, on one date, in one clock hour.
Bands are H00 to H23, then M00 to M07 for the hours after midnight of the same service day (D: night-line passengers sit in the M bands).
No stop, no direction, no vehicle.

**Does it count boardings?** Yes, as far as the source shows (P). It counts passengers per line, so a person who changes bus is counted
once on each line. It is not linked journeys and not passenger-km. The portal does not use the words boarding or validation.
The 2025 total is exactly EMT's published "512.085.714 de personas transportadas" (V, Carta de Servicios 2026, printed page 3 (PDF page 4),
https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/CS_TransporteUrbano_2026.pdf ,
PDF created 23 Mar 2026, opened 14 Nov 2026).

On 30 Sep 2026: 1,804,139 passengers on 232 lines, the same 232 lines as the supply file.

Anything odd:
1. **Temporary lines rank at the top.** On 30 Sep 2026 line 881 (S10, Metro replacement) is the second busiest (35,126 passengers).
   In 2025 the two busiest codes were 868 and 867 (both labelled SE6). Remove or flag group 171 before ranking lines by passengers.
2. 2021 has 364 dates, one day short.
3. Published one month in arrears, like supply. October 2026 not yet posted.
4. The brief calls this optional context, "not a direct line-specific passenger load unless the data support it". It gives passengers per
   line and hour. It does not give load per bus.

## 6. Fleet history

Portal page: https://datos.emtmadrid.es/es/dataset/historico-de-flota-de-autobuses . Licence: odc-odbl. Updated daily (V, portal).
`fleet/vehicles.csv` is a copy of the project-root file (dated 13 Nov 2026). `fleet/vehicles_portal_download.csv` was downloaded 14 Nov 2026.
Both hold the same rows.
Data dictionary: `fleet/datastore_fields_vehicles.json` (the portal's field notes and code tables).

12,920 rows, 5,351 vehicle ids. **One row** = one version of one vehicle: a period (`dateIni` to `dateEnd`) with fixed attributes.
Columns: `vehicleId`, `dateIni`, `dateEnd`, `trade`, `model`, `version`, `typeCapacity`, `fuelType`, `accesibility`, `capacity`, `colour`.
`dateEnd` = 9999-12-31 means still active. Entries run from 8 Jan 1994 to 5 Jun 2025. Latest retirement: 22 Sep 2026.

Codes (V, from the portal's dictionary):

| Field | Codes |
|---|---|
| typeCapacity | 01 ESTANDAR, 02 ARTICULADO, 03 MIDIBUS, 04 MICROBUS, 05 TURÍSTICO, 06 MINIBUS |
| fuelType | DE DIESEL ELECTRICO, EL ELECTRICO, ET ETANOL, GB GASOIL/BIODIESEL, GN GAS NATURAL, H HIDROGENO |
| accesibility | 01 PISO NORMAL, 02 PISO BAJO SIN RAMPA, 03 PISO BAJO CON RAMPA, 04 PISO BAJO CONTINUO CON RAMPA, 05 PISO BAJO CONTINUO SIN RAMPA |
| colour | B AZUL, R ROJO, W BLANCO, Y AMARILLO |
| capacity | "Total de plazas sentados+de pie" |

Fleet active on 31 Dec 2025 (rule: `dateIni` <= 31 Dec 2025 <= `dateEnd`, one count per `vehicleId`): **2,210 buses**.

| | Standard | Articulated | Midibus | Microbus | Minibus | Total |
|---|---|---|---|---|---|---|
| Natural gas (GN) | 1,650 | 85 | 0 | 13 | 0 | 1,748 |
| Electric (EL) | 408 | 0 | 20 | 0 | 24 | 452 |
| Hydrogen (H) | 10 | 0 | 0 | 0 | 0 | 10 |
| Total | 2,068 | 85 | 20 | 13 | 24 | 2,210 |

Zero-emission share: 462 of 2,210 = 20.9 %. EMT publishes "2210 autobuses" (V, Carta de Servicios 2026, printed page 3 (PDF page 4)). The two agree exactly.

Anything odd:
1. **5,675 rows are exact duplicates** of another row. Count vehicles by `vehicleId`, never by rows.
2. The first line of the file is blank. Text fields are padded with spaces (`"01 "`, `"EL "`). Strip before comparing.
3. `accesibility` has both `04` and `4`. `colour` has `A` and `?`, which are not in the dictionary.
4. **No vehicle enters after 5 Jun 2025.** Buses delivered since then are not in the file. 61 retirements are dated 2026, which leaves 2,149 active
   today. The 31 Dec 2025 baseline is sound. The file cannot show the 2026 fleet.
5. Entries by year: 2018 382; 2019 250; 2020 265; 2021 160; 2022 354; 2023 202; 2024 116; 2025 83.
6. All 85 articulated buses run on gas. No articulated electric bus existed on 31 Dec 2025.

## 7. Electricity (REE)

See `electricity_factor.md`. Six JSON responses, the REE page and the method PDF are in `pipeline/data_raw/ree/`.
One row of a response = one technology (or the total) for one period, with its value.

## 8. Calendars and disruption evidence used for the reference day

| File | What | Rows or pages |
|---|---|---|
| `madrid_calendars/ayto_madrid_calendario_laboral_2013_2027.csv` | city labour calendar, one row per date 2013-2027: working day, Saturday, Sunday or holiday, with holiday name | 5,477 rows |
| `madrid_calendars/orden_2034_2026_calendario_escolar_2026-27.pdf` | school calendar order, BOCM 4 Jun 2026 | 5 pages |
| `madrid_calendars/calendario-escolar_26-27.pdf` | summary sheet of the same calendar | 2 pages |
| `press_disruptions/*.html` | two press articles on the 11 Nov 2026 strike; four transport-authority pages (status on 14 Nov 2026, Metro line 10 closure, S10 substitute line) | 6 files |
| `emt_published_figures/CS_TransporteUrbano_2026.pdf` | Carta de Servicios 2026, EMT headline figures for 2025 | 18 pages |

## Not found or not done

- October 2025 supply: no file on the portal.
- A published dictionary for the EMT calendar codes, the `depo` codes and the `grpLin` codes.
- EMT's January 2026 press release on 2025 ridership: the page returned HTTP 403 and was not opened. A search result quoted a
  provisional figure of 512,028,994. Not used.
- An older feed build covering September 2026.
- Line 34 and Carabanchel: taken from the brief's own wording, not from a document we opened.

## What this means for the story

- H1 (line level): supported so far. On the reference pair 226 of 232 lines average 300 km or less per bus. The two extra lines run under 60 km a day.
- H2 (depot level): untested here. Two inputs for it: the sum of line peaks (1,998) is 8.8 % above the buses on the road at the busiest
  hour (1,837), and the lines file carries a five-value depot code that may give an official line-to-depot split.
- H3 (city level): untested here. The baseline is firm: 2,210 buses, 462 zero-emission (20.9 %), 85 articulated, all on gas.
