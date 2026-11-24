# Pitch outline: five minutes

> Written by `build_deck.py` from the same values as the slides. Do not edit by hand: change the builder and run it again, so the outline, the deck and the files never disagree.

The brief asks the pitch to do three things: state the recommended path and its critical conditions, show which assumptions matter, and turn the analysis into investment and implementation choices. Each slide is marked with the one it serves.

Every number is read from Files 1-4, the analysis tables or `frozen_results.csv`.

| # | Time | Slide | Serves |
|---|---|---|---|
| 1 | 0:00-0:25 | The answer | Path |
| 2 | 0:25-1:05 | Range is not the limit | Evidence |
| 3 | 1:05-2:05 | Depot power is the limit | Evidence, conditions, investment |
| 4 | 2:05-2:50 | Why 2032 | Path, conditions |
| 5 | 2:50-3:30 | What it costs | Investment |
| 6 | 3:30-4:00 | Can you trust it | Assumptions |
| 7 | 4:00-4:25 | Does the method travel | Evidence |
| 8 | 4:25-5:00 | What EMT does on Monday | Investment, implementation |

---

## Slide 1. The answer (0:00-0:25)

**On the page:** The opening and the first chapter: one bus, the city, the answer

**On the slide:** Zero-emission by 2032. Three figures: 2032 at 382 buses a year; 1,394.9 M€ over ten years, against 1,394.0 M€ for 2030 and 1,394.9 M€ for today's pace; 71 MW of managed depot need with 3 of 5 depots Critical.

**Say:**
- This is one bus in Madrid. EMT runs 2,210.
- Can every one be zero-emission by 2030? Technically yes. Credibly, 2032.
- It costs the same as going faster and the same as today's pace. Three things explain it.

## Slide 2. Range is not the limit (0:25-1:05)

**On the page:** Chapter 'The bus': the bus and its battery through the day

**On the slide:** 93 of 2,098 electric duties run short as timetabled in 2030; 0 after the re-cut, with 17 buses already in the fleet.

**Say:**
- We rebuilt a real weekday from EMT's timetable and followed every bus.
- 93 of 2,098 run out of battery.
- Move trips between buses of the same line and 0 do, with 17 buses already in the fleet.
- Range is not the limit.

## Slide 3. Depot power is the limit (1:05-2:05)

**On the page:** Chapter 'The depots': today, all at once, managed, reinforced

**On the slide:** The five depots: connection today, need if every bus plugs in at once, need with managed charging, status. Grid reinforcement: 3.8 M€ of the total.

**Say:**
- At night the bus goes home. This is the power each depot has today.
- If every bus plugs in when it gets home, every depot is far over its connection.
- Managed charging, which is software, brings the city to 71 MW.
- 3 depots are still short. Reinforcing them is 3.8 M€. It is cheap. It is slow. So it comes first.
- If asked: the connection is contracted power from EMT's February 2025 electricity tender, a billing limit and not cable capacity.

## Slide 4. Why 2032 (2:05-2:50)

**On the page:** Chapter 'The plan': the decade plays, depots and their lines turn green

**On the slide:** Electric buses the 2030 scenario buys each year: 158, 170, 483, 468, 469; EMT's best year 382. The year of 100% at each delivery rate.

**Say:**
- Depots convert one at a time, with the works phased, and every bus stays in service.
- 2030 would need 483 buses in one year. EMT's best year is 382.
- At that pace the last gas bus leaves in 2032.

## Slide 5. What it costs (2:50-3:30)

**On the page:** Chapter 'The cost'

**On the slide:** Today's pace, the recommended path and the brief's scenario side by side: year of 100%, cost, highest year, CO2 avoided, cost per tonne, gas buses written off. The 2032 path uses the ledger of NB2b at 382 buses a year; its CO2 is interpolated and its depot works and grid are timed as in the 2030 scenario.

**Say:**
- 1,394.9 M€ over ten years. The same as 2030, the same as today's pace: only when it is spent changes.
- Our path's highest year is 281.5 M€, against 348.6 M€ for 2030.
- It avoids 746 thousand tonnes of CO2, against 564 thousand at today's pace, at 1,869 € a tonne against 2,475 €.
- If asked: The 2032 path uses the ledger of NB2b at 382 buses a year; its CO2 is interpolated and its depot works and grid are timed as in the 2030 scenario.

## Slide 6. Can you trust it (3:30-4:00)

**On the page:** Chapter 'Trust': the ticks and crosses

**On the slide:** What was checked: the cross-checks between the four files, the assumptions register, the three tests that failed and what each changed, and the day replay.

**Say:**
- Every assumption is in a register, and each one is tested or decided.
- Three tests failed, and each changed the plan: depot runs, solar, one line's evidence.
- Then every bus is replayed through its day in every year, and none runs short.
- The one to watch is bus life.

## Slide 7. Does the method travel (4:00-4:25)

**On the page:** Chapter 'Other cities': the method passes over four city maps

**On the slide:** Madrid and the four peer cities: zero-emission share today and target year. Only the timetable step ran on the other cities.

**Say:**
- The same timetable step ran on Helsinki, Berlin, Brussels and Paris.
- For the depot and cost steps a new city supplies its own inputs: a timetable, its depots and connections, its prices.

## Slide 8. What EMT does on Monday (4:25-5:00)

**On the page:** Chapter 'Monday', then the close on the bus

**On the slide:** Three actions: the grid request, the bus tender, managed charging.

**Say:**
- Request the 3 connections this year.
- Tender 382 electric buses a year.
- Managed charging from the first bus.
- Zero-emission by 2032.

## To prepare

- Present from the page, `pipeline/output/Madrid_Simulation.html`. The slides, `pitch_deck.html`, hold the same story as tables: send them, and fall back on them.
- `presentation_guidelines.md` beside this file says how to run the page, what to do if it fails, and the questions to expect.
- If the analysis changes, run the notebooks, then `path_2032.py`, then the page builder and `build_deck.py`: the page, the deck and this outline follow.
