# UI vision notes

The user's own description of the finished visualisation, verbatim, given on 2026-11-16 during P2 Vision. Kept here so it can be reused in P3 (feature map). Not checked by any gate.

"Finish pristine data visualization is something, this is how I envision it. It's that we open the HTML file and it's like a super clean, minimal interface where you open it and the first thing you see is just a black outline, which is the map of the entire city. And then as this outline starts, we bring in our text and say like, the 2030 100% emission free challenge by Kearney, okay, or some bullshit like that, okay. And then from there we go on to introduce our 4 data sets, and we tell them how we use like the right kind of data analysis for the data set, like how we transformed it, what we found in each data set. Like we basically start setting up the context for every single part of the simulation. So all the little parts that I mentioned earlier as the goals and the deliverables, those will be start like we'll start explaining those, and we'll start explaining how the data sets connect together and how each part of the thing kind of plays into each other. And so first of all, we explain everything individually really quickly, and as we're explaining things individually, we're also connecting multiple data sets and models together. And then after we've explained all of that, we make the data visualization come to life, and you see the simulation of the city from 2026 all the way to 2035, day through night. And on top of that, you clearly see how all the different 4 data sets or all the different models we've built are working into the simulation, so the person can have the clearest view about what this transition plan is, and also understand the framework we are using to create this transition plan, so then we can talk about the reproducibility of it in other cities."

## How the user wants the work split (said on 2026-11-17, to use in P9)
"Eech person will be assigned a notebook and an output files with clear deliberables of what they have to show and produce. They will work on finishing up/adding on to/ editing and fixing one notebook and tis correpsonding output file."

Also from P2: "I first have to set up the whole project which outlines exactly what each person has to do. Then I will do the presentation and actual presentation ui and mapping after all data is done and frozen and the report is being written."

## Other ideas the user raised (to place in P3)
- Explore solar panels as a way to supply the extra power the depots need, in a notebook or the report; the task has to be delegated to someone.
- Re-cut the bus duties (reassign trips between buses) so that every bus finishes its day on its battery; today 93 of 2,098 duties run short in S1 2030 and no fix is calculated. Chosen over longer-battery buses (decision D-005).
- Dropped by the user on 2026-11-16: finding what EMT paid per bus and comparing bus makers ("I guess we don't have to find the model of the bus then since we have place holders with standard and 300km range and 240km").

## The new presentation (said on 2026-11-23, decision D-044)
"the final presentation is where I have strong views we need to change this current ui completely and I also want a brief on how the research report should be framed. The presentation should break this problem down into a lot fo smaller problems and this should be seen in our notebooks and output files and then on top of that the presentation in itself should not just be bombarding the judges with infomration I want it to be almost 3d and feels like a video game where you can look at a single bus see it change thoruhg the years as if in a video game whilst still giving a slideshow presentation type of feeling with a city simulation that you can zoom out of to see."

What the data allows (checked on `gw/integration`, 2026-11-23):
- A bus's day exists: `sim/duty_timeline.json` gives each of the 2,123 duties its route shapes, trip times and battery level after each trip.
- A bus's years exist per line: `line_year_state.csv` (technology by year), `depot_works_moves.csv` (temporary depot, S1), `sim/duty_battery.csv` (short or not, by year).
- No table links a real vehicle to a line, depot or duty, so "one bus" is one duty of one line.
- The day is the same weekday in every year.
- No building shapes and no stop coordinates in the analysis tables.

## How the report is framed (proposed 2026-11-23, accepted with D-044; the report stays the user's)
A decision memo on the same five questions as the page.
- Page 1: the answer and the three numbers behind it.
- Pages 2 to 4: one small question per half page: the method in one line, one figure, the number, the limit.
- Page 5: what could change the answer, and the recipe for another city.
- Annexes: the assumptions register and the methods.
- Start from the pitch outline, not the old draft: the old draft's numbers are from before the duty re-cut.

---

## 24 November: the new pitch and the page changes to make (D-056)

### The user's words

> This presentation is confusing because we aren;t clearly saying what cost path we want them to take in what it costs and we also don't account for the costs to increase the power grid supply to the stations, what are we suggesting to them, 2032 if so why financiall and ecologically and logistically?
>
> What did the 100 assumptions we tested on range from what are the big ones that failed and what are their implications what do they tells us clearly?
>
> Then next saying judging generasibility, we can apply the same method we used for madrid for toher cities in europe and here just a city map of the cities show up momentarily. Where we basically can show a little animation which first we explain the generalised method we are taking and this method is like an icon and this is an animation that this icon gors on every city and makes all the lines in the city green with like a glowy animation.
>
> Then yes this is perfect clearly explaining what the next steps are and the rest of it is accurate as well.
>
> In terms of UI and animation and presentation clarity here are the following tips;
>
> I would like it if the UI can be even more minimal warm white background, formal yet chic font and the outline of the city being in black with the colors inverting at night and the model of a bus going through it smoothly with an actual animation of a bus.
>
> Next when showing that currently the charign depots don't have enough battery we should show this is what the current power supply is of all the depots in the city, and this is what it looks like where it is missing energy and this is what it should look like after x amount of investment into city charging and brining in managed charging compared to all plugged in at the same time whcih saves y amount of MW.
>
> Then the timelapse of the day to night can be smoother and slower and we can slowly show the a big depot converting to electric over the years by making them go green slowly.
>
> Lastly we don't need actual 3d modelling of the city if we take cartoons/icons for the depot's that would alos be perfect from some creative common model and then all the information below is good but it reads like information jsut being spammed let it be clearly organised so that it just gives context to the simulation and where the numebrs and data comes from.
>
> Draft the new pitch and save all the ui and simulations updates we have to make.

### What the tables say (read on 24 November, frozen data 647754a)

**What the plan costs (S1, 2026-2035, File 4 and the fleet ledger):** 1,394 M EUR in all. Buses 1,252.7 M EUR; chargers 68.1 M EUR; depot works 69.3 M EUR; grid reinforcement 3.8 M EUR for 25.6 MW (10.1 MW in 2027, 13.6 MW in 2028, 1.9 MW in 2029). So the grid is in the cost, and it is 0.3 % of it: the grid is a question of time, not of money.

**Today's pace (S0):** 1,395 M EUR, the same four parts within 1 M EUR. S1 avoids 843 thousand t CO2e against 564 thousand; a tonne costs 1,654 EUR against 2,475 EUR. S1 retires 1,623 gas buses early, 110.3 M EUR of value, against 1.3 M EUR in S0.

**The depots (File 3):**

| Depot | Connection today, MW | All at once, MW | Managed, MW | Status |
|---|---|---|---|---|
| Carabanchel | 17.30 | 44.6 | 15.5 | Ready |
| Fuencarral | 7.75 | 51.0 | 18.1 | Critical |
| La Elipa | 20.00 (planned, estimated) | 32.9 | 11.5 | Ready |
| Entrevias | 2.65 | 41.8 | 13.3 | Critical |
| Sanchinarro | 3.24 | 29.7 | 12.7 | Critical |
| All five | 50.9 | 200.0 | 71.0 | 3 of 5 Critical |

Managed charging saves 129 MW of peak. What is still missing after it is at three depots.

**The date:** S1 buys 158, 170, 483, 468 and 469 electric buses in 2026 to 2030. EMT's best year is 382. At 382 a year the last gas bus leaves in 2032; at 300, 2033; at 250, 2034.

**The gap the user found:** the 2032 path has no cost and no CO2 of its own. Only S0 and S1 are costed. It can be argued on delivery today; on money and CO2 it can only be placed between S0 and S1. To say "2032, and this is what it costs" a third path has to be run in NB2b (a table beside File 4; the four files do not change). That is new analysis after the freeze and needs a task.

**The 100 assumption tests:** NB1 lines 22 (the reference day, bus sizes, what a duty is, the six long lines); NB2a depots 28 (what the connection number means, chargers, depot capacity, solar); NB2b plan 31 (fleet counts, today's pace, bus life, unit costs of chargers, works and grid, timing, the random draws, delivery capacity); NB3 benchmark 19. 86 held, 11 are bounded (the result moves within a known range), 3 did not hold:

1. **What a duty is (NB1).** Duties were first measured on service km only. Adding the runs between depot and line end adds 21,286 km a day (6.3 %), and the duties over range go from 74 to 95. After the re-cut: 0. Meaning: where a bus sleeps decides whether it finishes its day, so lines and depots cannot be planned apart.
2. **Solar covers the same share every night (NB2a).** False: by day the share runs from 2.9 % to 30.9 %. Meaning: solar helps the bill, it does not replace the grid connection.
3. **Evidence for an articulated line (NB1).** Line 27 was tagged verified on a Wikipedia page; the tag was lowered. Effect on CO2 avoided: about 1 %. Meaning: small, and the evidence tags are enforced.

The ones that matter most even though they hold or are bounded: **bus life** (at 12 years, from EMT's register, S1 costs the same as S0; at 13 years or more S0 is cheaper in total and S1 is still cheaper per tonne); **what the connection number is** (contracted power from the February 2025 electricity tender, a billing limit and not cable capacity); **delivery capacity** (no tested rate reaches 2030).

### The pitch, five minutes (draft 2)

| Time | On screen | Say |
|---|---|---|
| 0:00-0:25 | The bus, then the city in black outline on warm white | "This is one bus in Madrid. EMT runs 2,210. Can every one be zero-emission by 2030? Our answer: 2032, for one reason you can count, and it costs the same as doing nothing new." |
| 0:25-1:05 | **1. The bus.** Its battery through the day | "We rebuilt a real weekday and followed every bus. 93 of 2,098 run out. Move trips between buses of the same line and none do. Range is not the limit." |
| 1:05-2:05 | **2. The depots.** Five depots, three bars each: connection today, all at once, managed | "This is the power the five depots have today: 51 MW. If every bus plugs in when it gets home they need 200. Managed charging, which is software, brings that to 71 and saves 129 MW. What is left is missing at three depots. Reinforcing them is 26 MW and 3.8 million euros. It is cheap. It is slow. So it comes first." |
| 2:05-2:50 | **3. The order and the date.** The decade plays; a depot and its lines turn green | "Depots convert one at a time, 15 % of places at once, every bus in service. 2030 would need 483 buses in one year. EMT's best year is 382. At that pace: 2032." |
| 2:50-3:30 | **What it costs.** One bar split in four, beside today's pace | "1,394 million euros over ten years: 1,253 buses, 69 depot works, 68 chargers, 4 grid. Today's pace spends 1,395. Same money, 280 thousand tonnes more CO2 avoided, 1,654 euros a tonne against 2,475." (and the cost of the 2032 path, if it is run) |
| 3:30-4:00 | **Can you trust it?** Three failed assumptions and what each meant | "We tested 100 assumptions. Three failed, and each changed the plan: depot runs put 21 more buses over range, solar does not replace the grid, and one line's evidence was too weak. The one to watch is bus life." |
| 4:00-4:25 | **Does it travel?** The method as an icon passing over four city maps, their lines turning green | "The same steps ran on Helsinki, Berlin, Brussels and Paris. A new city supplies 94 inputs: a timetable, its depots and connections, its prices." |
| 4:25-5:00 | **Monday.** Three lines, then the bus | "Request the three connections this year. Tender 382 electric buses a year. Managed charging from the first bus. Zero-emission by 2032." |

### Changes to make on the page

**Look**
1. Warm white background by day; the city (streets, river, parks) as thin black outlines; the same picture inverted at night.
2. A formal serif or refined sans for the words; still large, still few.
3. Drop the 3D building blocks. Depots become icons (a Creative Commons icon set, credited), not red and green boxes.
4. The bus model stays, moves at a steady visible speed along its route, and turns with the road (check which end is the front).
5. Day to night slower and smoother; no jumps of the hour between steps where it can be avoided.
6. A depot turns green gradually in its conversion year, with its lines, instead of switching.

**Story steps**
7. Opening line states the answer: 2032, and that it costs the same as today's pace.
8. Depot chapter rebuilt as the user describes: (a) the power all five depots have today, (b) where it falls short when every bus plugs in, (c) managed charging and the megawatts it saves, (d) what is still missing and what the reinforcement costs. All five depots at once on the map, not one depot.
9. A cost step: the 1,394 M EUR split in four, beside today's pace. Grid shown as its own (small) part.
10. "Why 2032" in three words on screen: delivery, CO2, money, each with its number. Money needs the 2032 path costed (see the gap above).
11. Trust chapter: the three failed assumptions with what each meant, and bus life as the one to watch.
12. Other cities: the method as an icon that passes over each city's map and turns its lines green with a glow. Needs the line shapes of the four cities (to check in the peer runs).
13. Next steps: keep.
14. Correct "93 of 2,115" to 93 of 2,098 timetabled duties.

**Appendix under the stage**
15. Re-order as context for the simulation: for each chapter, one short paragraph, the one chart that belongs to it, and where the numbers come from (notebook section and file). Remove repeats of what the stage already says. The brief's four required views stay, each with one line saying what it answers.

**Deck**
16. `build_deck.py` follows the draft above, one slide per row, same numbers from the tables.

### 24 November, later: the report is the reference for the pitch and the page

The user's words: "Report_The_Datathoners.docx refer to this docx when looking at the ptich and presentation too or if this report is missing anything tell me what to add to it."

Read on 24 November: `Report_The_Datathoners.docx` in the project root (not in git), 5 pages of main text and annexes from page 6. Of 202 numbers in its main text, 195 are found in the frozen tables or in `report_files/cost_2032_path.csv`; the other 7 are two line codes, two unit costs (56,780 EUR per position, 150,000 EUR per MW), a rounding of a total, and 1,869 EUR per tonne (a division that is in no table).

**Corrections to the section above**

1. **The 2032 path is costed**, by `report_files/cost_2032_path.py` (the NB2b ledger rule; it first reproduces S0). Capex 2026-2035: 1,394.9 M EUR. Highest year: 281.5 M EUR in 2028, against 348.6 M EUR for S1. CO2 avoided: 746 thousand t, against 843 (S1) and 564 (S0). Cost per tonne: 1,869 EUR, against 1,654 and 2,475. Gas buses retired early: 75.1 M EUR, against 110.3 and 1.3. Its CO2 is interpolated and its works and grid are timed as in S1; the report says so. The script and its table are outside `pipeline/` and read an absolute path, so the page and the pitch cannot read them under R-05 until they are brought in.
2. **Power the depots have today: 30.9 MW contracted** (four depots, evidenced) is the report's number. 50.9 MW adds La Elipa's planned 20 MW substation. The page and the pitch say 71 against 31 MW, and name La Elipa's 20 MW as planned.
3. **Assumptions: the report says 200 register entries, all tested or decided.** The 100 in the section above are the rows of the four notebooks' test tables. The pitch uses the register's 200 and names the three tests that failed.
4. **Other cities: only the timetable step ran on the four cities** (on Brussels 53 of 53 lines and 876 of 878 duties last the day). The depot and cost steps were not run there; the recipe lists what a city must supply. The page must not say the whole method ran on four cities.

**The pitch, numbers changed by the report (draft 3 differs from draft 2 only here)**

- Opening: "Our answer: 2032. The same 1,395 million euros as 2030, a peak year 67 million lower, and 35 million less of gas buses written off."
- Depots: "71 MW managed against 31 contracted."
- Cost: three columns, S0, our path, S1: 564, 746 and 843 thousand tonnes; 2,475, 1,869 and 1,654 EUR a tonne; peak year 267, 282 and 349 M EUR.
- Trust: "200 assumptions in the register, every one tested or decided. Three tests failed and changed the plan."
- Other cities: "The timetable step ran on four cities. For the rest, a recipe says what a city must supply."

**What the report could add** (for the user to decide; it is at its 5 page limit, so each addition needs a cut)

- The three tests that failed and what each meant (depot runs, solar by day, one line's evidence): two sentences in section 9.
- Decision gates: for each condition, the date and the signal that says the plan is slipping (grid request not accepted by a date; first tender below 382; managed charging not in the first depot).
- One line on what is not covered at all: who funds it, staff training, and a day without grid power.
- Where "Sanchinarro's 8 MW" in the roadmap comes from; the tables give a 9.5 MW gap there (12.7 managed against 3.24).
