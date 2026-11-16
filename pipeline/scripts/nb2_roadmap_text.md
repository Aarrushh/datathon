Reading paragraphs inserted by nb2_roadmap_build.py. Each block starts with "@@ key". Numbers come from the executed notebook.

@@ m15_reading
### Reading of the stress tests (supplementary)

**Robust (holds in every sweep and in the 1,000 draws):**
* **Fuencarral is Critical** in all seven connection hypotheses, under all three allocation rules and in 100 % of draws. Entrevías is Critical in 77 % of draws.
  Depot power stays the bottleneck whatever we assume.
* **The cost of S1 is narrow.** S1 capex 2026-2035 is 1,239 to 1,405 M EUR (p5-p95, main case 1,273). Buses are 89 % of it, so the charger cost moves
  the total by -2 % to +6 % (charger sweep: 1,251 to 1,351 M EUR).
* **The CO2 gain is narrow.** S1 avoids 820 to 846 kt over 2026-2035 (main case 843 kt). Bus size changes it by about 2 % at most.
* **Depot-led beats city-wide ranking.** With the same depot timeline, the city-wide order converts almost nothing before 2029
  (14, 13, 9 buses in 2026-2028, then 852 and 860), because one early La Elipa line blocks every later rank until La Elipa reopens.
  Depot-led avoids 843 kt against 745 kt (+13 %), spends 599 M EUR by 2028 against 58, and keeps at most 2 depots under works in one year against 3.
  Ordering depots by the File 3 label alone ("depot static", La Elipa second) has the same problem (756 kt).

**Flips or moves a lot:**
* **The acceleration premium depends on the CNG service life.** 715 EUR per extra tonne with 15 years. With 12 years S0 must renew almost the whole
  CNG fleet by 2035 anyway and the premium falls to about zero (-3.5 EUR/t). With 18 years it rises to 1,275 EUR/t. The premium is mostly timing.
* **The yearly profile depends on depot power.** With the high connection case S1 is flat (346-353 buses a year). With reinforcement in 2029
  instead of 2028, 1,578 buses fall into 2029-2030 and S1 avoids 87 kt less. With the low case only 120 buses fit in 2026-2027.
* **Labels that can change:** Sanchinarro (Ready under the nearest-depot rule and the high case; Ready in 20 % of draws),
  La Elipa (Critical in 47 % of draws, when its planned 20 MW is not delivered), Carabanchel (Upgrade in 17 % of draws, low case 15 MW).
* The order of the three Critical depots is a near tie (59,096 / 59,809 / 60,755 EUR per bus to enable). Putting Entrevías first
  (grid-node case) gives a smoother 201 / 199 buses in 2026-2027.

@@ h3_reading
### H3 reading: supported, with a date correction

**100 % zero-emission is a cost and timing question, not a technology question.** Every line gets an electrification year with today's
battery buses and depot charging (H1: 228 of 234 lines pass the range screen; the six Opportunity lines need terminal top-ups).
Every depot can be made Ready: about 25.6 MW of grid reinforcement at Sanchinarro, Fuencarral and Entrevías (3.8 M EUR at the proxy price)
plus 69 M EUR of depot works. That is 6 % of S1 capex. The rest is buses: S1 costs 1,273 M EUR over 2026-2035 against 924 M EUR for S0.
The extra 349 M EUR avoids an extra 489 kt of CO2: **715 EUR per extra tonne** (band 644-880 over the draws). S1 also retires 1,681 CNG buses before
15 years, worth 184 M EUR at residual value (S0: 418 buses, 18 M EUR).

**But 2030 is not credible.** S1 needs 485, 472 and 474 buses in 2028-2030, 4.5 times the 2021-2025 pace (77.2 a year) and 1.3 times EMT's best
year ever (382 buses entered in 2018). Depot power sets the profile: only 159 and 158 buses fit in 2026 and 2027 because Sanchinarro has 8 MW from 2027
and the other Critical depots wait for reinforcement; La Elipa cannot take buses before mid-2029. With the 135 buses already ordered for
2026-2027 and EMT's best delivery year (382) from 2028, the **earliest credible year for 100 % is 2032**. S0, with the announced orders and the
historical pace plus renewal of buses reaching 15 years, reaches 37.5 % in 2030 and 76.5 % in 2035.

@@ recommendation
### Recommended path

**Aim for 100 % in 2032, sequenced depot by depot, with managed charging everywhere.**
1. **2026-2027: finish what is ordered.** Put the 135 ordered buses at Carabanchel (fully electric by 2027; Ready on 17.3 MW) and Sanchinarro
   (8 MW from 2027). Use smart charging from day one: if every bus charged at once, all five depots would be Critical.
2. **Decide the grid works in 2026.** Request about +10.3 MW at Fuencarral, +10.6 MW at Entrevías and +4.7 MW at Sanchinarro (above its 8 MW),
   so they are usable by 2028. This is the critical path, not the buses.
3. **Tender in 2027 a multi-year framework** of about 380 buses a year from 2028 (EMT's best year), standard 12 m except the articulated lines.
4. **Conversion order:** Carabanchel (2026-2027), Sanchinarro (2027-2028), Fuencarral (2028-2029), Entrevías (2029-2030), La Elipa when it reopens
   (from mid-2029). Inside each depot, lines with the most CO2 avoided per euro first.
5. **Keep the 10 hydrogen buses; buy no more** (no second-phase plan; the core model is battery-electric).

**Conditions.** The reinforcements are in service by 2028 (a one-year slip costs 87 kt of CO2 in S1); La Elipa opens on time; funding of about
250 M EUR a year in 2028-2032 against 47.7 M EUR budgeted for buses in 2026; acceptance that some CNG buses retire early (the cost of acceleration is
mostly paying earlier for buses S0 buys after 2035). If the 2030 date is kept, it needs about 485 buses a year in 2028-2030 and the write-off of
about 184 M EUR of CNG residual value.
