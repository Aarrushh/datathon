<div class="draftnote">

**Draft notes for the team (delete before submission)**

- The team settled the open decisions on 15 November 2026: Paris reading B, Madrid target year 2030, five depots, La Elipa's planned 20 MW kept and tagged Estimated, fleet 2,210, S0 with the renewal floor, 134 M EUR of committed depot works outside capex, Opportunity label for the six lines over range. Each is recorded in the register (Annex J) as team-decided.
- Not done yet: team name, a run of the notebooks on Colab (pandas 2).
- Evidence tags: V verified from a cited source, D derived from source data, P proxy, A assumption.

</div>

# Every line, every depot, every kilowatt

**Electrifying EMT Madrid's bus network: analytical report** · Team: [team name] · Reference day: Wednesday 18 November 2026

## 1. The answer in brief

Madrid can run a fully zero-emission bus network with the buses and chargers the brief specifies. It cannot do so by 2030 under credible conditions. Our answer: **100 % zero-emission by 2032**; if the 2028-2031 electric-bus orders (about 382 a year) or the 2028 grid commitments for Fuencarral and Entrevías are not signed by the end of 2027, EMT moves to 2033 at 300 buses a year. Managed charging runs at every depot from the first day.

Three findings carry the argument:

1. **Battery range is not the limit.** 228 of 234 lines can run a full day on one overnight depot charge [D]. In our simulation of the day, 2,005 of 2,098 electric bus duties (95.6%) finish with battery left [D].
2. **Depot power is the limit.** With charging spread over the night, the five depots need 71 MW. EMT has about 31 MW contracted today [V]. Three depots need between 2.3 and 5.0 times their connection even with managed charging [D].
3. **2030 is a question of timing and money.** It requires about 480 new buses a year in 2028-2030. EMT's best year was 382, for all buses (2018); its largest yearly net gain in zero-emission buses is 115 (2024) [D]. The 2028 tender is where makers must show 382 electric buses a year; at 300 a year the date is 2033. No peer city with a zero-emission target aims before 2035 [V].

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

**At the brief's flat unit prices, cost does not separate the paths; the costs of going faster that are not priced fall mostly on S1 (Annex T).** The extra 349 M EUR avoids an extra 489 kt: 715 EUR per tonne. But this is mostly timing, and only because every unit cost is the same in every year: no premium is priced for buying and building above EMT's record pace, so S1's cost is understated (Annex T of the Word report). In 2035, S0 still has 520 gas buses to replace. If buses last 12 years the premium is about zero; at 18 years it is 1,275 EUR per tonne. We report the range, not the number.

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
- Costs of going faster are not priced: a premium for pace, drivers for the re-cut buses, high-voltage training, night yard staff, contingency, price escalation, the idle gas stations and rider disruption during works. Most would raise S1 more than S0.
- Las Tablas, EMT's planned sixth depot, is outside Files 1-4. Its opening year and connection are not published; we show it as a what-if only.

## 9. Roadmap

| When | What EMT should do |
|---|---|
| 2026-2027 | Tender about 380 buses a year for 2028 onward. Request grid reinforcement at Fuencarral and Entrevías. Install managed charging at Carabanchel, the only depot ready today. |
| 2027 | Sanchinarro's 8 MW in service; request the further power it needs (12.7 MW). |
| 2028 | Reinforced connections at Fuencarral and Entrevías. Deliveries rise to about 380 a year. |
| Mid-2029 | La Elipa reopens as an all-electric depot with 20 MW. |
| 2032 | Last CNG bus leaves service. |

2032 is chosen because it can be delivered, not for its cost per tonne: going electric adds less per tonne of CO2 in S1, but S1 needs deliveries EMT has never made. Our capex is below EMT's own figure (more than 2,000 M EUR) because it excludes VAT, price escalation, contingency and the items of Annex T; EMT's is a quoted order of size, not a costed plan.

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

{{REGISTER}}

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

{{SOURCES}}
