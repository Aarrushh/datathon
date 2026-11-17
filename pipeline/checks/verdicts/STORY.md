# The story after Gate D

## Three steps

**1. Range is not the limit (supported).** In the 2030 plan, 2,005 of 2,098 duties (95.6%) finish with battery left; 93 run short (1.6% of daily energy). Across the five benchmark cities a bus averages 111 to 222 km a day, below the 240 km articulated range.

**2. Depot power is the bottleneck (supported).** With managed charging (spread over the night), the 2030 simulation still needs 13.1 MW at Entrevías against 2.65 MW contracted (4.95 times), 12.1 against 3.2 at Sanchinarro, 18.5 against 7.75 at Fuencarral. Carabanchel and La Elipa stay inside their limits. Without management all five depots exceed. Peers report the same limit (Paris: 10-15 MW per depot).

**3. 2030 is a question of cost and timing (supported, date corrected).** Nothing technical blocks 100%. But 2030 needs about 480 buses a year in 2028-2030 against EMT's best year of 382. No peer with a zero-emission target aims before 2035 (Helsinki, Brussels). Earliest credible year: 2032. Accelerating (S1) costs 1,273 M EUR against 924 M EUR (S0) for 2026-2035 and avoids 489 kt more CO2.

## Recommendation

Commit to 100% zero-emission by 2032, with managed charging at every depot from day one, on three conditions:
1. Grid reinforcement at Fuencarral and Entrevías by 2028, and Sanchinarro's 8 MW in 2027.
2. Delivery of about 380 electric buses a year from 2028.
3. A top-up or vehicle swap for the roughly 30 lines with short duties.

## Robust

- Files 1-4, recomputed by reviewers at every gate.
- Fuencarral Critical under all seven connection hypotheses and all random draws.
- Over 95% of duties fit one night charge, with or without depot runs.

## Depends on an assumption

- The 2032 year: grid works by 2028 (AS-120), 382 buses a year (AS-143).
- The price per tonne (715 EUR): flips between -3.5 and 1,275 EUR with bus life of 12-18 years (AS-119, tested-fails). Present it as a range, not a number.
- Peer comparisons: Helsinki and Paris fleets are proxies; Paris km unvalidated.

## Team decisions, settled 15 Nov 2026

The team kept the current choice on every item below, with one change: La Elipa's planned 20 MW is now tagged Estimated in File 3 (value unchanged, depot still Ready). Each row is `team-decided` in the register.

Team lead:
- AS-044 / AS-145 Paris perimeter, reading A or B.
- AS-150 Madrid target year in File 1: 2030 or 2033.
- AS-043 Peer reference date (same Wednesday for all).
- AS-117 Fleet total 2,210 or 2,150 in 2026-2035.
- AS-127 S0 renewal floor (S0 2035 share 76.5% vs 55.8%).
- AS-139 Add 134 M EUR of committed depot works to capex.
- AS-123 Depot order that converts Ready La Elipa last.
- AS-097 Five depots or four in File 3.

Depot analyst, team lead signs off:
- AS-013 / AS-098 La Elipa status and its planned 20 MW labelled Evidenced.
- AS-087 / AS-110 Opportunity-charging rule and labels.
- AS-092 Plug-in hybrids not counted as zero-emission.

Research, still open: AS-120 grid works by 2028; AS-143 delivery rate; AS-048 Helsinki fleet; AS-159 no top-up for short duties; AS-164 one bus per duty. 91 lower-weight items stay open in pipeline/register/assumptions_register.csv.
