<div class="draftnote">

**Draft notes for the team (delete before submission)**

- The team settled the open decisions on 15 November 2026: Paris reading B, Madrid target year 2030, five depots, La Elipa's planned 20 MW kept and tagged Estimated, fleet 2,210, S0 with the renewal floor, 134 M EUR of committed depot works outside capex, Opportunity label for the six lines over range. Each is recorded in the register (Annex J) as team-decided.
- Not done yet: team name, a run of the notebooks on Colab (pandas 2).
- Evidence tags: V verified from a cited source, D derived from source data, P proxy, A assumption.

</div>

# Every line, every depot, every kilowatt

**Electrifying EMT Madrid's bus network: analytical report** · Team: [team name] · Reference day: Wednesday 18 November 2026

## 1. The answer in brief

Madrid can run a fully zero-emission bus network with the buses and chargers the brief specifies. It cannot do so by 2030 under credible conditions. We recommend committing to **100% zero-emission by 2032**, with managed charging at every depot from the first day.

Three findings carry the argument:

1. **Battery range is not the limit.** 228 of 234 lines can run a full day on one overnight depot charge [D]. In our simulation of the day, 2,005 of 2,098 electric bus duties (95.6%) finish with battery left [D].
2. **Depot power is the limit.** With charging spread over the night, the five depots need 71 MW. EMT has about 31 MW contracted today [V]. Three depots need between 2.3 and 5.0 times their connection even with managed charging [D].
3. **2030 is a question of timing and money.** It requires about 480 new buses a year in 2028-2030. EMT's best year was 382 [D]. No peer city with a zero-emission target aims before 2035 [V].

The recommendation holds on three conditions: grid reinforcement at Fuencarral and Entrevías by 2028 and Sanchinarro's 8 MW in 2027; delivery of about 380 electric buses a year from 2028; and a top-up or vehicle swap for the roughly 30 lines where some duties run short.

## 2. Method

We built everything from EMT's own open data for one reference day, Wednesday 18 November 2026 [D]: the timetable feed (234 lines, 38,396 trips), the hourly record of buses in service, and the vehicle register. Mandatory outputs use only the brief's fixed parameters (Annex A). Four notebooks produce Files 1-4, and a fifth step simulates each of the 2,106 bus duties through the day and night. A duty is one bus's full day of trips.

Each stage was rechecked by a reviewer who had not built it, recomputing the files from the raw data. Every value carries an evidence tag. The register in Annex J holds 167 assumptions: 56 tested and holding, 1 tested and failing, 96 open, and 14 settled by a team decision.

## 3. Baseline

**Fleet on 31 December 2025: 2,210 buses** [D], of which 452 battery-electric, 10 hydrogen and 1,748 CNG. That is 462 zero-emission buses, 20.9% of the fleet. We counted every vehicle active in EMT's register on that date. The total matches EMT's 2026 service charter [V]. Other published totals differ for reasons we could trace: 2,239 in the annual accounts counts buses owned, including some not in service; 2,150 is the register after 60 CNG buses left in early 2026 (Annex B).
**Network on the reference day:** 234 lines, 338,945 km, 2,000 buses in service at each line's peak [D]. The difference between 2,210 and 2,000 is the reserve: 210 buses, 10.5% of the peak. Files 2 and 3 count active buses only. Reserve buses are documented separately and never added to `buses_assigned` (Annex D).

## 4. Lines: range is not the limit

The brief's test compares each line's average km per bus per day with the bus range. 228 lines pass and are labelled Depot. Six lines (88, 112, 164, 179, 200, 203) exceed the range. We label them Opportunity because a five-minute top-up at each terminal would cover the gap, but that rests on a 360 kW charger that is not a brief value [A]. If the team prefers the strict reading, the six lines (30 buses, 1.5%) become Not_feasible and File 3 does not change.
Five lines are Articulated (27, 34, 70, 136, 141) and 229 Standard. Only lines 27 and 34 have firm evidence; the others are proxies (Annex C).

Averages hide long duties, so we also tested every duty. With the trips to and from the depot included, 93 of 2,098 electric duties in the 2030 plan end with an empty battery [D]. They are spread over 30 lines and miss 7.55 MWh a day, 1.6% of daily energy. These duties need a midday top-up or a vehicle swap, which we have not priced.

## 5. Depots: power is the bottleneck

Lines were assigned to depots by distance, subject to a cap per depot based on its 2021 share of the fleet (Annex D). The table gives File 3. Managed charging spreads the night's energy evenly over the 23:00-06:00 window. Unmanaged charging has every bus draw 100 kW at once.

| Depot | Active buses | All at once (MW) | Managed (MW) | Connection (MW) | Managed need / connection | Status | Conversion year |
|---|---|---|---|---|---|---|---|
| Carabanchel | 446 | 44.6 | 15.5 | 17.3 | 0.9 | Ready | 2027 |
| Sanchinarro | 297 | 29.7 | 12.7 | 3.2 | 3.9 | Critical | 2028 |
| Fuencarral | 510 | 51.0 | 18.1 | 7.75 | 2.3 | Critical | 2029 |
| Entrevías | 418 | 41.8 | 13.3 | 2.65 | 5.0 | Critical | 2030 |
| La Elipa | 329 | 32.9 | 11.5 | 20.0 (planned) | 0.6 | Ready | 2030 |
| **Total** | **2,000** | **200.0** | **71.0** | | | | |

Charging all at once needs 200 MW. Managing it needs 71 MW. Management alone decides whether Carabanchel and La Elipa are Ready, and it is not enough for the other three.

**What the connection figures are.** Four depots use the contracted power for the 00:00-08:00 tariff period in EMT's electricity tender of February 2025 [V]. This is a billing limit, not the capacity of the cable. La Elipa has been closed since March 2022 and has 0.04 MW today; the 20 MW is the substation in the rebuild awarded on 30 September 2026 [V], usable from about mid-2029 [D]. Because it is planned and not in service, File 3 tags it Estimated; the other four are Evidenced. We tested seven connection hypotheses (Annex E). Fuencarral is Critical in all seven and in all 1,000 random draws. Sanchinarro's announced 8 MW for 2027 [V] still leaves it Critical.

**Two caveats.** La Elipa receives 329 active buses, or 363 with its share of the reserve, against 318 places in the new depot [V]. And if La Elipa is treated as closed, Fuencarral carries 779 buses and needs 3.6 times its connection.
## 6. Scenarios

**S0, the trend.** The unadjusted pace is 77.2 zero-emission buses a year: the stock rose from 76 at the end of 2020 to 462 at the end of 2025 [D]. We adjust it twice, each time on evidence:

- 2026 and 2027 use EMT's budgeted deliveries, 70 and 65 buses [V], in place of 77.
- From 2033, EMT buys at least as many electric buses as CNG buses reach 15 years. EMT has said its last CNG purchase was its final one [V], so retiring gas buses can only be replaced by zero-emission ones.
The first adjustment moves 2030 from 38.4% to 37.5%. The second lifts 2035 from 55.8% to 76.5%.

**S1, 100% by 2030.** It is technically possible and we built it: every line has a conversion year and every depot can be made Ready. It is not credible, for three reasons:

- **Deliveries.** Depot power allows only 159 and 158 buses in 2026 and 2027. That leaves 485, 472 and 474 in 2028-2030, 1.3 times EMT's best year (382 buses entered the fleet in 2018) and more than six times the past pace.
- **Depot power.** Fuencarral and Entrevías need grid reinforcement by 2028. We found no published plan for either [A].
- **La Elipa** cannot take buses before mid-2029.

**Earliest credible year: 2032.** With the 135 buses already budgeted for 2026-2027 and 382 a year from 2028, the last CNG bus leaves in 2032. At 300 a year it is 2033; at 250, 2034. For 2030 itself to hold, EMT would need a tender in 2027 for about 480 buses a year and reinforced connections at three depots by 2028.

| 2026-2035 | S0 trend | S1 100% by 2030 | Difference |
|---|---|---|---|
| Zero-emission share in 2030 | 37.5% | 100% | |
| Zero-emission share in 2035 | 76.5% | 100% | |
| Capex (M EUR) | 924 | 1,273 | +349 |
| CO2 avoided, cumulative (kt) | 354 | 843 | +489 |
| CO2 in 2030 (kt a year) | 102.5 | 19.5 | |
| CNG buses retired before 15 years | 418 | 1,681 | |

**Cost method.** Constant 2025 euros, undiscounted. Buses at the brief's prices. One 100 kW charging position per added bus at 38,983 EUR [D]. Depot works at 56,780 EUR per position [D] and grid reinforcement at 150,000 EUR per MW [P], both only at depots that are not Ready. In S1 buses are 89% of capex; depot works are 69 M EUR and 25.6 MW of grid reinforcement only 3.8 M EUR. The grid figure looks low; five times more would add 1%. The 134 M EUR of depot works EMT has already committed (La Elipa, Sanchinarro, Carabanchel) falls in both scenarios and is outside these totals (Annex F).

**The price of acceleration is not robust.** The extra 349 M EUR avoids an extra 489 kt: 715 EUR per tonne. But this is mostly timing. In 2035, S0 still has 520 gas buses to replace. If buses last 12 years the premium is about zero; at 18 years it is 1,275 EUR per tonne. We report the range, not the number.

## 7. Benchmark and lessons for Madrid

We rebuilt one working day for Helsinki, Berlin, Brussels and Paris from their timetable feeds with the same code, on the same date, filtered to the operator perimeter the brief sets (Annex H). Fleet figures come from each operator's publications.

| City | Lines | Daily km | Fleet | Zero-emission share | Target year | Charging |
|---|---|---|---|---|---|---|
| Madrid | 234 | 338,945 | 2,210 | 20.9% | 2030 | Depot |
| Helsinki | 390 | 289,727 | 1,304 (proxy) | 46.0% | 2035 | Depot |
| Berlin | 215 | 291,770 | 1,532 | 18.1% | none | Depot |
| Brussels | 53 | 96,577 | 862 | 10.8% | 2035 | Mixed |
| Paris | 303 | 523,071 (proxy) | 4,700 (proxy) | 23.4% | none | Depot |

Berlin and Paris have no year because their targets are for clean or fossil-free fleets, not zero tailpipe emissions. The Paris perimeter has two readings; the other gives 254 lines and 14% fewer km.
**Lessons for Madrid**

- **Order the grid connection before the buses.** Helsinki reports lead times of six months to five years; Paris agreed 10 to 15 MW per depot with its distributor in advance.
- **Treat load management as part of the depot.** Berlin designs it in; Paris rolls out smart charging depot by depot.
- **Convert one depot completely, then the next.** Brussels does this. Paris needed about three years to convert a depot in service, and it had 25 depots to move buses between. EMT has five.
- **Keep overnight depot charging as the rule and terminal charging as the exception.** Helsinki puts a terminal charger at about ten times the cost of a depot charger and a year of lead time. Berlin and Brussels use it for articulated buses.
- **Be wary of 2030.** Berlin's 2030 legal target slipped to 2035. Madrid would need to gain 15.8 points of zero-emission share a year from now.

## 8. Sensitivity and limitations

What is robust: Files 1-4 were recomputed independently at each stage. Fuencarral is Critical under every hypothesis. More than 95% of duties fit one night charge with or without depot runs. Across 1,000 random draws, S1 capex stays between 1,239 and 1,405 M EUR.

What depends on an assumption: the 2032 date (grid works by 2028, 382 buses a year); the price per tonne (bus life); Sanchinarro, Entrevías and La Elipa's status, which change with the connection hypothesis (Annex G).

Limitations:

- The mandatory ×365 rule gives 123.7 million km a year against 101.9 million published by EMT [V]. A real week from the feed gives 110.4 million. Absolute energy, fuel and CO2 are about a fifth too high; comparisons between scenarios are unaffected.
- Helsinki's and Paris's fleets are proxies, and Paris's km could not be validated against a published figure.
- Terminal chargers for the six Opportunity lines and top-ups for the 93 short duties are not costed.
- Las Tablas, EMT's planned sixth depot, is outside Files 1-4. Its opening year and connection are not published; we show it as a what-if only.

## 9. Roadmap

| When | What EMT should do |
|---|---|
| 2026-2027 | Tender about 380 buses a year for 2028 onward. Request grid reinforcement at Fuencarral and Entrevías. Install managed charging at Carabanchel, the only depot ready today. |
| 2027 | Sanchinarro's 8 MW in service; request the further power it needs (12.7 MW). |
| 2028 | Reinforced connections at Fuencarral and Entrevías. Deliveries rise to about 380 a year. |
| Mid-2029 | La Elipa reopens as an all-electric depot with 20 MW. |
| 2032 | Last CNG bus leaves service. |

Delaying two years against the 2030 goal is the well-argued option: it keeps deliveries within what EMT has already shown it can absorb and gives the grid works time to finish.

<div class="pagebreak"></div>

# Annexes

## Annex A. Fixed parameters and factors

| Parameter | Standard | Articulated | Tag |
|---|---|---|---|
| Energy use (kWh per km) | 1.30 | 1.85 | brief |
| Range (km) | 300 | 240 | brief |
| Usable battery (kWh), range × energy use | 390 | 444 | D |
| CNG use (kg per km) | 0.45 | 0.65 | brief |
| Bus price (EUR) | 615,000 | 800,000 | brief |

Charger 100 kW; charging window 23:00-06:00 (7 hours); charging efficiency 90%; 365 service days (all brief). Electricity: 108.4 g CO2e per kWh, Red Eléctrica, national, 2025 [V]. CNG: 2.787 kg CO2e per kg, tank to wheel, MITECO 2025 [V]. Hydrogen buses count as zero tailpipe; production emissions are not added [A].

## Annex B. Fleet baseline reconciliation

Rule: a vehicle is active on 31 December 2025 if its register entry starts on or before that date and ends after it, counted by vehicle id [D].

| Technology | Size | Buses | Mean age (years) |
|---|---|---|---|
| CNG | Standard | 1,650 | 6.4 |
| CNG | Articulated | 85 | 10.2 |
| CNG | Other | 13 | 14.3 |
| Battery-electric | Standard | 408 | 2.8 |
| Battery-electric | Other | 44 | 3.8 |
| Hydrogen | Standard | 10 | 0.9 |
| **Total** | | **2,210** | |

| Year end | Fleet | Zero-emission | Share | Net added |
|---|---|---|---|---|
| 2020 | 2,066 | 76 | 3.7% | |
| 2021 | 2,095 | 125 | 6.0% | 49 |
| 2022 | 2,090 | 175 | 8.4% | 50 |
| 2023 | 2,102 | 265 | 12.6% | 90 |
| 2024 | 2,145 | 380 | 17.7% | 115 |
| 2025 | 2,210 | 462 | 20.9% | 82 |

Unadjusted pace: (462 − 76) / 5 = 77.2 a year. Five plug-in hybrids coded as both electric and gas in 2020 are not counted as zero-emission; counting them gives 76.2 (AS-092).

Other published totals: 2,239 (456 electric, 10 hydrogen, 1,773 CNG) in the annual accounts, read as buses owned including units not yet in service or already withdrawn [A]; 2,150 in the register from 7 March 2026 after 60 CNG buses left [D]. See AS-026 to AS-028.

## Annex C. Lines: method and exceptions

- **Lines.** One line per route with at least one trip on 18 November 2026: 234. Two lines (SE730, SE766) have no record in the supply file; their peak is taken from the timetable [P].
- **Daily km.** Each trip counted once at the length of its shape. Frequency rows are not expanded because trips are already listed one by one [D].
- **Peak buses.** Highest number of buses in service in any hour, from EMT's supply file for Wednesday 30 September 2026, the latest regular Wednesday available [P]. In 2025 the same substitution differed by 0.07%.
- **Bus type.** Articulated: lines 27 and 34 on evidence, 70 on a weak source, 136 and 141 by passengers per peak bus [P]. Articulated lines together may use at most 76 peak buses: the 85 articulated buses in the fleet, scaled to buses in service [A].
- **Charging strategy.** Depot if km per bus per day is within range. Otherwise Opportunity if the shortfall per bus needs at most 5 minutes of charging at 360 kW per terminal arrival [A]; the six lines need 0.1 to 1.9 minutes.
- **Already zero-emission in 2025.** 46 lines (45 battery-electric and line 145, hydrogen), from EMT's statements [A].
- **Duties.** A duty is one timetable block. 2,106 duties against 2,000 peak buses; 2,032 fit the range on passenger km alone (96.5%).

## Annex D. Depot allocation, active and stock buses

**Rule.** Each line goes to the depot with the shortest run to its terminals (straight-line distance × 1.30), subject to a cap per depot equal to its 2021 share of the fleet × 2,000 × 1.10 [A]. The 2021 counts are those in the brief: Carabanchel 458, Fuencarral 486, La Elipa 314, Entrevías 399, Sanchinarro 438 [V].

**Formulas.** Unmanaged peak = active buses × 100 kW. Managed peak = night energy ÷ (7 h × 0.90). Ready if the managed peak is within the connection; Critical if it exceeds 1.5 times the connection; Upgrade in between.

| Depot | Lines | Active buses (File 3) | Reserve share | With reserve | Night energy (MWh) | Nearest, no cap | Four depots |
|---|---|---|---|---|---|---|---|
| Carabanchel | 53 | 446 | 47 | 493 | 97.5 | 358 | 479 |
| Fuencarral | 53 | 510 | 54 | 564 | 113.8 | 519 | 779 |
| La Elipa | 37 | 329 | 34 | 363 | 72.3 | 737 | closed |
| Entrevías | 50 | 418 | 44 | 462 | 83.5 | 242 | 418 |
| Sanchinarro | 41 | 297 | 31 | 328 | 80.1 | 144 | 324 |
| Total | 234 | 2,000 | 210 | 2,210 | 447.1 | 2,000 | 2,000 |

The reserve is spread in proportion to active buses [A] and is for documentation only.

## Annex E. Connection hypotheses

Connection in MW and resulting status (R Ready, U Upgrade, C Critical) for the managed need in File 3.

| Depot | Managed need | Main: contract 00-08 h | Contract 23-24 h | Chargers × 0.58 | Contract + grid node | Low | High | Announced 2030 |
|---|---|---|---|---|---|---|---|---|
| Carabanchel | 15.5 | 17.3 R | 15.9 R | 18.6 R | 22.1 R | 15.0 U | 20.0 R | 17.3 R |
| Fuencarral | 18.1 | 7.75 C | 3.9 C | 3.5 C | 10.3 C | 7.3 C | 10.3 C | 7.75 C |
| La Elipa | 11.5 | 20.0 R | not assessed | 18.4 R | 20.0 R | 0.0 C | 20.0 R | 20.0 R |
| Entrevías | 13.3 | 2.65 C | 1.2 C | 0.6 C | 10.2 U | 2.2 C | 10.2 U | 2.65 C |
| Sanchinarro | 12.7 | 3.2 C | 2.3 C | 1.2 C | 3.2 C | 3.2 C | 13.0 R | 8.0 C |

- **Main.** Contracted access power, tariff period P6, summed over the supply points in use; EMT tender 24/141/2, February 2025 [V]. La Elipa: planned substation [V], not in service.
- **Chargers × 0.58.** Installed charging points × 100 kW × 0.58, the ratio observed at Carabanchel (15.0 MW for 260 points) [D]. Points: Carabanchel 320, Fuencarral 60 [P], La Elipa 318 (planned), Entrevías 10, Sanchinarro 20.
- **Contract + grid node.** Contract plus the largest spare transformer capacity published for the nearest substation; indicative and non-binding [P].
- **Low, high, announced 2030.** From the depot research (AS-022, AS-108).

## Annex F. Scenario and cost methods

**Ranking and years.** Depots are ordered by the year they can be Ready, then by enabling cost per bus: Carabanchel, Sanchinarro, Fuencarral, Entrevías, La Elipa. Within a depot, lines keep one rank order. Years are assigned to spread buses evenly over 2026-2030, subject to each depot's power in each year [A]. Lines per year in S1: 16, 22, 48, 51, 51, after the 46 already zero-emission.

**S1 purchases.** 159, 158, 485, 472, 474 buses in 2026-2030: 1,748 in total, the whole CNG fleet.

**S0 purchases.** 70, 65, then 77 or 78 a year to 2032, then 243, 231 and 233 in 2033-2035 as CNG buses reach 15 years.

| S1 capex 2026-2035 | M EUR |
|---|---|
| Buses replacing CNG | 1,090.4 |
| Chargers, 1,748 positions | 68.1 |
| Depot works | 69.0 |
| Grid reinforcement, 25.6 MW | 3.8 |
| Electric buses replaced at 15 years, 2033-2035 | 41.8 |
| **Total** | **1,273.2** |

Works and grid costs are booked the year before the line converts. Fleet size is held at 2,210 and the 10 hydrogen buses are kept, in both scenarios [A]. Committed projects outside these totals: La Elipa 112.1 M EUR, Sanchinarro 12.6 M, Carabanchel articulated charging points 9.5 M (estimate).

**Comparison of ranking rules (S1).**

| Rule | Buses per year 2026-2030 | Capex 2026-2028 (M EUR) | CO2 avoided 2026-2035 (kt) |
|---|---|---|---|
| Depot by depot, time-aware (used) | 159, 158, 485, 472, 474 | 599 | 843 |
| City-wide ranking | 14, 13, 9, 852, 860 | 58 | 745 |
| Depot by depot, File 3 status only | 51, 69, 50, 788, 790 | 141 | 756 |

## Annex G. Sensitivity tables

| Test | Value | S1 capex (M EUR) | S0 capex (M EUR) | EUR per extra tonne | Note |
|---|---|---|---|---|---|
| Main case | | 1,273 | 924 | 715 | |
| Allocation | nearest depot, no cap | 1,289 | 920 | 748 | La Elipa becomes Upgrade, Sanchinarro Ready |
| Allocation | four depots | 1,296 | 923 | 760 | |
| Connection | low | 1,305 | 934 | 817 | Carabanchel Upgrade, La Elipa Critical |
| Connection | high | 1,254 | 905 | 632 | Sanchinarro Ready, Entrevías Upgrade |
| Connection | contract + grid node | 1,272 | 923 | 668 | Entrevías Upgrade |
| Buses per peak bus | 1.05 | 1,197 | 924 | 586 | main case 1.105 |
| Buses per peak bus | 1.20 | 1,405 | 921 | 903 | |
| Bus size | all Standard | 1,258 | 913 | 718 | |
| Charger cost | 26,333 EUR | 1,251 | 909 | 701 | main case 38,983 |
| Charger cost | 83,324 EUR | 1,351 | 979 | 762 | |
| Reinforcement year | 2029 | 1,273 | 900 | 896 | S1 profile 51, 69, 50, 788, 790; 87 kt less avoided |
| Reinforcement year | 2030 | 1,273 | 900 | 939 | S1 profile 51, 69, 50, 510, 1,068 |
| Bus life | 12 years | 1,394 | 1,395 | −3.5 | |
| Bus life | 18 years | 1,231 | 536 | 1,275 | |

| Deliveries a year from 2028 | 382 | 300 | 250 | 200 | 154 |
|---|---|---|---|---|---|
| Year of 100% | 2032 | 2033 | 2034 | 2036 | 2038 |

**Random draws (1,000).** Connection between low and high, allocation rule, bus size of four lines, energy use × 0.9 to 1.2, reserve 1.05 to 1.15 [A].

| Depot | Managed MW, 5th to 95th percentile | Ready | Upgrade | Critical |
|---|---|---|---|---|
| Carabanchel | 12.6 to 17.6 | 83% | 17% | 0% |
| Fuencarral | 16.8 to 20.9 | 0% | 0% | 100% |
| La Elipa | 10.8 to 26.5 | 33% | 20% | 47% |
| Entrevías | 8.2 to 15.0 | 5% | 18% | 77% |
| Sanchinarro | 6.1 to 14.5 | 20% | 37% | 43% |

S1 capex 1,239 to 1,405 M EUR; extra CO2 price 644 to 880 EUR per tonne.

## Annex H. Benchmark perimeters, filtering and proxies

All cities: reference date Wednesday 18 November 2026; one line per distinct route short name with at least one trip; km as trips × shape length; duplicate trips counted once; frequency rows not expanded.

| City | Perimeter and filter | Fleet and zero-emission | Annual km check (feed week ÷ published) |
|---|---|---|---|
| Helsinki | HSL bus network; route types 701, 702, 704 | 600 electric [V]; total 1,304 derived from HSL's 46% share [P]; range 1,154 to 1,304 | 1.03 (93 million km, rounded) |
| Berlin | BVG agency in the VBB feed; includes about 8% subcontracted service | 1,532 own buses, 277 electric [V]; subcontractors' buses not included | 1.10 |
| Brussels | STIB/MIVB, single agency | 862 including 12 TaxiBus, 93 electric [V] | 1.09 |
| Paris | Lines run by RATP on 31 December 2025, including two RATP subsidiary lots (reading B) | 4,700 and 1,100, rounded press-kit figures [P] | not_found: no published km for this perimeter |
| Madrid | EMT, all lines | 2,210 and 462 [D] | 1.08 |

- **Target years.** Helsinki 2035 and Brussels 2035 [V]. Berlin is empty: its law sets 2030 for alternative drives or non-fossil energy, which is not a zero-tailpipe rule. Paris is empty: its target covers electric plus biomethane. Madrid 2030 from the city's statements of August and November 2024; an August 2023 statement said 2033.- **Grid factors.** Peers use the European Environment Agency's 2025 estimates: Finland 24, Germany 291, Belgium 160, France 35 g per kWh [V]. Madrid uses the brief's source, 108.4; the agency gives Spain 116.
- **Missing values.** Left empty, never filled with a guess: Berlin and Paris target years.

## Annex I. Day simulation

Each duty leaves its depot, runs its timetabled trips and returns; the battery drains at the line's fixed energy use, depot runs included at 20 km/h [A]. At night each bus recharges what it used, up to its usable battery. Unmanaged: 100 kW from arrival. Managed: the flattest depot load that still delivers the energy by 06:00, in 15-minute steps. Night-line duties (85) return after 06:00 and charge outside the window.

| S1, 2030 | All at once (MW) | Managed (MW) | Connection (MW) | First year managed load exceeds connection |
|---|---|---|---|---|
| Carabanchel | 39.4 | 16.1 | 17.3 | never |
| Fuencarral | 42.3 | 18.5 | 7.75 | 2028 |
| La Elipa | 28.0 | 11.9 | 20.0 | never |
| Entrevías | 32.1 | 13.1 | 2.65 | 2029 |
| Sanchinarro | 26.2 | 12.1 | 3.2 | 2027 |

The simulated unmanaged peaks are 12 to 23% below File 3 because buses return at different times. Managed charging leaves 0.59 MWh unmet at La Elipa and 0.27 MWh at Entrevías in 2030.

## Annex J. Assumptions register

167 assumptions: 96 open, 56 tested-holds, 14 team-decided, 1 tested-fails. Full file with evidence links and reviewer notes: `pipeline/gates/assumptions_register.csv`.

| Id | Variable | Value or range | Tag | Sensitivity check | Status |
|---|---|---|---|---|---|
| AS-001 | depot_coordinates (five existing depots) | OSM site-polygon centres: Carabanchel 40.371920,-3.724516; Fuencarral 40.479401,-3.682288; La Elipa 40.420265,-3.649686; Entrevias 40.374508,-3.676009; Sanchinarro 40.483769,-3.646270 | D | Move each point by 300 m (gate position vs polygon centre) and re-run the allocation | tested-holds |
| AS-002 | las_tablas_coordinates | 40.5160, -3.6740, good to about 500 m | P | Shift 500 m along the M-603 | open |
| AS-003 | distributor_per_depot | Carabanchel and Fuencarral: i-DE (stated in BOE 2013). Entrevias, Sanchinarro, La Elipa: UFD (CUPS prefix ES0022 on EMT's own supply points). Las Tablas: not established | V for i-DE pa… | For Las Tablas show both networks | open |
| AS-004 | connection_mw_current (contracted access power, Feb 2025) | Carabanchel 17.3 (15.0 for e-bus charging); Fuencarral 7.75; Entrevias 2.65; Sanchinarro 3.235; La Elipa 0.04 (closed) | V (values); A… | Low / base / high per depot in depot_findings.md | open |
| AS-005 | connection_mw_planned | Sanchinarro 8 MW main + 5 MW backup (not additive), in service 2027 at the earliest; La Elipa substation up to 20 MW, about mid-2029; Las Tablas substation and high-voltage line, MW not published | V (announced… | Slip each date by one year | open |
| AS-006 | non_charging_night_load | Metered hourly maxima Aug 2023-Jul 2024: Carabanchel general supply 1.80 MW; Fuencarral main 4.46 MW (Mar-Jul 2024 only); Sanchinarro 2.14 MW; Entrevias 1.67 MW; all peak at about 23:00 | D | Subtract 0 %, 50 % and 100 % of the metered base load from the connection | open |
| AS-007 | load_curve_unit | ACTIVA_IMPORTACION read as kWh per hour (= average kW); rows are hourly (8,784 per supply point) despite the file name | A | Under the other reading (x4) most supply points would exceed their contract, which EMT's own tender does not report | open |
| AS-008 | simultaneity_factor_evidence | 0.58 = 15.0 MW contracted for e-bus charging / (260 points x 100 kW) at Carabanchel in 2024; 0.47 with the 320-point end state; suggested range 0.45-0.60 | D | Sweep 0.45, 0.58, 0.70, 1.00 | open |
| AS-009 | charging_shape_evidence | Carabanchel e-bus supply, hourly means Aug 2023-Jul 2024: 70 % of energy falls in 23:00-06:00; mean in window 2.87 MW, highest mean hour 4.21 MW (01:00), highest single hour 7.26 MW | D | Compare the simulated depot curve with this shape | open |
| AS-010 | chargers_carabanchel | 320 (230 pantograph + 90 plug); alternative count 329 (234 + 95) | D | Use 260, 320, 329, 347 (with the 27 budgeted for 2026) | open |
| AS-011 | chargers_fuencarral_plug_residual | about 40 plug points (160 EMT total - 90 - 20 - 10); range 35-40; total about 60 with the 20 pantographs | D with A (per… | Use 20 and 60 | open |
| AS-012 | emt_charge_point_total_conflict | 410 points (250 pantograph + 160 plug) on 16 Dec 2025 vs 313 points (250 pantograph) on 29 Mar 2026 | V (both state… | Use pantograph counts as firm, plug counts as a range | open |
| AS-013 | la_elipa_status | No buses since 7 Mar 2022; 315 buses and 36 day lines operate from Fuencarral; reopening about mid-2029 as a 318-bus all-electric depot | V (closure, c… | Run the allocation with four active depots plus La Elipa from 2029, and with five | team-decided |
| AS-014 | fuencarral_closure_year | Not published. Assumed in service until Las Tablas opens | A | Close Fuencarral in 2030 or 2032 in the what-if | open |
| AS-015 | las_tablas_opening_year | Not published. Low 2030, base 2031, high 2032: design until about spring 2027, then works tender and a build of at least 32 months by analogy with La Elipa | A | 2030, 2031, 2032 | open |
| AS-016 | las_tablas_capacity | 620 buses (latest official note); 650 and 680 in earlier documents | V | 620-680 | tested-holds |
| AS-017 | emt_depot_code_decode | linesemt.csv column depo: 62825 Fuencarral, 62835 Carabanchel, 62845 La Elipa, 62865 Entrevias, 62875 Sanchinarro | D | Anchors: line 34 = Carabanchel (press); N6, N7, N8, N9, N25 and SE718 moved 62845 -> 62865 as the La Elipa closure note describes; Wikipedia agrees on 205 of 205 lines | open |
| AS-018 | electric_buses_based_proxy | Peak buses on fully electric lines, 31 Dec 2025: Carabanchel 325 (36 lines), Fuencarral 73 (7), Sanchinarro 11 (2), Entrevias 0 (+8 on the hydrogen line); total 409 of 456 e-buses | P | Add 10 % spares | open |
| AS-019 | nearest_node_spare_capacity | See grid_nodes.csv; published values are indicative and non-binding | P | Use the serving distributor's nearest substation, medium-voltage busbars only | open |
| AS-020 | depot_capacity_proxy | No design capacity published for Carabanchel, Fuencarral, Entrevias; Sanchinarro 'more than 400' (secondary); La Elipa 318 and Las Tablas 620 (planned) | P / V | Scale the 2021 weights by +/-10 % | open |
| AS-021 | depot_charging_need_managed_mw | Carabanchel 15.3; Fuencarral 16.2 (26.7 with La Elipa fleet); La Elipa 10.5; Entrevias 13.3; Sanchinarro 14.6; Las Tablas 620 buses 20.7. Method: weekday network km 338,946 x 1.30 kWh/km / 0.9 / 7 h = 69.9 MW, split by 2021 bus c… | D with A (km… | Articulated share raises need (1.85 vs 1.30 kWh/km); compare with M20 output | open |
| AS-022 | connection_mw_hypothesis_low_base_high | Carabanchel 15.0/17.3/20.0; Fuencarral 7.3/7.75/10.3; La Elipa 0 until 2030/20 from mid-2029/20; Entrevias 2.2/2.65/10.2; Sanchinarro 3.2/8.0 from 2027/13.0 | V (base value… | Run readiness at low, base and high | open |
| AS-023 | contracted_power_is_working_limit | EMT shares contracted power per tariff period among buses charging at once | V (EMT enerTI… | Use the high bound as the physical ceiling | open |
| AS-024 | cng_co2_factor | 2.787 kg CO2e per kg CNG (alt. 2.719 CO2 only; 2.800 for 2024) | V | Swap in the CO2-only factor (-2.4%) and the 2024 factor (+0.5%). | tested-holds |
| AS-025 | electricity_co2_factor_2025 | 0.108393 t CO2e per MWh, national (alt. peninsular 0.086110) | V | Use the peninsular factor (-20.6%) as supplementary. | tested-holds |
| AS-026 | baseline_fleet_2025-12-31 | 2210 buses: 452 electric, 10 hydrogen, 1748 CNG (alternatives 2,150 / 2,215 / 2,239) | D | Run the ledger from 2,150 and from 2,239 and report the change in capex and CO2. | tested-holds |
| AS-027 | fleet_total_reconciliation | 2,210 = register on 31 Dec 2025 (equals the Carta de Servicios leaflet); 2,150 = register from 7 Mar 2026, after 60 CNG buses left in Jan-Mar 2026; 2,215 = register in mid 2025 | D | Recount the register on each date (pipeline/research/fleet_register_snapshots.csv). | open |
| AS-028 | accounts_fleet_definition | 2,239 (456 electric, 10 hydrogen, 1,773 CNG) in the accounts note = buses owned, including units delivered but not yet in service or withdrawn but not yet written off | A | None possible with public data. Run the ledger from 2,239 as a supplementary case. | open |
| AS-029 | ze_stock_2020-12-31 | 81 (five plug-in CNG hybrids coded EL included) or 76 (excluded); pace 76.2 or 77.2 buses per year | D | Report both paces; difference is 1 bus per year. | open |
| AS-030 | articulated_lines | 27 and 34 evidenced; 70 proxy (Wikipedia infobox only); all other lines Standard unless the demand fallback says otherwise | P | Run line 70 as Standard and as Articulated; check the articulated count against 84-85 buses in the fleet. | open |
| AS-031 | fully_ze_lines_2025 | 46 lines (45 battery-electric, line 145 hydrogen) taken from EMT's own statements; assumed to mean every scheduled bus | A | Compare peak buses on the 46 lines (417) with the ZE stock (462): ratio 1.11. | open |
| AS-032 | s0_deliveries_2026_2027 | +70 in 2026 and +65 in 2027 (EMT budgets; 120 of the 135 are contracted). The tender fixes 50 standard buses in 2026 and 40 in 2027, plus 30 articulated from end 2026 to mid January 2027. Low case: +30 / +105, since the first bus… | A | Shift 40 buses from 2026 to 2027; total to end 2027 unchanged at 597. | open |
| AS-033 | s0_pace_2028_2035 | 76 zero-emission buses per year (unadjusted 2021-2025 pace). Range 67 (2026-2027 budget pace) to 100 (EMT's own planning table) | A | Run 67, 76 and 100 per year; report ZE share in 2030 and 2035 for each. | open |
| AS-034 | cng_retirement_age | 13 to 15 years. CNG buses that left the register in 2022-2026: median age 12.5 years (n = 388); the 61 that left in 2026: median 14.9 | D | Run 13 and 15 years. At 13 years the last CNG bus (entered 2023) leaves in 2036; at 15 years in 2038. | open |
| AS-035 | buses_per_charging_point | EMT had 313 charging points for 452 electric buses in March 2026: 1.44 buses per point. The brief fixes one 100 kW position per active electric bus | V | Supplementary: cost chargers at 1.44 buses per point. | open |
| AS-036 | hydrogen_upstream_emissions | Zero. The 10 hydrogen buses count as zero tailpipe; hydrogen production emissions are left out of the mandatory outputs | A | Supplementary only: electrolysis electricity x the 2025 grid factor, applied to both scenarios. Needs a sourced kWh per kg H2. | open |
| AS-037 | hydrogen_fleet_constant | 10 hydrogen buses in every year of both scenarios | A | Add 10 hydrogen buses in 2028 as supplementary and price them at 640,000 each. | open |
| AS-038 | s0_no_cng_purchases | S0 buys no CNG buses; CNG bus price (291,346 EUR, 2021) is recorded but unused | A | If the fleet is held constant and S0 retires CNG faster than it adds ZE buses, the gap needs a stated rule. | open |
| AS-039 | depot_electrification_unit_cost | 110,000 EUR per charging position, all-in including grid connection (Sanchinarro 2026). Range 96,000 (Carabanchel 2024) to 152,000 (Sanchinarro tender estimate). High outlier: 353,000 (Carabanchel, 27 positions for articulated bu… | P | Run 96,000 and 152,000; show the split 26,500 hardware / 57,000 works / remainder grid as indicative only. | open |
| AS-040 | grid_connection_cost_per_mw | 150,000 EUR per MW (German reference) if grid is costed separately; EMT-specific value not_found | P | Do not add it on top of the all-in 110,000 per position (double count). Test 0 and 300,000 per MW. | open |
| AS-041 | prices_not_deflated | Historic prices (2016-2024) are shown in the euros of their year; not converted to constant 2025 euros | A | Apply a price index if any pre-2025 price enters File 4; the fixed bus prices need no adjustment. | open |
| AS-042 | la_elipa_opening_year | 2029 at the earliest (award 30 Sep 2026 + 32 months) | D | Test 2030 opening. | open |
| AS-043 | peer_reference_date | Tuesday 2026-11-17 and Wednesday 2026-11-18 for all four cities | D | Compare with 24 and 25 Nov: trip counts are identical or within 1.3% in every feed. | team-decided |
| AS-044 | paris_perimeter_reading | B: RATP itself plus the two RATP Cap lots on 2025-12-31 (303 routes in feed). A: RATP itself only (254 routes) | A | Run both; report A as the strict legal-entity reading. | team-decided |
| AS-045 | paris_line_list_source | route_id list from the IDFM feed archived on 2025-12-31 (309 routes; 6 no longer in the current feed) | D | Check the 6 dropped routes (V4, V6, 291, 564, ROISSYBUS, BUS T1) against service notices. | open |
| AS-046 | paris_fleet_total | 4,700 (range 4,000 to 5,500) | P | Recompute ze_share with 4,120 (reading A, minus about 580 RATP Cap buses) and with 5,000. | open |
| AS-047 | paris_ze_fleet | 1,100 (rounded, 'environ') | P | Use 1,000 (February 2025) as lower bound. | open |
| AS-048 | helsinki_fleet_total | 1,304 (range 1,154 to 1,304) | P | Recompute ze_share with 1,154 (gives 52.0%) and 1,170 (weekday peak need). | open |
| AS-049 | helsinki_ze_fleet_stock_date | 600 read as the December 2025 stock | A | Use 650 as upper bound. | open |
| AS-050 | berlin_fleet_excludes_subcontractors | 1,532 BVG-owned buses; subcontractor buses (about 8% of service) not added | A | Add 106 diesel buses (size of the 2030 retender) as a proxy: ze_share 16.9%. | open |
| AS-051 | brussels_fleet_includes_taxibus | 862 including 12 TaxiBus; 850 without | A | Use 850. | open |
| AS-052 | ze_target_year_rule | Helsinki 2035, Brussels 2035, Berlin empty, Paris empty | A | Alternative for Berlin: 2030 (Mobility Act) or 2035 (BVG). Report the choice in the annex. | tested-holds |
| AS-053 | charging_model_rule | Helsinki Depot, Berlin Depot, Brussels Mixed, Paris Depot | A | Alternative labels: Helsinki Mixed, Berlin Mixed from 2026-27. | open |
| AS-054 | peer_grid_factor_source | EEA indicator, 2025 estimates: FI 24, DE 291, BE 160, FR 35 g CO2e/kWh | V | Use EEA 2024 final values (27, 291, 155, 36) or Ember 2025 (58.8, 334.1, 151.3, 41.2). | tested-holds |
| AS-055 | peer_km_method | trip count x shape length; haversine where the feed has no shape_dist_traveled (Berlin, Paris) | A | Helsinki and Brussels: haversine against the feed's own distance differs by 0.2 to 0.4%. Compare with stop-to-stop distance in NB3. | open |
| AS-056 | peer_line_count_rule | one line = one route_id with at least one trip on the day (Helsinki 390, Berlin 215, Brussels 52 or 53, Paris 302 or 303 B, 253 or 254 A) | A | Count Helsinki lines after removing the letter suffix and report both. | open |
| AS-057 | helsinki_bus_route_types | route_type 701, 702 and 704 are all HSL buses (range 700 to 799) | A | List the 14 routes of type 702 and 45 of type 704 and confirm they are bus lines. | tested-holds |
| AS-058 | reference_date_timetable | 2026-11-18 (Wednesday) | D | Not needed: every regular Tuesday or Wednesday in the feed has the same timetable (38,396 trips, 338,946.3 km). | tested-holds |
| AS-059 | supply_proxy_date | 2026-09-30 (Wednesday) stands for 2026-11-18; becomes 2026-10-21 if the October file is published before the freeze | P | Recompute with 29 Sep 2026 and with the median of the six regular late-September days: lines over 300 km per bus are 6, 7 and 8. 2025 check: late September vs mid Novemb… | tested-holds |
| AS-060 | no_disruption_on_reference_date | none known for 18 Nov 2026 as of 14 Nov 2026, 20:32 Madrid time | A | Re-open the status page after 18 Nov. If a strike is called, move to Wed 25 Nov 2026 (same timetable, same km). | open |
| AS-061 | peak_buses_SE730_SE766 | 1 bus each | D | Not needed: 94 km a day together, far below the range limit. | tested-holds |
| AS-062 | file2_row_count | 234 lines (232 with supply record + 2 proxied) | D | Not applicable. | tested-holds |
| AS-063 | frozen_feed_snapshot | transitemt.zip downloaded 2026-11-14T17:37:20Z, validity 2026-11-14 to 2027-12-31 | D | Compare any new download with the frozen copy on Wednesday trips and km. | open |
| AS-064 | gtfs_frequencies_ignored | each trip in trips.txt counted once; frequencies.txt not expanded | D | Count check: 38,392 distinct line-direction-shape-departure combinations for 38,396 trips. | tested-holds |
| AS-065 | shape_distance_unit | shape_dist_traveled is in metres; trip km = last value of its shape / 1000 | D | Geodesic length of the shapes gives 339,053 km against 338,946 km (+0.03 %). | tested-holds |
| AS-066 | emt_calendar_code_meaning | LA working day, SA Saturday, FE holiday; NA Christmas, SS Easter week, HU strike, EV event, PU bridge day; season IV = winter timetable | A | The recommendation holds with only LA/SA/FE, which the supply file documents: 18 Nov and 30 Sep are LA. | open |
| AS-067 | emt_calendar_flag_BBB | days flagged BBB in the Clima column treated as not regular | A | No effect on the recommendation: 18 Nov, 30 Sep and 21 Oct are not flagged. | open |
| AS-068 | school_calendar_scope | public non-university calendar of the Comunidad de Madrid 2026/27 stands for school travel | A | Not needed: both dates are inside term. Note: primary schools may teach mornings only until 30 Sep. | open |
| AS-069 | day_after_holiday_excluded | Wed 9 Dec 2026 not used (follows the 7-8 Dec holidays) | A | No effect: not the recommended date. | open |
| AS-070 | electricity_factor_2025 | 0.1084 tCO2eq/MWh = 108.4 g/kWh; national, generation-based, direct emissions, CO2 and N2O | V | Peninsular factor 0.0861 (-20.6 %) as labelled sensitivity. The API value moved -0.028 % since the team notebook ran. | tested-holds |
| AS-071 | electricity_factor_scope_national | an API request without geographic filter is read as national | D | Compare with the peninsular request (258.2 TWh against 272.4 TWh). | tested-holds |
| AS-072 | ridership_counts_boardings | TotalViajeros = passengers boarding that line in that hour; a transfer is counted on each line | P | Rank lines with and without the temporary lines; check 2025 against Jan-Sep 2026. | open |
| AS-073 | ridership_M_bands | bands M00-M07 are the hours after midnight of the same service day | D | Not needed. | open |
| AS-074 | fleet_active_rule | active on 31 Dec 2025 if dateIni <= 2025-12-31 <= dateEnd, counted by vehicleId: 2,210 | D | Not needed: equals EMT's published 2210 buses. | tested-holds |
| AS-075 | depot_code_in_lines_file | depo codes 62825, 62835, 62845, 62865, 62875 read as the five depots; code-to-name match not established | P | Compare with the capacity-capped allocation. 12 reference-day lines changed code over time; most rows date from 2017-2018. | open |
| AS-076 | temporary_lines_group_171 | SE730, SE766, SE3, SC1, SC2, S10, SE2 read as temporary services: 5,533 km and 51 peak buses, plus 2 proxied | P | Run totals with and without them: -1.6 % km, -2.6 % peak buses. | open |
| AS-077 | supply_is_observed_service | NumCCReal counts buses actually in service per hour, not the plan | V | One bus more or fewer on every line: lines over 300 km per bus range from 2 to 28. | open |
| AS-078 | annualisation_overstates_km | reference day x 365 = 123.7 million km; EMT published 101.9 million km for 2025 | D | Supplementary day mix: a winter week from the feed gives about 110 million km a year. | open |
| AS-079 | supply_date_for_peak_buses | Wed 30 Sep 2026 stands in for Wed 18 Nov 2026 | P | research/reference_day.md: 2025 Sep vs Nov sum of line peaks +0.07%; lines over 300 km: 6 (30 Sep) / 7 (29 Sep) / 8 (median late Sep); notebook rule check PASS | tested-holds |
| AS-080 | peak_buses_no_supply_record | SE730 = 1, SE766 = 1 (timetable peak from GTFS blocks) | P | Same value as their own published maximum in the 2025-26 supply data (1 bus each; research/reference_day.md) | tested-holds |
| AS-081 | ridership_date | daily_passengers from Wed 30 Sep 2026 (same date as supply) | P | Coverage 232 of 234 lines; SE730 and SE766 left empty | tested-holds |
| AS-082 | articulated_evidence_selection | Evidence rows used: lines 34, 27, 70. Not used: A (mixed since Sep 2026), N18/N19/N21 (part-time nights), 19 (1990s), Metro L6 replacement (temporary), fleet-level row | A | Articulated lines: 5 of 234; none above range on average or block view; NB2 should sweep all-Standard and evidenced-only | open |
| AS-083 | line_70_articulated | Articulated on a Wikipedia infobox fleet field only | P | Line 70 at 1.30 kWh/km would be Depot either way (161.9 km per bus) | open |
| AS-084 | articulated_in_service_cap | floor(85 articulated buses x 2,000 line peak buses / 2,210 fleet) = 76 | A | Without the reserve the cap is 85 and line 113 (11 peak buses) would also qualify | open |
| AS-085 | articulated_demand_proxy_lines | 136 and 141 (5 peak buses each), ranked by passengers per peak bus among day lines; 113 (rank 2, 11 buses) skipped because it exceeds the remainder of 10 | P | Implied articulated peak 76 <= stock 85 PASS; both lines Depot under either bus size | open |
| AS-086 | ze_lines_standard | Lines fully zero-emission at baseline are Standard | D | none needed | tested-holds |
| AS-087 | opportunity_rule | Opportunity if daily battery shortfall per bus / terminal arrivals per bus needs <= 5 min of charging at 360 kW x 0.90; else Not_feasible | A | All 6 Opportunity at 360 or 600 kW for 3-8 min; at 150 kW and 3 min, 4 of 6; brief extremes: 6 Opportunity or 6 Not_feasible | team-decided |
| AS-088 | opportunity_charger_power | 360 kW (unit power EMT bought for Carabanchel depot in 2024; terminal use is our assumption) | A | Sweep 150 / 360 / 600 kW printed | open |
| AS-089 | terminal_recovery_time_usable | Recovery time sits inside GTFS trip times (median gap between trips of a block 13 s; 1 of 36,290 gaps is 5-60 min); top-ups of 0.1-1.9 min per arrival at 360 kW are assumed to fit in it | A | Lines 200 and 203 need 1.6 and 1.9 min per arrival at 360 kW; the other 4 need 0.3 min or less | open |
| AS-090 | duty_definition | Vehicle duty = GTFS block_id; duty km = passenger-service km only (no depot runs) | A | 2,106 blocks vs 1,998 official peak buses; NB2 must add terminal-to-depot km | open |
| AS-091 | span_proxy_speed | First-to-last-trip span x line commercial speed (daily_km / in-service bus-hours) | A | 29 lines over range under this view vs 26 (max duty), 29 (off-peak buses), 6 (average) | open |
| AS-092 | plug_in_hybrids_not_ze | 5 vehicle ids coded both EL and GN in 2012-2023 counted as other, not zero-emission | D | Both printed in NB1; research/s0_pace_options.csv used 76 | team-decided |
| AS-093 | fleet_age_definition | Age = years from first register entry of the same vehicleId + make + model to 31 Dec 2025 | D | Reused fleet numbers for a different bus are kept apart by make and model | open |
| AS-094 | temporary_line_type | line_type = temporary for EMT line group grpLin 171 (SE730, SE766, SE3, SC1, SC2, S10, SE2) | P | 7 lines; 5,533 km/day (research/data_profile.md) | open |
| AS-095 | cng_factor_choice | 2.787 kg CO2e per kg CNG (tank-to-wheel CO2e) rather than 2.719 kg CO2 only | V | CO2-only factor lowers CNG emissions by 2.4% | tested-holds |
| AS-096 | annualisation_x365 | Reference weekday x 365 (mandatory) gives 123.7 M km vs 101.9 M km published (ratio 1.214) | V | Feed day mix (one week x 365/7) gives 110.4 M km (ratio 1.083); supplementary only | tested-holds |
| AS-097 | file3_depot_set | Five depots as the brief lists them, La Elipa included although closed since 7 Mar 2022 (fleet at Fuencarral) | A | Four active depots (NB2 section 7.1): Fuencarral 779 buses, 27.5 MW managed vs 7.75 MW = 3.6x, Critical; La Elipa back from 2029 | team-decided |
| AS-098 | la_elipa_connection_mw | 20 MW planned substation (works awarded 30 Sep 2026) used as connection_mw_estimate and tagged Estimated (planned connection); today only 0.044 MW provisional | A | Low case 0 MW until 2030 -> Critical; Estimated tag is the alternative wording | team-decided |
| AS-099 | connection_main_basis | Contracted access power in tariff period P6 (00-08 h) summed over supply points in use (tender 24/141/2 annex Feb 2025); Evidenced | V (values); A… | 23-24 h period (P2-P5 min): Carabanchel 15.9, Fuencarral 3.91, Entrevias 1.18, Sanchinarro 2.25 MW; no label changes | tested-holds |
| AS-100 | detour_factor | 1.30 road km per straight-line km (tested 1.2 and 1.4) | A | 1.2: 20,704 empty km/day; 1.4: 24,155; 0 lines change depot | tested-holds |
| AS-101 | line_empty_running_model | Per bus per day one pull-out and one pull-in; average of the two terminals: (dist(A)+dist(B)) x detour | A | Duty-level check uses each duty's real first and last stop (NB2 section 3) | tested-holds |
| AS-102 | cap_tolerance | Depot cap = 2021 bus share x 2000 line peak buses x 1.10 | A | 5%: 12 lines move, 22,562 km/day; 20%: 16 lines move, 22,194 km/day; no cap: 56 lines / 518 buses move, 21,500 km/day | tested-holds |
| AS-103 | cap_shares_2021 | 2021 bus counts Carabanchel 458, Fuencarral 486, La Elipa 314, Entrevias 399, Sanchinarro 438 (brief section 4.2, EMT Resumen Ejecutivo 2021) | V | Compared with allocation shares: mean gap 2.4 pp (main) vs 9.8 pp (nearest) | tested-holds |
| AS-104 | duty_depot_runs | Each duty adds dist(depot to first stop) + dist(last stop to depot) x 1.30 at its line's main depot | D | Duties over range 74 -> 95 (main) / 94 (nearest); lines with a duty over range 26 -> 31 / 30; 95.5% of duties fit | tested-holds |
| AS-105 | simultaneity_factor | 0.58 (Carabanchel 15.0 MW / 260 points x 100 kW; range 0.45-0.60) | D | Charger hypothesis changes no label vs main | tested-holds |
| AS-106 | fuencarral_chargers | 60 = 20 reported pantograph points + about 40 plug points (residual of EMT's 160 network plug total) | P | With 20 only: 1.16 MW; Critical either way | tested-holds |
| AS-107 | gridnode_alternative_rule | Contract + largest spare transformer at the nearest substation of the depot's serving distributor (grid_nodes.csv; indicative and non-binding) | P | Entrevias +7.59 MW (BARRIO DE LA PAZ 45 kV) -> Upgrade; Carabanchel +4.82, Fuencarral +2.52, La Elipa and Sanchinarro +0 | tested-holds |
| AS-108 | connection_low_high_2030 | Low/high/announced-2030 per depot from research AS-022 (e.g. Sanchinarro 3.2 / 13.0 / 8.0 MW) | V (base) / A… | Low: Carabanchel Upgrade, La Elipa Critical; high: Entrevias Upgrade, Sanchinarro Ready; announced 2030: no change (Sanchinarro 12.7/8.0 = 1.59x Critical) | tested-holds |
| AS-109 | reserve_spread_rule | Reserve 210 buses (2210 fleet - 2000 line peaks, 10.5% of peak) spread over depots in proportion to buses_assigned; never added to buses_assigned | A | Physical estimate minus 2021 count: Carabanchel +35, Fuencarral +78, La Elipa +49, Entrevias +63, Sanchinarro -110 | open |
| AS-110 | opportunity_labels_kept | Gate B's Opportunity label kept for lines 88, 112, 164, 179, 200, 203 (360 kW terminal top-up is not a brief value) | A | Adjusted case moves 3.33 MWh/night (0.74%) to termini, no label changes; if Not_feasible: File 3 unchanged, 6 lines / 30 buses (1.5%) without a brief-bus solution | team-decided |
| AS-111 | usable_battery_opportunity_case | Depot delivers at most one full battery per bus: range x kWh/km = 390 kWh standard / 444 kWh articulated | D | None needed (brief parameters) | tested-holds |
| AS-112 | night_lines_in_window | Night-line buses (92 peak buses) run inside 23:00-06:00 yet are counted in night energy, as the brief's formula requires | A | Count shown per depot in NB2 section 5; M20 day simulation to treat | open |
| AS-113 | las_tablas_opening_year | Base 2031; sensitivity 2030 and 2032 (no opening date published; derived from 12-month design contract and La Elipa's 32-month works) | A | Three opening cases in las_tablas_whatif.csv | open |
| AS-114 | las_tablas_active_cap | 561 active buses = floor(620 physical x 2000 / 2210) | A | Not binding in either variant (9 and 314 buses assigned) | tested-holds |
| AS-115 | las_tablas_location | Approximate point 40.5160, -3.6740 (about 500 m) | P | Not tested; 500 m is small against the 10 km average depot run | open |
| AS-116 | las_tablas_connection_mw | not_found (substation and HV line in the design contract; no MW published) | not_found | Readiness left not_assessed; need shown (11.9 MW managed in variant b) | open |
| AS-117 | fleet_total 2026-2035 | 2,210 constant (D baseline); no fleet-size plan found | A | Reserve sweep: fleet 2,100-2,400 gives S1 capex 1,197-1,405 M EUR | team-decided |
| AS-118 | buses per peak bus | 1.105 (2,210 / 2,000); sweep 1.05-1.20 | D | Reserve sweep and MC uniform(1.05, 1.15) | tested-holds |
| AS-119 | service life of CNG and BEV buses | 15 years; sweep 12 and 18 | A | Premium -3.5 EUR/t (12 y), 715 (15 y), 1,275 (18 y): conclusion flips | tested-fails |
| AS-120 | Critical depots reinforced and usable from | 2028; sweep 2029, 2030 | A | 2029: S1 profile 51/69/50/788/790 and 87 kt less CO2 avoided | open |
| AS-121 | Sanchinarro connection from 2027 | 8 MW main (plus 5 MW backup not counted) | V | High case counts 13 MW: Sanchinarro Ready | tested-holds |
| AS-122 | La Elipa usable from | 2029 (award 30 Sep 2026 + 32 months); 0.04 MW before | D | Four-depot sweep (never reopens); MC uniform(0, 20) MW | tested-holds |
| AS-123 | depot order rule | sort by year the depot can be Ready, then enabling cost per bus | A | depot_static (File 3 label only) and city-wide ranking compared: 756 and 745 kt vs 843 kt | team-decided |
| AS-124 | year assignment | contiguous rank blocks; least sum of squared gaps to 1/5 of buses per year, subject to depot headroom | A | Profile shown for every sweep | open |
| AS-125 | S0 2026 and 2027 deliveries | 70 and 65 zero-emission buses | V | Unadjusted 77.2 a year printed beside it | tested-holds |
| AS-126 | S0 pace 2028-2035 | 77.2 a year (2021-2025 pace), integer by cumulative rounding | A | Unadjusted path printed (2030: 38.4% vs 37.5%) | tested-holds |
| AS-127 | S0 renewal floor | buy at least as many electric buses as CNG buses reaching 15 years | A | Without floor: 55.8% in 2035 | team-decided |
| AS-128 | no CNG bus bought in S0 | 0 | V | - | tested-holds |
| AS-129 | hydrogen fleet | 10 retained to 2035, none added | V | - | open |
| AS-130 | S0 2026-2027 size split | 2026: 50 standard + 20 articulated; 2027: 55 + 10 | D | - | open |
| AS-131 | S0 line states | same rank order; a line converts once cumulative electric stock covers its peak x 1.105 | A | Fleet-share split compared: CO2 within +1.6% to -7.0% | tested-holds |
| AS-132 | electric buses replaced at 15 years | like for like, priced as standard (17, 19, 32 buses in 2033-2035) | A | - | open |
| AS-133 | charger cost per position | 38,983 EUR; sweep 26,333 and 83,324 | D | S1 capex 1,251-1,351 M EUR | tested-holds |
| AS-134 | depot works per position | 56,780 EUR at Upgrade/Critical depots only; high 112,636 | D | MC triangular(56,780, 56,780, 112,636) | tested-holds |
| AS-135 | grid reinforcement per MW | 150,000 EUR (cross-check 128,031 from EMT contracts); low 58,537, high 300,000 (A) | P | MC triangular(58,537, 150,000, 300,000) | tested-holds |
| AS-136 | timing of works and grid capex | booked the year before the converting line needs it (2026 at the earliest) | A | - | open |
| AS-137 | cost basis | all unit costs used as constant 2025 euros without escalation; VAT not stated in some sources | A | - | open |
| AS-138 | CNG residual value | straight line over 15 years at 291,346 EUR (2021 award, 2021 euros) | D | - | tested-holds |
| AS-139 | committed projects outside capex_meur | La Elipa 112.1 M, Sanchinarro 12.6 M, Carabanchel articulated points 9.5 M | A | - | team-decided |
| AS-140 | terminal chargers for the six Opportunity lines | not costed (no sourced unit cost) | A | - | open |
| AS-141 | hydrogen production emissions | not added (zero tailpipe, as the brief requires); same in both scenarios | V | - | tested-holds |
| AS-142 | MC distributions | connection uniform(low, high); nearest rule p=0.2; lines 27/70/136/141 articulated p=0.5; kWh/km x tri(0.9,1.0,1.2); reserve uniform(1.05,1.15) | A | 1,000 draws, seed 20261115, plan fixed | open |
| AS-143 | delivery capacity for the earliest credible year | 382 buses a year from 2028 (EMT's best year in the register, 2018) | D | 300/yr: 2033; 250/yr: 2034 | open |
| AS-144 | peer_reference_date | Wednesday 2026-11-18 for all five cities | D | Tue 17 Nov gives identical trips in Helsinki and within 0.2% elsewhere (peer_feed_stats.csv; NB3 week table). | open |
| AS-145 | paris_perimeter_reading_file1 | Reading B (RATP + RATP Cap lots Bord de Marne and Boucles Nord de Seine on 2025-12-31): 303 lines, 523,071 km | A | Reading A (RATP itself): 254 lines, 449,719 km (-14.0%). Biases: B adds RATP Group subsidiary lines (up); Keolis lot moved 1 Nov 2025 excluded (down); 6 listed routes go… | team-decided |
| AS-146 | peer_line_count_rule | one line = one distinct route_short_name with >=1 trip on the date | A | Helsinki: 390 (rule) vs 260 after merging letter suffixes vs HSL 'Bus routes 268'. | tested-holds |
| AS-147 | peer_trip_km_without_stop_distance | Where stop_times has no shape_dist_traveled (Berlin, Brussels, Paris), each trip is valued at its full shape length (feed shape distance if within 10% of geometry, else haversine) | A | Same method on Madrid and Helsinki stop distances: shape vs feed distance differ 0.04-0.25% (median). Stop-to-stop chord is 8-15% shorter (lower bound). | open |
| AS-148 | duplicate_trip_rule | Trips with same route, direction, end stops, start/end time and stop count counted once | A | Dropped: Paris 3 (B) / 3 (A); all other cities 0. | open |
| AS-149 | frequencies_not_expanded | frequencies.txt rows are not expanded (trips are already listed one by one) | A | Berlin has no frequency rows; peers otherwise lack the file. | tested-holds |
| AS-150 | madrid_ze_target_year | 2030 | V | 2033 if the team reads the older statement as the commitment. | team-decided |
| AS-151 | madrid_charging_model | Depot | D | None found that would make it Mixed. | open |
| AS-152 | annual_km_validation_method | Feed annualised as (a) reference day x365 and (b) week Mon 16-Sun 22 Nov 2026 x365/7, compared with published annual bus km | A | Week-mix ratios: Helsinki 1.028, Madrid 1.083, Brussels 1.092, Berlin 1.096; x365 ratios 1.14-1.21. | tested-holds |
| AS-153 | bvg_nutzwagenkm_comparability | BVG 'Nutzwagenkilometer 89.7 M' compared with feed km for agency 796 | A | Removing 8% from the week-mix estimate gives ratio about 1.01. | open |
| AS-154 | km_per_bus_fleet_denominator | km per bus per day and kWh per bus per day use total fleet (reserve included) | A | Using Madrid sum of peak buses instead of fleet would raise Madrid's figure; duty-level test is NB1's job. | open |
| AS-155 | paris_validation_not_found | No published annual bus km for the former RATP network | P | None. | open |
| AS-156 | usable_battery_kwh | 390 Standard (300 km x 1.30), 444 Articulated (240 km x 1.85) | D | Short-duty count equals NB2 duties_deadhead over-range count (95 with depot runs; 74 service only): PASS in NB4 | tested-holds |
| AS-157 | depot_run_speed_kmh | 20 | A | Not swept; changes return times by minutes only (mean depot run 10.1 km) | open |
| AS-158 | depot_runs_in_battery_drain | pull-out and pull-in km from NB2 duties_deadhead.csv at the line's fixed kWh/km | D | Reported both with and without depot runs (93 vs 72 short duties in S1 2030) | tested-holds |
| AS-159 | charge_cap_usable_battery | a bus recharges what it used up to its usable battery; the shortfall is not charged at night | A | Gap decomposition printed: service + depot runs - shortfall - outside window = window energy (PASS) | open |
| AS-160 | night_buses_outside_window | 85 duties (night lines N1-N32 and NC1-NC2) return after 06:00 and are charged outside the window | A | Energy reported per depot in sim_summary.outside_window_mwh | open |
| AS-161 | window_end_0600_for_all | managed charging may run until 06:00 for every bus even if its next pull-out is earlier | A | Sensitivity with each bus's own pull-out as deadline: managed peak unchanged at all five depots in S1 2030; unmet 0.10 MWh more at Fuencarral | open |
| AS-162 | unmanaged_power_grid_side | each bus draws 100 kW at the grid (charger nameplate) and the battery receives 90 kW | A | None; matches the File 3 definition | tested-holds |
| AS-163 | managed_rule | flattest depot load that still delivers all remaining energy by 06:00, shared across present buses, 100 kW cap per bus, 15-minute steps, arrival rounded up to the next step | A | Validation: simulated managed peak within -4.7% to +3.9% of File 3 when every line is electric | tested-holds |
| AS-164 | one_bus_per_duty | each timetable block (duty) is one bus; 2106 duties against 2000 File 2 peak buses | D | Simulated unmanaged peak is 12-22% below File 3 because returns are staggered | open |
| AS-165 | line_state_from_nb2 | a duty is electric when its line is BEV in line_year_state.csv for that scenario and year; hydrogen line 145 is never charged | D | S1 2030 gap at Entrevias equals minus the hydrogen line energy (2.727 MWh): PASS | tested-holds |
| AS-166 | connection_committed_timeline | Sanchinarro 8 MW from 2027; La Elipa 0.04 MW until 2029, then 20 MW; others as File 3 | V/D | Reported beside the File 3 connection (sim_summary.connection_mw_committed) | tested-holds |
| AS-167 | time_step_minutes | 15 | A | Not swept | open |

## Annex K. Views of the interactive visualisation

Four captures from `Madrid_Simulation.html`, taken with S1 and 2030 selected. Every figure shown is read from Files 1-4 or the day simulation.

![Map of the 234 lines at 08:30 with the year panel](img/k1_map.png)

*K1. City view. The 234 lines at 08:30 on the reference weekday, with buses moving and the five depots marked Ready (green) or Critical (red). The panel on the right reads the File 4 row for 2030, S1.*

![Depot cards comparing power needed with the connection](img/k2_depots.png)

*K2. Depot view (File 3). For each depot: the managed need, the all-at-once need and the connection estimate. Carabanchel and La Elipa are Ready; Fuencarral, Entrevías and Sanchinarro are Critical. La Elipa's 20 MW is planned, not in service.*
![Benchmark of Madrid against four European capitals](img/k3_benchmark.png)

*K3. Benchmark view (File 1). Zero-emission share of the fleet and the daily energy if every bus were electric. Hatched bars rest on a proxy value (Helsinki and Paris).*

![Scenario comparison S0 against S1](img/k4_scenarios.png)

*K4. Scenario view (File 4). Zero-emission share, yearly investment and cumulative CO2 avoided for S0 and S1, 2026-2035.*

## Annex L. Sources

Every link cited in File 1 or in the register, grouped by publisher. Access dates are in the register.

**2025.stib-activityreports.brussels**

- <https://2025.stib-activityreports.brussels/entreprise> (AS-052, AS-053, File 1, Brussels)
- <https://2025.stib-activityreports.brussels/img/STIB_statistic_report_en.pdf> (AS-051, File 1, Brussels)

**api-management-discovery-production.azure-api.net**

- <https://api-management-discovery-production.azure-api.net/api/gtfs/feed/stibmivb/static> (File 1, Brussels)

**apidatos.ree.es**

- <https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year> (AS-025, AS-070, AS-071)

**berlin.de**

- <https://www.berlin.de/sen/uvk/_assets/verkehr/verkehrspolitik/mobilitaetsgesetz/berliner-mobilitaetsgesetz-mit-begruendungen.pdf> (AS-052, File 1, Berlin)

**bocm.es**

- <https://www.bocm.es/boletin/CM_Orden_BOCM/2026/06/04/BOCM-20260604-13.PDF> (AS-068)

**bvg.de**

- <https://www.bvg.de/dam/jcr:b7825abf-7399-4ead-bdd1-5d315d94808a/BVG-in-Zahlen-2025.pdf> (AS-050, AS-153, File 1, Berlin)
- <https://www.bvg.de/de/unternehmen/medienportal/pressemitteilungen/2026-03-18-voll-auf-kurs-zur-elektromoilitaet> (File 1, Berlin)
- <https://www.bvg.de/de/unternehmen/medienportal/pressemitteilungen/20260511-pm-subunternehmen-e-busse> (AS-050)
- <https://www.bvg.de/de/unternehmen/nachhaltige-mobilitaet/flotte/e-mobilitaet> (AS-053, File 1, Berlin)

**casadomo.com**

- <https://casadomo.com/2011/06/09/centro-de-operaciones-de-emt> (AS-020)

**cnmc.es**

- <https://www.cnmc.es/prensa/mapas-capacidad-redes-electricas-20260415> (AS-019)

**contrataciondelestado.es**

- <https://contrataciondelestado.es/wps/poc?uri=deeplink:detalle_licitacion&idEvl=GwK8w6ZtYg7IGlsa0Wad%2Bw%3D%3D> (AS-003, AS-004, AS-006, AS-007, AS-008, AS-009 …)

**crtm.es**

- <https://www.crtm.es/comunicacion/actualidad-del-servicio/avisos/informacion-actualizada?lang=es> (AS-060)

**datos.emtmadrid.es**

- <https://datos.emtmadrid.es/api/3/action/package_show?id=historico-de-flota-de-autobuses> (AS-027, AS-029, AS-034)
- <https://datos.emtmadrid.es/dataset/071db69e-5e59-4ceb-a6da-92d895f56b62/resource/48d59bf3-93a8-48b7-96bd-cf78cc7c902b/download/vehicles.csv> (AS-118, AS-119, AS-126, AS-132, AS-143, File 1, Madrid)
- <https://datos.emtmadrid.es/dataset/calendario-de-operacion-de-lineas-de-autobuses-de-emtmadrid> (AS-066, AS-067)
- <https://datos.emtmadrid.es/dataset/demanda-diaria-viajeros-autobus> (AS-072, AS-073, AS-081, AS-085)
- <https://datos.emtmadrid.es/dataset/gtfs-de-emtmadrid> (AS-058, AS-062, AS-064, AS-065, AS-080, AS-089 …)
- <https://datos.emtmadrid.es/dataset/lineas-emt> (AS-017, AS-018, AS-021, AS-075, AS-076, AS-094)
- <https://datos.emtmadrid.es/dataset/oferta-de-autobuses-diaria> (AS-059, AS-061, AS-077, AS-079)
- <https://datos.emtmadrid.es/es/dataset/historico-de-flota-de-autobuses> (AS-074, AS-084, AS-092, AS-093)

**datos.madrid.es**

- <https://datos.madrid.es/dataset/300082-0-calendario_laboral> (AS-069)

**diario.madrid.es**

- <https://diario.madrid.es/blog/notas-de-prensa/aprobado-el-plan-que-permitira-la-construccion-del-nuevo-centro-de-operaciones-de-emt-madrid-nuevas-dotaciones-y-zonas-verdes-en-las-tablas/> (AS-002, AS-115)
- <https://diario.madrid.es/blog/notas-de-prensa/arranca-la-nueva-estacion-de-carga-electrica-de-emt-madrid-en-carabanchel-que-puede-abastecer-de-energia-a-118-autobuses-a-la-vez/> (AS-010, AS-087, AS-088, AS-133, AS-134, AS-137)
- <https://diario.madrid.es/blog/notas-de-prensa/el-ayuntamiento-pone-en-marcha-la-primera-hidrogenera-de-autobuses-de-europa-un-hito-en-la-descarbonizacion-del-transporte-publico/> (AS-036, AS-129)
- <https://diario.madrid.es/blog/notas-de-prensa/el-centro-de-operaciones-de-carabanchel-de-emt-madrid-un-referente-en-la-electrificacion-del-transporte-publico/> (AS-150, File 1, Madrid)
- <https://diario.madrid.es/blog/notas-de-prensa/el-presupuesto-de-emt-madrid-para-2026-rozara-los-900-millones-de-euros/> (AS-125)
- <https://diario.madrid.es/blog/notas-de-prensa/el-presupuesto-de-emt-madrid-para-2027-superara-los-930-millones-de-euros/> (AS-032, AS-125)
- <https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-adjudica-el-proyecto-para-construir-el-nuevo-centro-de-operaciones-de-las-tablas/> (AS-014, AS-015, AS-016, AS-113, AS-114, AS-116)
- <https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-adjudica-la-ejecucion-de-las-obras-del-nuevo-centro-de-operaciones-de-la-elipa/> (AS-013, AS-042, AS-098, AS-122, AS-139)
- <https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-alcanza-las-40-lineas-completamente-operadas-con-autobuses-cero-emisiones/> (AS-031, AS-086)
- <https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-aprueba-sus-cuentas-anuales-que-arrojan-resultado-positivo-en-2025/> (AS-028, AS-133)
- <https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-avanza-en-su-estrategia-de-electrificacion-con-la-nueva-carga-inteligente-para-autobuses/> (AS-106)
- <https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-instalara-114-pantografos-para-electrificar-el-centro-de-operaciones-de-sanchinarro/> (AS-005, AS-012, AS-035, AS-039, AS-108, AS-120 …)
- <https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-licita-el-suministro-de-120-nuevos-autobuses-electricos-para-2026-y-2027/> (AS-082, AS-130)
- <https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-pionera-en-extender-la-vida-util-de-las-baterias-de-sus-autobuses-electricos/> (AS-011)
- <https://diario.madrid.es/blog/notas-de-prensa/la-emt-incorpora-a-su-flota-100-limpia-los-ultimos-autobuses-propulsados-por-gas-natural-comprimido-que-tendra-la-ciudad/> (AS-038, AS-127, AS-128)
- <https://diario.madrid.es/blog/notas-de-prensa/la-emt-invierte-177-millones-en-la-compra-de-520-autobuses-de-gas-y-50-electricos/> (AS-041, AS-138)
- <https://diario.madrid.es/blog/notas-de-prensa/la-hidrogenera-de-la-emt-en-entrevias-estara-construida-a-finales-de-2023/> (AS-037)
- <https://diario.madrid.es/blog/notas-de-prensa/las-cocheras-de-la-emt-de-la-elipa-echan-el-cierre-para-resurgir-como-el-mayor-centro-de-operaciones-electrico-de-los-autobuses-madrilenos/> (AS-097)

**eea.europa.eu**

- <https://www.eea.europa.eu/en/analysis/indicators/greenhouse-gas-emission-intensity-of-1> (AS-054, File 1, Berlin, File 1, Brussels, File 1, Helsinki, File 1, Paris)
- <https://www.eea.europa.eu/en/analysis/indicators/greenhouse-gas-emission-intensity-of-1/greenhouse-gas-emission-intensity-of-electricity-generation/@@download/file> (File 1, Berlin, File 1, Brussels, File 1, Helsinki, File 1, Paris)

**emtmadrid.es**

- <https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Fondos-europeos/Fondos-FEDER/Proyecto-infraestructura-recarga-electrica.aspx> (AS-135)
- <https://www.emtmadrid.es/getattachment/176260da-71d6-42d2-ac3b-8fdccbf33556/3-Temario-examen-teorico-31-03-2025.aspx> (AS-001)

**enertic.org**

- <https://enertic.org/wp-content/uploads/2025/09/Premio-Enertic-EMT-Madrid.pdf> (AS-023)

**es.wikipedia.org**

- <https://es.wikipedia.org/wiki/L%C3%ADnea_70_(EMT_Madrid)> (AS-030, AS-083)

**eu.ftp.opendatasoft.com**

- <https://eu.ftp.opendatasoft.com/stif/GTFS/IDFM-gtfs.zip> (File 1, Paris)

**hsl.fi**

- <https://www.hsl.fi/en/hsl/electric-buses> (AS-048, AS-049, AS-052, AS-053, File 1, Helsinki)
- <https://www.hsl.fi/en/hsl/hsl-in-2025/2025-in-figures> (AS-146)
- <https://www.hsl.fi/en/opendata> (AS-057)

**hslfi.oncloudos.com**

- <https://hslfi.oncloudos.com/kokous/2025258-4.PDF> (AS-152)
- <https://hslfi.oncloudos.com/kokous/2025294-4.PDF> (AS-048, File 1, Helsinki)

**i-de.es**

- <https://www.i-de.es/documents/d/guest/2026_11_04_r1-001_demanda-1-> (AS-107)

**iledefrance-mobilites.fr**

- <https://www.iledefrance-mobilites.fr/medias/portail-idfm/82709a6f-0dfe-4390-9ce2-6c0b4e47fc40_Transition%20energ%C3%A9tique%20des%20bus%20Paris%20et%20petite%20couronne.pdf> (AS-053, File 1, Paris)

**infopalvelut.storage.hsldev.com**

- <https://infopalvelut.storage.hsldev.com/gtfs/hsl.zip> (File 1, Helsinki)

**madrid.es**

- <https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/CS_TransporteUrbano_2026.pdf> (AS-078, AS-096, AS-117)
- <https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/Folleto_AutBusUrb_2026.pdf> (AS-026)
- <https://www.madrid.es/UnidadesDescentralizadas/OficinaDigital/Nav_OfDigital/ficheros/proyectosMCD/204.pdf> (AS-033)

**miteco.gob.es**

- <https://www.miteco.gob.es/content/dam/miteco/es/cambio-climatico/temas/mitigacion-politicas-y-medidas/calculadora_hc_tcm30-485617.xlsx> (AS-024, AS-095)

**publica-rest.fraunhofer.de**

- <https://publica-rest.fraunhofer.de/server/api/core/bitstreams/c7b00dbe-d594-4ccf-9e01-6f70eecb5ca0/content> (AS-040, AS-135)

**ratpgroup.com**

- <https://ratpgroup.com/api/media/20250205-CP-CB-Point-du-Jour-1000e-bus-electrique-1.pdf> (AS-052, File 1, Paris)
- <https://ratpgroup.com/api/media/20251216---dp---prochain-arret-2026.pdf> (AS-046, AS-047, File 1, Paris)
- <https://ratpgroup.com/en/business-cases/opening-up-the-bus-network-to-competition/> (AS-044, AS-145, File 1, Paris)

**ree.es**

- <https://www.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2> (File 1, Madrid)

**servicios.emtmadrid.es:8443**

- <https://servicios.emtmadrid.es:8443/gtfs/transitemt.zip> (AS-063, File 1, Madrid)

**ted.europa.eu**

- <https://ted.europa.eu/es/notice/3953-2026/pdf> (AS-134)
- <https://ted.europa.eu/es/notice/809938-2025/pdf> (AS-130)

**transbus.org**

- <https://www.transbus.org/actualite/actu-2025-11-idfm-ratp-ouverture-concurrence-lignes-de-bus.html> (AS-044)

**transport.data.gouv.fr**

- <https://transport.data.gouv.fr/resources/80921> (AS-045)

**unternehmen.vbb.de**

- <https://unternehmen.vbb.de/gtfs> (File 1, Berlin)

