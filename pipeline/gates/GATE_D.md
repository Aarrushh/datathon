# Gate D: benchmark and simulation

## 1. What we just did

- Re-ran the simulation notebook (NB4) with File 1 in place: 75 checks pass, none skipped. NB3 also ran clean.
- Ran 23 checks of our own on File 1 and 15 on the simulation tables. All pass.
- Rebuilt Helsinki from the raw timetable: 390 lines, 289,726.94 km, every line within 0.005 km.
- Re-opened 23 sources. 22 confirmed; the Berlin law page refused us (HTTP 429), our saved copy confirms it.
- Added 24 assumptions to the register (AS-144 to AS-167).

## 2. The story so far

- **Line: supported.** In the 2030 plan, 93 of 2,098 duties (4.4%) run short of battery, 1.6% of daily energy. A duty is one bus's full day of trips.
- **Depot: supported.** Even with managed charging (spread over the night), three depots exceed their power in 2030: Entrevías 4.95 times, Sanchinarro 3.75, Fuencarral 2.39. Unmanaged, all five exceed.
- **City: supported, with a later date.** No peer with a zero-emission target aims before 2035. Madrid needs +15.8 points of share a year for 2030. Earliest credible year stays 2032.

## 3. Assumptions we have to test

| Assumption | Why it matters | Test | Status |
|---|---|---|---|
| Paris network includes RATP's subsidiary lots (AS-145) | Other reading: 14% fewer km | Team picks | team decision |
| Madrid target 2030, not 2033 (AS-150) | Madrid's File 1 target | Team picks | team decision |
| Helsinki fleet 1,304 (AS-048) | HSL's own share gives 1,154 | Disclose range | open |
| Short duties get no top-up (AS-159) | 7.55 MWh a day missing | Price a midday top-up | open |
| One bus per duty (AS-164) | 2,106 duties, 2,000 buses | Disclose | open |
| Fuencarral and Entrevías grid works by 2028 (AS-120) | 2032 depends on it | Utility plans | open |
| 382 electric buses a year (AS-143) | 300 a year gives 2033 | Peer delivery rates | open |

## 4. Problems and gaps

- Paris km have no published figure to check against.
- Helsinki's 2035 goal is "completely emission-free" public transport: a judgement call.
- Peers use the EU environment agency grid factor; Madrid uses the brief's 108.4. The agency gives Spain 116.
- Berlin's fleet is BVG's own buses; its km include subcontractors (about 8%).
- HSL's 93 million km is a rounded early-2025 rate, not a 2025 total.
- Managed charging leaves 0.59 MWh unmet at La Elipa, 0.27 at Entrevías (2030).
- "komplett fossilfrei" is not on the cited BVG page; the empty Berlin target still holds.
- Not run on pandas 2 or Colab.

## 5. Verdict

**GO.** Nothing blocking. Next gate: HTML simulation, report and pitch. Decide the Paris reading and Madrid's target year first.
