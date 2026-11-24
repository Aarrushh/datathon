# The pitch: five minutes, spoken over the page

> Written by `build_deck.py` from the tables. Do not edit by hand: change the builder and run it again, so these notes, the page and the files never disagree.

The pitch is given from `pipeline/output/Madrid_Simulation.html`. There is no separate deck. The brief asks the pitch to state the recommended path and its critical conditions, to show which assumptions matter, and to turn the analysis into investment and implementation choices. Each part is marked with the one it serves.

| # | Time | Part | Serves |
|---|---|---|---|
| 1 | 0:00-0:25 | The answer | Path |
| 2 | 0:25-1:05 | The bus: range is not the limit | Evidence |
| 3 | 1:05-2:05 | The depots: power is the limit | Evidence, conditions, investment |
| 4 | 2:05-2:50 | The plan: why 2032 | Path, conditions |
| 5 | 2:50-3:30 | The cost | Investment |
| 6 | 3:30-4:00 | Trust | Assumptions |
| 7 | 4:00-4:25 | Other cities | Evidence |
| 8 | 4:25-5:00 | Monday | Investment, implementation |

---

## 1. The answer (0:00-0:25)

**On the page:** The opening and the first chapter: one bus, the city, the answer

**The numbers behind it:** 2,210 buses, 234 lines, 5 depots; the brief's scenario is 2030; our answer is 2032.

**Say:**
- This is one bus in Madrid. EMT runs 2,210.
- Can every one be zero-emission by 2030? Technically yes. Credibly, 2032.
- It costs the same as going faster and the same as today's pace. Three things explain it.

## 2. The bus: range is not the limit (0:25-1:05)

**On the page:** Chapter 'The bus': the bus and its battery through the day

**The numbers behind it:** 93 of 2,098 electric duties run short as timetabled in 2030; 0 after the re-cut, with 17 buses already in the fleet.

**Say:**
- We rebuilt a real weekday from EMT's timetable and followed every bus.
- 93 of 2,098 run out of battery.
- Move trips between buses of the same line and 0 do, with 17 buses already in the fleet.
- Range is not the limit.

## 3. The depots: power is the limit (1:05-2:05)

**On the page:** Chapter 'The depots': today, all at once, managed, reinforced

**The numbers behind it:** 71 MW with managed charging; 3 of 5 depots Critical (Fuencarral, Entrevías, Sanchinarro); grid reinforcement 3.8 M€ of the total. The page shows each depot's connection and need as bars.

**Say:**
- At night the bus goes home. These bars are the power each depot has today.
- If every bus plugs in when it gets home, every depot is far over its connection.
- Managed charging, which is software, brings the city to 71 MW.
- 3 depots are still short. Reinforcing them is 3.8 M€. It is cheap. It is slow. So it comes first.
- If asked: the connection is contracted power from EMT's February 2025 electricity tender, a billing limit and not cable capacity.

## 4. The plan: why 2032 (2:05-2:50)

**On the page:** Chapter 'The plan': the decade plays, depots and their lines turn green

**The numbers behind it:** 2030 needs 483 electric buses in one year; EMT's best year is 382; at that pace the last gas bus leaves in 2032.

**Say:**
- Depots convert one at a time, with the works phased, and every bus stays in service.
- 2030 would need 483 buses in one year. EMT's best year is 382.
- At that pace the last gas bus leaves in 2032.

## 5. The cost (2:50-3:30)

**On the page:** Chapter 'The cost'

**The numbers behind it:** Ten-year cost: today's pace 1,394.9 M€, our path 1,394.9 M€, 2030 1,394.0 M€. Highest year: 266.9, 281.5 and 348.6 M€. CO2 avoided: 564 thousand, 746 thousand and 843 thousand tonnes. Cost per tonne: 2,475, 1,869 and 1,654 €. Gas buses written off early: 1.3, 75.1 and 110.3 M€. Our path: buses 1,253.7 M€, depot works 69.3 M€, chargers 68.1 M€, grid 3.8 M€.

**Say:**
- 1,394.9 M€ over ten years. The same as 2030, the same as today's pace: only when it is spent changes.
- Our path's highest year is 281.5 M€, against 348.6 M€ for 2030.
- It avoids 746 thousand tonnes of CO2, against 564 thousand at today's pace, at 1,869 € a tonne against 2,475 €.
- If asked: The 2032 path uses the ledger of NB2b at 382 buses a year; its CO2 is interpolated and its depot works and grid are timed as in the 2030 scenario.

## 6. Trust (3:30-4:00)

**On the page:** Chapter 'Trust': the ticks and crosses

**The numbers behind it:** 81 cross-checks between the four files pass; every entry of the assumptions register is tested or decided; three tests failed and were fixed or replaced; the day replay finds no bus short.

**Say:**
- Every assumption is in a register, and each one is tested or decided.
- Three tests failed, and each changed the plan: the runs to the depot, solar, one line's evidence.
- Then every bus is replayed through its day in every year, and none runs short.
- The one to watch is bus life.

## 7. Other cities (4:00-4:25)

**On the page:** Chapter 'Other cities': the method passes over four city maps

**The numbers behind it:** The timetable step ran on Helsinki, Berlin, Brussels, Paris. Only that step ran there.

**Say:**
- The same timetable step ran on Helsinki, Berlin, Brussels, Paris.
- For the depot and cost steps a new city supplies its own inputs: a timetable, its depots and connections, its prices.

## 8. Monday (4:25-5:00)

**On the page:** Chapter 'Monday', then the close on the bus

**The numbers behind it:** Three actions: the grid request at Fuencarral, Entrevías, Sanchinarro; about 382 electric buses a year; managed charging.

**Say:**
- Request the 3 connections this year.
- Tender 382 electric buses a year.
- Managed charging from the first converted depot.
- Zero-emission by 2032.

## To prepare

- `presentation_guidelines.md` beside this file says how to run the page, what to do if it fails, and the questions to expect.
- If the analysis changes, run the notebooks, then `path_2032.py`, then the page builder and `build_deck.py`: the page and these notes follow.
