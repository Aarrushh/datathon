# Madrid reference day

Label: src-madrid. Written 14 Nov 2026 (a Saturday). All data downloaded 14 Nov 2026.
Classes: V verified from the source, D derived from source data, P proxy, A assumption.

## Recommendation

| Use | Date | Class |
|---|---|---|
| Timetable (File 2 `daily_km`, File 1 `reference_date`, duties) | **Wednesday 18 November 2026** | D |
| Bus supply (File 2 `peak_buses`) | **Wednesday 30 September 2026** | P |

No single date has both sources. The feed starts on 14 Nov 2026. The supply data ends on 30 Sep 2026.
This keeps the dates the team already uses. Nothing has to be recomputed for the date itself.

### The two sentences for the report

> We use Wednesday 18 November 2026 as the Madrid reference date: a regular working Wednesday inside the validity of the EMT
> timetable feed downloaded on 14 November 2026 (14 Nov 2026 to 31 Dec 2027), outside public and school holidays, with no
> strike or major disruption known when the analysis was frozen. EMT publishes its bus-supply data one month in arrears and
> the latest file ended on 30 September 2026, so `peak_buses` comes from Wednesday 30 September 2026, the closest published
> regular winter-timetable Wednesday; in 2025 the same late-September and mid-November days differed by 0.07 % in total peak buses.

## What the brief asks

"a Tuesday or Wednesday that is a working day in the operator's calendar, outside public and school holiday periods
(Christmas, Easter and the summer timetable ...), with no known strikes, major events or service disruptions, and within
the validity period of the GTFS feed" (brief, Section 2).
For `peak_buses`: "if that date is not yet published, use the closest equivalent weekday and document it" (brief, File 2).

## What each source covers

| Source | Covers | Class | Where |
|---|---|---|---|
| Feed at the notebook URL (`transitemt.zip`, built 14 Nov 2026) | 14 Nov 2026 to 31 Dec 2027 | V | `calendar.txt` |
| Feed on the portal (`gtfs_emt.zip`, built 13 Nov 2026) | 12 Nov 2026 to 31 Dec 2027 | V | `calendar.txt` |
| Feed the team downloaded earlier | from 6 Nov 2026 | V | team notebook output "GTFS starts 20261106" |
| Supply 2026 (`2026busoferta.zip`) | 1 Jan to 30 Sep 2026 | V | min and max of `FechaSer` |
| Ridership 2026 | 1 Jan to 30 Sep 2026 | V | min and max of `Fecha` |
| EMT operation calendar | 1 Jan 2024 to 31 Dec 2027 | V | `calendar.csv` |

**Dates covered by both the feed and the supply data: none.** The gap is 14 Nov minus 30 Sep = 45 days.
The portal was re-checked at 19:28 UTC on 14 Nov 2026: no October supply file yet (`pipeline/data_raw/_recheck_log.json`).
Re-checked again at 23:56 UTC on 14 Nov 2026: still no October file; no resource changed on any of the six EMT datasets; feed and REE response unchanged.

Why the gap exists:
- Supply is published "aproximadamente, los días 15 de cada mes y a mes vencido" (EMT file description, `contenidocochescc_.md`).
  The September file was posted on 15 Oct 2026. Last year the October file was posted on 18 Nov and November on 15 Dec.
- The feed's start date moves forward with every build (6 Nov, 12 Nov, 14 Nov in three copies). The portal keeps only the latest build.
  An older build that covers September was not found on the EMT portal. Third-party feed archives were not tried: they need an account or key.

## Feed-side candidates: every Tuesday and Wednesday from 14 Nov 2026 to 31 Jan 2027

Full table: `pipeline/research/reference_day_candidates.csv` (22 feed rows, 10 supply rows).
All regular dates give the same timetable: services LA + LJ, 38,396 trips, 234 lines, 338,946.3 service km (D).
So the choice among regular dates does not change any km figure.

| Date | Day | Feed services | EMT calendar | City calendar | School | Verdict |
|---|---|---|---|---|---|---|
| 17 Nov 2026 | Tue | LA+LJ | LA, winter | working day | school day | regular |
| **18 Nov 2026** | Wed | LA+LJ | LA, winter | working day | school day | **regular, recommended** |
| 24 Nov 2026 | Tue | LA+LJ | LA, winter | working day | school day | regular |
| 25 Nov 2026 | Wed | LA+LJ | LA, winter | working day | school day | regular |
| 1 Dec 2026 | Tue | LA+LJ | LA, winter | working day | school day | regular |
| 2 Dec 2026 | Wed | LA+LJ | LA, winter | working day | school day | regular |
| 8 Dec 2026 | Tue | FE+LJ | FE | public holiday (Inmaculada) | no school | rejected |
| 9 Dec 2026 | Wed | LA+LJ | LA, winter | working day | school day | avoided: day after a two-day holiday (A) |
| 15, 16 Dec 2026 | Tue, Wed | LA+LJ | LA, winter | working day | school day | regular |
| 22 Dec 2026 | Tue | LA+LJ | LA, winter | working day | last school day, short hours allowed | regular but weak |
| 23, 29, 30 Dec 2026; 5 Jan 2027 | | LA+LJ | NA (Christmas) | working day | Christmas holidays | rejected |
| 6 Jan 2027 | Wed | LA+LJ | NA | public holiday (Epifanía) | Christmas holidays | rejected |
| 12, 13, 19, 20, 26, 27 Jan 2027 | | LA+LJ | LA, winter | working day | school day | regular, far from the supply date |

Why 18 Nov among the regular ones: it is the first Wednesday in the feed, so it is the closest to the supply date (49 days),
it has the same weekday as the supply date, and it is five weeks before the Christmas day types start in EMT's calendar (23 Dec).

### Check against the feed's `calendar_dates.txt` (V)

Eight rows, none on 17 or 18 Nov 2026:
- service 842 added on 21 and 22 Nov 2026 (special line SE6, a weekend);
- FE added and LA removed on 7 Dec, 8 Dec and 25 Dec 2026.

Two feed oddities, neither touches the reference date: service LJ (Monday to Thursday) is not removed on the 7 and 8 Dec holidays,
and the feed has no Christmas service although the EMT calendar marks 23 Dec to 6 Jan as type NA.

### Check against public holidays (V)

Source: Ayuntamiento de Madrid, "Calendario laboral", CSV for 2013-2027, landing page
https://datos.madrid.es/dataset/300082-0-calendario_laboral (file saved 14 Nov 2026).
Holidays in the city from October 2026: 12 Oct, 2 Nov, 9 Nov (Almudena, local), 7 Dec, 8 Dec, 25 Dec; then 1 and 6 Jan 2027.
17 and 18 Nov 2026 are "laborable". 30 Sep 2026 is "laborable".

### Check against the school calendar (V)

Source: ORDEN 2034/2026, BOCM no. 131, 4 June 2026, https://www.bocm.es/boletin/CM_Orden_BOCM/2026/06/04/BOCM-20260604-13.PDF
(opened 14 Nov 2026).
- Christmas: "desde el día 23 de diciembre de 2026 hasta el día 6 de enero de 2027, ambos inclusive".
- Easter: 20 to 28 March 2027.
- Days off in 2026: 12 Oct, 2 Nov, 7 and 8 Dec, plus local holidays. Non-teaching days: 7-8 Jan, 12 and 15 Feb, 19 and 29 Mar 2027.
- Term starts 7 Sep 2026 (primary) and 8 Sep 2026 (secondary).
17 and 18 Nov 2026 are school days. 30 Sep 2026 is a school day.
One caveat for the supply date: between 7 and 30 Sep public primary schools may teach mornings only (section 6.3 of the Order).
The seasonal check below shows no effect on bus supply.
This is the public non-university calendar of the Comunidad de Madrid. We assume it stands for school travel in general (A).

### Check for strikes, events and disruptions

| Finding | Source | Class |
|---|---|---|
| Wed 11 Nov 2026 was a general strike. EMT calendar day type HU. | `calendar.csv`; press: "La EMT mantendrá entre el 40 % y el 50 % de sus autobuses" (articulo14.es, published 10 Nov 2026) | V |
| Wed 28 Oct 2026 has EMT day type EV. Cause not found. | `calendar.csv` | V for the code, cause not_found |
| The EMT calendar marks some days with an undocumented flag "BBB": 8, 11 and 18 Sep, 11 Oct, 24-31 Oct, 10-12 Nov, 27 Nov, and 23-31 Dec 2026 except 25 Dec. | `calendar.csv` | V for the flag, meaning not_found |
| 17 and 18 Nov 2026: day type LA, winter season, no flag. | `calendar.csv` | V |
| Transport authority status page on 14 Nov 2026, 20:32 Madrid time: no strike listed. EMT notices are three detours on Sunday 15 Nov and long-running road works. | https://www.crtm.es/comunicacion/actualidad-del-servicio/avisos/informacion-actualizada?lang=es (opened 14 Nov 2026) | V |
| A web search on 14 Nov 2026 found no strike call for EMT on 17 or 18 Nov 2026. | search engine, not a source | A |
| Metro line 10 is closed between Cuzco and Nuevos Ministerios "Desde el 28 de marzo de 2026 y hasta finales de año". EMT runs substitute line S10. | https://www.crtm.es/comunicacion/actualidad-del-servicio/avisos/avisos-metro/28_03_2026-suspension-metro-l10-cuzco-nuevos-ministerios/ (opened 14 Nov 2026) | V |

18 Nov 2026 is four days in the future on the day of this analysis. "No known strike" is true as of 14 Nov 2026 only (A).
Repeat the status-page check after 18 Nov and before the files are frozen.

The Metro line 10 closure is a standing disruption on both dates. It adds temporary bus lines to the network (see below). Disclose it.

## Supply-side candidates: Tuesdays and Wednesdays of September 2026

| Date | Day | EMT season | Lines | Sum of line peaks | Bus-hours | Network peak | Passengers | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1 Sep | Tue | VN (summer) | 232 | 1,284 | 18,833 | 1,124 | 1,296,246 | rejected: summer |
| 2 Sep | Wed | BJ | 232 | 1,603 | 22,969 | 1,443 | 1,406,408 | rejected: not winter, no school |
| 8 Sep | Tue | IM | 232 | 1,734 | 24,394 | 1,568 | 1,682,719 | rejected: not winter |
| 9 Sep | Wed | IM | 232 | 1,710 | 24,058 | 1,540 | 1,629,645 | rejected: not winter |
| 15 Sep | Tue | IV (winter) | 232 | 1,933 | 27,083 | 1,762 | 1,730,646 | regular, still ramping up |
| 16 Sep | Wed | IV | 233 | 1,917 | 26,858 | 1,743 | 1,718,016 | regular, still ramping up |
| 22 Sep | Tue | IV | 232 | 2,003 | 28,066 | 1,838 | 1,766,288 | regular |
| 23 Sep | Wed | IV | 232 | 1,992 | 27,844 | 1,829 | 1,769,948 | regular |
| 29 Sep | Tue | IV | 233 | 2,023 | 28,130 | 1,855 | 1,797,087 | regular |
| **30 Sep** | Wed | IV | 232 | 1,998 | 27,902 | 1,837 | 1,804,139 | **regular, recommended** |

All figures D from `2026busoferta.zip` and the 2026 ridership file. All ten days have supply day type LA.
"Sum of line peaks" is the sum over lines of the highest hourly bus count. "Network peak" is the highest hourly total (hour 9 on 30 Sep).

## Is 30 September a fair stand-in for 18 November?

| Test | Result | Class |
|---|---|---|
| Same timetable season | Both in EMT winter season IV (14 Sep to 31 Dec 2026) | V |
| Last year, same comparison: Tue/Wed 16-30 Sep 2025 vs Tue/Wed 11-26 Nov 2025, median sum of line peaks | 2,040 vs 2,041.5 (+0.07 %) | D |
| Last year, bus-hours | 28,824 vs 28,935.5 (+0.39 %) | D |
| Last year, line by line: Wed 24 Sep 2025 vs Wed 19 Nov 2025 | 232 lines in both; 162 same peak, 63 differ by 1 bus, 7 by 2 or more | D |
| Line set: feed on 18 Nov vs supply on 30 Sep | 232 lines in both; 2 only in the feed; 0 only in supply | D |
| Day-to-day noise: 30 Sep vs 29 Sep 2026 | 187 lines same peak, 41 differ by 1 bus, 4 by 2 or more | D |
| 30 Sep vs the February-June 2026 median | -2.06 % in sum of line peaks | D |
| One independent anchor: line S10 | supply shows 15 buses at peak; the authority says "Dotación: 15 autobuses en hora punta" | V |

Reading: at network level late September and mid-November are the same. At line level about three lines in ten move by one bus
from one day to the next. That is the real uncertainty in `peak_buses`, whatever date is chosen.
The supply file counts buses actually in service, so it carries daily operating noise.

Source for the S10 quote: https://www.crtm.es/comunicacion/actualidad-del-servicio/avisos/19032026-alternativas-de-transporte-suspension-l10-metro-cuzco-nuevos-ministerios/
(page dated 19 Mar 2026, updated September 2026, opened 14 Nov 2026).

## What the pair gives (all class D)

| Quantity | Value |
|---|---|
| Lines with at least one trip on 18 Nov 2026 | 234 |
| Lines with a supply record on 30 Sep 2026 | 232 |
| Lines in the feed without supply record | 2: SE730 (41.2 km, 6 trips) and SE766 (52.6 km, 6 trips) |
| Service km on 18 Nov 2026 | 338,946.3 (shape distances); 339,053.2 by geodesic length of the shapes |
| Sum of line peaks on 30 Sep 2026 | 1,998 buses |
| Average km per peak bus | 169.6 |
| Lines over 300 km per bus (standard screen) | 6 of 232: 88, 112, 164, 179, 200, 203 |
| Lines over 240 km per bus (articulated screen) | 27 of 232 |

### The two lines without supply record

SE730 (Plaza Eliptica - Pinar de San Jose) and SE766 (Atocha - Poligono Industrial de Vallecas) are seasonal.
In the supply data they ran from 23 Nov 2025 to 1 Apr 2026 with one bus each on every day (D).
The feed lists them under service LA for its whole validity, so they count as active on 18 Nov 2026.
The brief says to keep such lines "in File 2", estimate `peak_buses` "with a documented proxy" and list them in the report.
Proxy: **1 bus each** (their own published maximum; also one timetable block each). Class D.
**File 2 therefore has 234 rows, not 232.** File 1 `n_bus_lines` for Madrid is 234.
Their purpose (winter shelter shuttles) is our reading of the route names and season. It was not confirmed in a source we could open (A).

### Temporary lines inside the 234 (disclose in the report)

The lines file puts seven of the 234 lines in group 171: SE730, SE766, SE3, SC1, SC2, S10, SE2 (D).
Together: 5,533 km a day (1.6 % of the network) and 51 peak buses (2.6 %), plus the two proxied buses.
S10 is confirmed as a Metro replacement (V, see above). That the others are temporary is our reading of their names and dates (P).
They are active on the reference date, so they belong in File 2. They are not permanent network.

## Sensitivity of the line-level result to the supply date (H1)

| Supply basis | Lines over 300 km per bus | Lines over 240 km per bus |
|---|---|---|
| Wed 30 Sep 2026 (recommended) | 6 | 27 |
| Tue 29 Sep 2026 | 7 | 25 |
| Median of the six regular late-September days | 8 | 27 |
| Worst case: every line one bus fewer | 28 | 56 |
| Best case: every line one bus more | 2 | 7 |

Class D. The claim "most lines fit one overnight charge" holds on every published day: 224 to 226 of 232 lines pass the standard screen.
22 lines sit within one bus of the 300 km limit. Those are the ones to examine at duty level.

## What to do next

1. **Freeze the feed file.** Keep `pipeline/data_raw/emt_gtfs/transitemt.zip` (sha256 in `SOURCES.csv`, id S1a) in the shared folder
   and make the notebooks read that copy. A fresh download after 18 Nov will start later than 18 Nov and the date filter will find no service.
2. **Check the portal for the October supply file** from Monday 16 Nov. If it is there before the freeze, the closest published
   regular Wednesday becomes **Wed 21 Oct 2026**, not 30 Sep. Do not take Wed 28 Oct: the EMT calendar marks it EV and flagged.
   The notebook's "auto" rule would pick 28 Oct. Add the EMT calendar test (day type LA, season IV, no flag) to that rule.
3. **Keep SE730 and SE766** in File 2 with 1 bus each and name them in the report.
4. **Re-check disruptions** for 18 Nov after that date (authority status page).
5. November supply, which contains 18 Nov itself, is due around 15 Dec 2026. If the deadline is later than that, use it.

## Reproduce

- `pipeline/scripts/src_madrid_refday.py` writes `reference_day_candidates.csv`, `reference_day_line_check.csv`, `reference_day_facts.json`.
- `pipeline/scripts/src_madrid_verify.py` recomputes the headline numbers with the standard library only (`src_madrid_verify.json`).
- `pipeline/scripts/src_madrid_recheck.py` compares the live portal with the saved snapshots.

## What this means for the story

- H1 (line level): supported so far. 226 of 232 lines pass the 300 km average screen on the recommended pair, and 224 to 226 on any
  late-September day. This is the average screen only; duty-level km is still to be reported.
- H2 and H3: untested by this work. The reference pair fixes their inputs: 338,946 km and about 2,000 peak buses.
