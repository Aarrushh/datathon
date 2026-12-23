# Team overview

> **Historical page.** It was written on 17 November 2026 for a planned team of four. They dropped out by 19 November 2026, and the project was carried out as a solo project (decision D-037). It is kept as a record of the plan.

This page is for the four teammates. You work only on the four notebooks (NB1 to NB4) and the four files (File_1 to File_4). You do not work in the GitHub repository: you work in Google Colab, in one shared Google Drive folder called `Datathon` (decisions D-032 and D-034). Read `START_HERE.md` in that folder first. Then read the first three sections of this page, the section for your notebook, and the overlap section at the end. The first cell of your notebook is your complete to-do list.

Everything here is copied from the plan the user decided. Where the plan has not decided something, this page says "not decided yet" and does not guess. The numbers under "already done" are the state on 16 and 17 November 2026.

Words used on this page:

| Word | Meaning |
|---|---|
| Notebook | One of the four Colab notebooks, NB1 to NB4: "how we got it" |
| File | One of the four mandatory CSV outputs, File_1 to File_4: "what we found" |
| Topic | One of the four subjects: lines, depots, the plan, benchmark |
| Depot | A site where buses park and charge overnight; the brief lists five |
| Duty | One bus's full day of work: the trips it runs between leaving and returning to the depot |
| Peak buses | The most buses a line has out at the same moment |
| Managed charging | Night charging spread over the 7 hours from 23:00 to 06:00, which lowers the depot's peak power |
| S0 | Scenario 0: carry on at the 2021-2025 pace, adjusted for known purchases |
| S1 | Scenario 1: 100 % zero-emission by 2030 |
| Assumptions register | The single table of every assumption, with its value, evidence tag, test and status |

## 1. The vision

**The question.** How do we move EMT Madrid's bus fleet to zero-emission in the way that is most cost-optimal, most convenient for the people of Madrid, and most efficient to actually install and roll out? And how do we join all of those aspects together and present them clearly, as a simulation and presentation that shows the transition happening through the years?

**Who it is for.** Kearney set the challenge in the IE Sustainability Datathon. The plan is for the Madrid government and EMT. The datathon jury judges it, and they read the submitted files as they are, without running any code. We are also building a framework that other major European cities could reuse.

**Where Madrid is today.** At the end of 2025, 462 of EMT's 2,210 buses were zero-emission (20.9 %) and the rest run on gas. At the 2021-2025 pace, about 77 buses a year are converted.

**How it is scored.** Technical work plus the BI visualisation counts 50 %. The analytical report plus the pitch counts 50 %.

**What we submit.** Executed notebooks (.ipynb) with outputs saved, File_1.csv to File_4.csv, one self-contained HTML file, a 3-5 page report, and a five-minute pitch for finalist teams.

**Deadline.** 26 November 2026 at midnight.

**The five goals.**

| Goal | What it means | How we know it is met |
|---|---|---|
| G-01 | All deliverables are met | 100 % of the brief's requirements are checked off for each of the 5 deliverables |
| G-02 | The data analysis is flawless | 0 open assumptions (96 were open on 16 November), 0 failing assumptions (1 was failing), 4 of 4 stage verdicts pass and 0 checks fail, and 4 of 4 notebooks are signed off by 1 person each |
| G-03 | The data visualisation and story is pristine | The page opens on a black outline of the city and the title, introduces the four topics with "how we got it" and "what we found", shows how they connect, then runs the city from 2026 to 2035, day through night. A person who has never seen the project can explain 6 points after going through it |
| G-04 | The plan is the most cost-optimal, convenient for the people, and efficient to install | See the targets below |
| G-05 | The framework is reproducible in other major cities in Europe | The first step runs on 1 other city, and a recipe lists the inputs a city must supply |

**The targets behind G-04.**

- No tested conversion order reaches 100 % by 2030 at a lower total cost.
- S1 costs less per tonne of CO2 avoided than S0 (on 16 November: about 1,500 against 2,600 euros).
- Every bus finishes its day: 0 duties run short of battery in S1, each year 2026-2035 (on 16 November: 93 of 2,098 in 2030).
- At least 95 % of buses stay usable in every year with depot works.
- At most 2 depots are under works in the same year.
- 100 % of displaced buses have a place at another depot, and 100 % of timetabled trips are covered.
- The report states the euro cost of the extra empty km during works.
- The report states the euro value of gas buses retired before the end of their life, for S1 and for S0.

**The values the brief fixes.** The mandatory files use only these: 1.30 / 1.85 kWh per km, 300 / 240 km range, 100 kW chargers, 23:00-06:00 charging, 90 % efficiency, 365 days, 615,000 / 800,000 euros.

**The quality bar.**

- Every value carries an evidence tag: V verified, D derived, P proxy or A assumption.
- Only publicly accessible sources: no accounts, API keys or log-ins.
- Each of the 4 notebooks runs top to bottom on Google Colab, with every output saved and visible, because the jury reads them without running code.

## 2. The decisions already made

These were decided by the user. Work inside them; do not reopen them.

| Decision | What was decided | The user's reason |
|---|---|---|
| D-003 | "Cost-optimal" is tested with two checks: the cheapest way to reach the target, and better value per euro than today's pace | "one defends the design, one defends the price" |
| D-004 | There is no check that the busiest lines convert early. Convenience for the people is measured only by every bus finishing its day | "the passenger density and stuff do not matter as long as the buses are being replaced during off hours and the batteries last the whole day for all buses" |
| D-005 | For the buses that do not last the day, the idea to explore is re-cutting the duties (reassigning trips between buses), not longer-battery buses | It fits the brief's two fixed bus types, follows NB4's own conclusion, uses data already in the project and matches the small size of the problem |
| D-006 | Depot works are tested three ways: 95 % of buses stay usable, at most 2 depots under works in the same year, and displaced buses fit elsewhere with the service still holding and the cost shown | "yes we do all 3 tests but b and c do additonal calculations where we check if service actually holds" |
| D-007 | "Reproducible in other cities" is proved by running the first step on one other city, plus a recipe of the inputs a city must supply | "I just want that same thesis copy pasted onto another city with the same parameters" |
| D-013 | From wave 4, each person works from an outline written into their notebook | "Eahc notebook will outline exactly what to do for the user to figure out and the impact they have on the four output files." |
| D-020 | The four teammates do not work in the GitHub repository: they work only on the four notebooks and the four files | "these poeple are not working on the github project they just need to work on the four notebooks and the four ouput files after understanding all the decision and my viison and direction." |

**What we are not doing.**

- No third, longer-battery bus type: the brief fixes two bus types for the mandatory files.
- No search for what EMT paid per bus, and no comparison of bus makers.
- No check that the busiest lines convert early.
- No run of the full framework (depots, roadmap and cost) end to end on a second city.

**The order of work.** Set-up and folder moves come first and are done by agents (waves 1 to 3). Then the four topics run side by side, each person working from the outline in their notebook (wave 4). Then the assumptions register is closed and the data is frozen (wave 5). Then the story page, the report and the pitch are made on the frozen data (wave 6). Then the final checks (wave 7).

**Still not decided.**

1. The four names (Person 1 to Person 4).
2. An owner for the assumptions register, the checks, the brief requirements checklist, the report, the pitch and the new-person test.
3. The date the data is frozen, after which only the page, report and pitch change.
4. Where the solar exploration is shown: notebook, report, or both.

## 3. Who has what

| Owner | Topic | Notebook | File |
|---|---|---|---|
| Person 1 | Lines | NB1 | File_2 (all columns except depot, rank and year) |
| Person 2 | Depots | NB2a | File_3 (and the depot column of File_2) |
| Person 3 | The plan | NB2b | File_4 (and the rank and year columns of File_2) |
| Person 4 | Benchmark | NB3 | File_1 |
| The user or an agent (D-033) | Cross-checks and day replay | NB4 | None of its own: it checks that the four files agree |
| The user | Set-up first, then the story page | - | - |

The topics depend on each other in this order: Lines first, then Depots, then The plan. Benchmark runs beside them. Each topic hands the next one a table, so the columns of that table have to be agreed before both people start.

## 4. NB1: lines and fleet

**What it is for.** For each of the 234 lines, NB1 works out daily km, peak buses, bus type, energy per bus, charging strategy and CO2 avoided. It also gives the 2025 fleet baseline. The hypothesis it answers: range is not what limits electrification.

**Who it is for.** Person 1 (Lines).

**What is already done.** All of the above exists. Two known limits: a line with no bus-supply record on the supply date takes its peak buses from the timetable, marked as a proxy; and the supply date (30 September 2026) is a stand-in for the timetable date (18 November 2026).

**What you have to add.**

| Task | What to do | Target |
|---|---|---|
| T-015 Duty re-cut study | Reassign trips between buses so that every bus finishes its day on its battery. Report the duties still short and what the change costs in extra buses and empty km. Today 93 of 2,098 duties run short in S1 2030 and no fix is calculated | 0 duties short of battery in S1 in every year 2026-2035, and every timetabled trip is still run by exactly one bus |
| T-016 NB1 fixes and the lines assumptions | Remove typed-in brief values and downloads that happen while the notebook runs; the Colab folder must not be fixed to one Drive. Test, or fix and retest, every open assumption for this topic: 10 open under "nb1-lines" and 12 open under "src-madrid" | NB1 runs top to bottom with no error cell and every output saved; 0 open and 0 failing assumptions for Lines |
| Sign-off | One named person confirms NB1 answers its hypothesis | 1 named person |

Limits on these tasks: do not change a route or the timetable; do not add a third bus type; write your topic's assumptions, not the assumptions register itself.

**Must show in the notebook.** Every step printed with its output, and File_2's structure printed after reading the saved file back.

**Which files your work changes.** File_2: every column except the depot column, the rank column and the year column.

**Where your work overlaps with or feeds another person's.**

- Your lines table is the start of the chain: Depots (Person 2) reads it, then The plan (Person 3).
- File_2 is shared by three people. Person 2 fills its depot column and Person 3 fills its rank and year columns.
- The duty re-cut re-runs the day replay in NB4, and so does Person 2's depot works test.
- If the re-cut needs extra buses, that conflicts with the assumption that the fleet stays at 2,210. If some duties still cannot finish the day after the re-cut, end-of-route top-ups cover them, which the brief allows.
- Person 4's second-city run uses your lines step on another city. The Madrid timetable feed is read today in both NB1 and NB3.

## 5. NB2a: depots

**What it is for.** It gives each line's depot, each depot's night power need against its grid connection, and a Ready, Upgrade or Critical label. The hypothesis it answers: depot power is the real bottleneck.

**Who it is for.** Person 2 (Depots).

**What is already done.** All of the above exists. Two known limits: La Elipa has held no buses since 2022 and its 20 MW connection is planned, not in service, so it is tagged Estimated; and where a depot's grid connection is not published, the label depends on which connection hypothesis is used. Of the depot works test, only the number of depots under works per year is calculated today.

**What you have to add.**

| Task | What to do | Target |
|---|---|---|
| T-017 Depot works test | For every year, calculate the depots under works, the share of buses still usable, whether displaced buses fit at other depots, whether every timetabled trip is covered, and the cost of the extra empty km. Two gaps to fill with a source or a labelled assumption: how many places a depot loses during works (to be tested at several levels), and a cost per empty km. Published capacity exists for only 2 of the 5 depots | For every year: at most 2 depots under works, at least 95 % of buses usable, 100 % of displaced buses placed, 100 % of timetabled trips covered, and a euro cost for the extra empty km |
| T-018 Solar exploration | Calculate, for each depot, whether solar panels could supply the extra power it needs, and say how daytime solar energy reaches the 23:00 to 06:00 charging window, for example with storage | A solar study table that gives, for each depot, the daytime solar energy, the night charging need and the share covered, each with a source or an evidence tag |
| T-019 NB2 depot fixes and the depots assumptions | Remove typed-in brief values from the depot part of NB2. Test, or fix and retest, every open assumption for this topic: 5 open under "nb2-depots" and 20 open under "research-depots" | NB2 runs top to bottom with no error cell and every output saved; 0 open and 0 failing assumptions for Depots |
| Sign-off | One named person confirms the depot part answers its hypothesis | 1 named person |

Limits on these tasks: do not invent a number, a missing value is a labelled assumption or a sourced value; the solar exploration is supplementary and cannot change Files 1-4; write your topic's assumptions, not the assumptions register itself.

**Which files your work changes.** File_3, and the depot column of File_2. The solar exploration changes none of the four files.

**Where your work overlaps with or feeds another person's.**

- NB2 is two notebooks, each edited directly by its owner: NB2a is yours and NB2b is Person 3's. NB2b reads the tables NB2a saves.
- You read Person 1's lines table and hand your depot table on to Person 3.
- The depot works test depends on which depots are under works in which year, and that comes from Person 3's conversion order. Two depots finish in the same year (2030), which is exactly the limit of 2.
- The depot works test re-runs the day replay in NB4, with buses at their temporary depot. Person 1's duty re-cut re-runs the same replay.
- Person 4's recipe has to name every city-specific input your depot step uses.

## 6. NB2b: roadmap

**What it is for.** It gives the order and year each line converts, scenarios S0 and S1 side by side, investment per year, CO2 avoided, the two cost checks and the value of gas buses retired early. The hypothesis it answers: 2030 is a question of cost and timing.

**Who it is for.** Person 3 (The plan).

**What is already done.** All of the above exists, including the comparison of three conversion orders. Of the three orders tested, the chosen depot-led order has the lowest S1 investment: 1,273.20 against 1,273.38 million euros. S1 costs about 1,500 euros per tonne of CO2 avoided against about 2,600 for S0. The chosen order has at most 2 depots under works in the same year. The notebook already prints the value of gas buses retired early for S1 and S0.

**What you have to add.**

| Task | What to do | Target |
|---|---|---|
| T-020 Fix the bus life assumption and state the cost checks | The 15-year bus life (AS-119) fails its test and is still used: fix or replace it, then retest. Print the two cost checks and the value of gas buses retired early for both scenarios | 0 tested orders reach 100 % by 2030 at a lower total cost; the S1 cost per tonne is below the S0 cost per tonne; the value of gas buses retired early is calculated for both scenarios |
| T-021 Faster random draws and the plan assumptions | The 1,000 random draws take 310 seconds on every run: make them reuse the parts of the model that do not change between draws. Test, or fix and retest, every open assumption for this topic: 10 open under "nb2-roadmap" and 16 open under "research-fleet" | NB2 runs top to bottom with no error cell and every output saved; 0 open and 0 failing assumptions for The plan |
| Sign-off | One named person confirms the roadmap part answers its hypothesis | 1 named person |

Limits on these tasks: do not change the conversion order to make a check pass; do not reduce the number of draws.

**Which files your work changes.** File_4, and the rank and year columns of File_2.

**Where your work overlaps with or feeds another person's.**

- NB2 is two notebooks, each edited directly by its owner: NB2a is Person 2's and NB2b is yours. NB2b reads the tables NB2a saves.
- You are last in the chain: you read Person 1's lines table and Person 2's depot table.
- Your conversion order decides which depots are under works in which year, which is what Person 2's depot works test checks.
- Person 1's duty re-cut may need extra buses, which conflicts with the assumption that the fleet stays at 2,210.
- Person 4's recipe has to name every city-specific input your cost step uses.
- The story page, the report and the pitch take their numbers from the four files once the data is frozen.

## 7. NB3: benchmark

**What it is for.** It puts Madrid next to Helsinki, Berlin, Brussels and Paris, computed with the same method, and draws lessons for Madrid.

**Who it is for.** Person 4 (Benchmark).

**What is already done.** The comparison and the lessons exist. Other cities are compared at city-average level only. Two known limits: where a city publishes no zero-emission target year (Berlin, Paris), the field stays empty; and Paris can be read as two different networks (254 or 303 lines), and the team chose 303.

**What you have to add.**

| Task | What to do | Target |
|---|---|---|
| T-022 Second-city run and the recipe | On one other city, with only the city's inputs swapped, run the lines step and the test "can every line last the day on a night charge". Write the checklist of every input a city must supply to run the depot and cost steps | Both run on 1 other city; the benchmark rows recomputed from each city's timetable feed match File_1; the recipe names every city-specific input used for Madrid's depot and cost steps |
| T-023 NB3 fixes and the benchmark assumptions | Parse each timetable feed once (today Paris is parsed twice and the Madrid feed again). Remove downloads that happen while the notebook runs. Test, or fix and retest, every open assumption for this topic: 7 open under "nb3-benchmark" and 10 open under "research-peers" | NB3 runs top to bottom with no error cell and every output saved; 0 open and 0 failing assumptions for Benchmark |
| Sign-off | One named person confirms NB3 answers its hypothesis | 1 named person |

Limits on these tasks: do not run the depot, roadmap or cost steps on the other city (if the other city does not publish its depots or grid connections, only the lines step can run there); write your topic's assumptions, not the assumptions register itself.

**Which files your work changes.** File_1.

**Where your work overlaps with or feeds another person's.**

- Benchmark runs beside the other three topics and is not in their chain.
- The second-city run uses Person 1's lines step on another city. The Madrid timetable feed is read today in both NB1 and NB3.
- The recipe names every city-specific input of Person 2's depot step and Person 3's cost step.

## 8. NB4: cross-checks and day replay

**What it is for.** It checks that the four files agree, and it replays one weekday bus by bus: battery use and depot load.

**Who it is for.** The user or an agent, working in the repository (decision D-033). NB4 is in the shared folder for reading only: the teammates do not edit it and do not run it, because running it rewrites the replay tables.

**What is already done.** The cross-checks and the day replay exist. Two known limits: unmanaged charging can run past 06:00 into the next morning; and a bus that runs short keeps running in the replay and its shortfall is recorded, with no fix applied.

**What the owner has to add.**

| Task | What to do | Target |
|---|---|---|
| T-024 NB4 fixes and the day replay speed | Remove typed-in brief values from NB4, replace the slow loops in the day replay, and test, or fix and retest, every open assumption under "nb4-simulation" (6 open) | NB4 runs top to bottom with no error cell and every output saved; 0 open and 0 failing assumptions for NB4 |
| Sign-off | One named person confirms NB4 answers its hypothesis | 1 named person |

Limit on this task: do not change what the replay measures.

After wave 4, the day replay and the cross-file checks are run again with the duty re-cut and the depot works test included, the four notebooks and the four files are rebuilt, and the frozen results are recorded (T-027). A change to a topic's logic found at that point goes back to the topic's owner.

**Which files its work changes.** None of its own. NB4 checks File_1, File_2, File_3 and File_4 against each other.

**Where its work overlaps with or feeds another person's.**

- Person 1's duty re-cut and Person 2's depot works test both re-run the day replay. The speed-up in T-024 must not change what the replay measures.
- NB4 reads all four files, so a change by any of Person 1 to 4 shows up in its cross-checks.

## 9. Where the work overlaps, in one place

| Overlap | Who | What it means |
|---|---|---|
| File_2 is filled by three people | Person 1, Person 2, Person 3 | Person 1: all columns except depot, rank and year. Person 2: the depot column. Person 3: the rank and year columns |
| NB2 is two notebooks | Person 2, Person 3 | NB2a (Person 2) and NB2b (Person 3), each edited directly by its owner. NB2b reads the tables NB2a saves |
| The chain Lines, Depots, The plan | Person 1, Person 2, Person 3 | Each topic hands the next one a table. Agree the columns of that table before both people start |
| The day replay in NB4 | Person 1, Person 2, the user or an agent (NB4) | The duty re-cut and the depot works test both re-run it |
| Depots under works per year | Person 2, Person 3 | The conversion order sets the years; the depot works test checks them. Two depots finish in 2030, the limit |
| Extra buses from the duty re-cut | Person 1, Person 3 | Conflicts with the assumption that the fleet stays at 2,210 |
| The second-city run | Person 4, Person 1 | It runs the lines step on another city |
| The recipe | Person 4, Person 2, Person 3 | It names every city-specific input of the depot and cost steps |
| The assumptions register | Everyone | Each topic's assumptions are merged into one register, which must end with 0 open and 0 failing entries. Two people must not use the same assumption ID: the merge stops on duplicate IDs |
| The data freeze | Everyone | After the freeze only the story page, the report and the pitch change, and they show only numbers from the four files |

## 10. Rules everyone follows

- Do not type a brief value or a CO2 factor as a number; read it from the settings.
- Do not edit another person's topic; agree a change to the table that passes between you.
- Edit your notebook directly. Do not run its builder script: it regenerates the notebook and overwrites your work (R-15, decision D-030).
- Everyone works in one shared Drive folder (decision D-034). You are the only editor of your own notebook and the only writer of the tables and files it saves. You may read the other notebooks; do not edit them.
- When your notebook saves a table that changed, tell the next person in the chain Lines, Depots, The plan, because their results change the next time they run.
- The folder `start_state` holds a copy of the notebooks, tables and files as they were on hand-over day. Never edit it. If something is overwritten by mistake, copy it back from there and tell the user.
- Finished work stays in the shared folder. Tell the user which task is finished; the user or an agent brings it into the repository and runs the checks.
- Do not leave "temporary", "hack" or "fix later" comments.
- The to-do outline at the top of each notebook is for its owner only. It is removed before submission, because the jury reads the notebooks as they are.
