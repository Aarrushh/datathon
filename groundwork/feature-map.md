# Feature map

> Draft written by Groundwork on 2026-11-16 from the user's decisions in P1 and P2 and from evidence in the code, at the user's direction ("you don't make up your own ideas, but you expand on my ideas", D-002). Status is the state of the code on that date.

## Overview by state and topic
<!-- The same 19 features as the table below, grouped by state (exists, partial, missing) and by the four topics of the project. -->
| Topic | Exists | Partial | Missing |
|---|---|---|---|
| Lines | F-02 Notebook NB1: lines and fleet | - | F-08 Duty re-cut study |
| Depots | F-03 Notebook NB2, depot part | F-09 Depot works test | F-10 Solar exploration |
| The plan | F-04 Notebook NB2, roadmap part | - | - |
| Benchmark | F-05 Notebook NB3: benchmark | F-11 Second-city run and recipe | - |
| Across all four topics | F-01 Evidence base; F-06 Notebook NB4: cross-checks and day replay; F-07 The four files | F-12 Assumptions register; F-13 Stage checks and sign-off; F-15 Story page; F-16 Analytical report; F-17 Pitch | F-14 Brief requirements checklist; F-18 New-person test; F-19 Team set-up |

Totals: 7 exist, 7 partial, 5 missing.

## Features
<!-- Status: exists | partial | missing | broken (adopt mode), planned (new mode). Goals: comma-separated G-xx. -->
| ID | Feature | User does | User sees | Goals | Status |
|---|---|---|---|---|---|
| F-01 | Evidence base | A team member runs the fetch and table-builder scripts | Raw public data in one folder per source, research tables, and a source list with an evidence tag on every value | G-02 | exists |
| F-02 | Notebook NB1: lines and fleet | A judge opens the executed notebook | For each of the 234 lines: daily km, peak buses, bus type, energy per bus, charging strategy and CO2 avoided; the 2025 fleet baseline | G-01, G-02 | exists |
| F-03 | Notebook NB2, depot part | A judge opens the executed notebook | Each line's depot, each depot's night power need against its grid connection, and a Ready, Upgrade or Critical label | G-01, G-02, G-04 | exists |
| F-04 | Notebook NB2, roadmap part | A judge opens the executed notebook | The order and year each line converts, scenarios S0 and S1 side by side, investment per year, CO2 avoided, the two cost checks and the value of gas buses retired early | G-01, G-02, G-04 | exists |
| F-05 | Notebook NB3: benchmark | A judge opens the executed notebook | Madrid next to Helsinki, Berlin, Brussels and Paris, computed with the same method, plus lessons for Madrid | G-01, G-05 | exists |
| F-06 | Notebook NB4: cross-checks and day replay | A judge opens the executed notebook | Checks that the four files agree, and one weekday replayed bus by bus: battery use and depot load | G-01, G-02 | exists |
| F-07 | The four files | A judge opens File_1.csv to File_4.csv | Four tables with the exact names, columns and format the brief sets | G-01 | exists |
| F-09 | Depot works test | A team member runs the test; a judge reads it in a notebook and the report | For each year: depots under works, share of buses still usable, whether displaced buses fit elsewhere, whether every timetabled trip is covered, and the cost of the extra empty km | G-04 | partial |
| F-11 | Second-city run and recipe | A judge reads it in NB3 and the report | The lines step and the night-charge test run on one other city, and a checklist of the inputs any city must supply for the depot and cost steps | G-05 | partial |
| F-12 | Assumptions register | A team member tests each assumption and updates its status; a judge reads the register in the report annex | Every assumption with its value, evidence tag, test and status; none open, none failing | G-02 | partial |
| F-13 | Stage checks and sign-off | A reviewer who did not build the stage runs its checks; one person signs off each notebook | A pass or stop verdict per stage, and a named sign-off saying the notebook answers its hypothesis | G-02 | partial |
| F-15 | Story page (the HTML visualisation) | A judge double-clicks one HTML file and steps through it with the arrow keys, or moves freely | One bus followed through its day and through the years; then its depot at night; then the city from 2026 to 2035, day through night; five chapters, one small question each, with "how we got it" (the notebook) and "what we found" (the file); how the topics connect; the brief's four required views (D-044) | G-01, G-03 | partial |
| F-16 | Analytical report | A judge reads a 3-5 page report with annexes | Method, assumptions, both scenarios compared, whether 100 % by 2030 is achievable, costs, benchmark and lessons for Madrid | G-01, G-03 | partial |
| F-17 | Pitch | A finalist team presents for five minutes | The recommended path, its critical conditions, which assumptions matter, and the investment choices | G-01, G-03 | partial |
| F-08 | Duty re-cut study | A team member runs the study; a judge reads it in a notebook and the report | Trips reassigned between buses so that every bus finishes its day, the number of duties still short, and what the change costs | G-04 | missing |
| F-10 | Solar exploration | A team member does the analysis; a judge reads it in a notebook or the report | Whether solar panels could supply the extra power the depots need | G-04 | missing |
| F-14 | Brief requirements checklist | A team member ticks every requirement of the brief for each of the 5 deliverables | One checklist per deliverable with every item marked met or not met | G-01 | missing |
| F-18 | New-person test | A person who has never seen the project goes through the presentation and explains 6 points | A yes or no on each of the 6 points in SC-11 | G-03 | missing |
| F-19 | Team set-up | The user sets up the project so that each of the 5 people knows exactly what to do; team members work at the same time | An organised folder structure, a shared GitHub repository, and a task outline per person | G-01, G-02 | missing |

## Edge cases
### F-01
- Public data change over time: the brief warns that files and feeds may be updated or withdrawn, so each download needs its date and a saved copy.
- A source needs an account or an API key: it is recorded as blocked, not used.

### F-02
- A line has no bus-supply record on the supply date: its peak buses come from the timetable instead, marked as a proxy.
- The supply date (30 Sep 2026) is a stand-in for the timetable date (18 Nov 2026).

### F-03
- La Elipa has held no buses since 2022 and its 20 MW connection is planned, not in service: it is tagged Estimated.
- A depot's grid connection is not published: the label depends on which connection hypothesis is used.

### F-04
- The 15-year bus life assumption fails its test (AS-119) and has to be fixed or replaced, then retested.
- Two depots finish in the same year (2030), which is the limit set in SC-17.

### F-05
- A city publishes no zero-emission target year (Berlin, Paris): the field stays empty.
- Paris can be read as two different networks (254 or 303 lines); the team chose 303.

### F-06
- Unmanaged charging can run past 06:00 into the next morning.
- A bus that runs short keeps running in the replay and its shortfall is recorded; no fix is applied.

### F-07
- A file has a wrong name, an extra column or a different decimal format: the brief evaluates only the exact four files.

### F-08
- Some duties still cannot finish the day after the re-cut: end-of-route top-ups cover them, which the brief allows.
- The re-cut needs extra buses, which conflicts with the assumption that the fleet stays at 2,210.

### F-09
- There is no data on how many parking places a depot loses during works: it has to be an assumption tested at several levels.
- Published capacity exists for only 2 of the 5 depots, and no cost per empty km exists in the project.

### F-10
- Solar panels produce during the day, but the buses charge from 23:00 to 06:00: the analysis has to say how daytime energy reaches the night, for example with storage.
- The brief does not mention solar, so it can only be a supplementary analysis outside the four files.

### F-11
- The other city does not publish its depots or grid connections: only the lines step can run there.

### F-12
- 96 of 167 assumptions are still open, with 10 days to the deadline.
- Two builders use the same assumption ID: the register merge stops on duplicate IDs.

### F-13
- The check scripts print results and never stop with an error, so a failed check can be missed if nobody reads the output.
- The person who built a stage must not be the one who checks it.

### F-14
- The organisers send out a newer version of the brief: the checklist has to be redone against it.

### F-15
- The jury does not run code: each of the four required views must also be visible as a static image.
- The viewer has no internet connection: the base map and chart libraries may not load.
- The page must show exactly the data of the four files, nothing recalculated.

### F-16
- The report runs over 5 pages: only references and annexes are outside the limit.

### F-17
- Only finalist teams present, and the pitch is limited to five minutes.

### F-18
- The test person already knows the project: the test does not count.

### F-19
- The notebooks are generated by builder scripts: a hand edit to a notebook is overwritten at the next build.
- Four data files are larger than 81 MB and two are over 100 MB, which GitHub refuses.
- Several people change the same file at the same time.

## Glossary
<!-- One name per concept. "Don't call it": other names, comma-separated, or "-" if none. -->
| Term | Meaning | Don't call it |
|---|---|---|
| File | One of the four mandatory CSV outputs, File_1 to File_4: "what we found" | data set, dataset |
| Notebook | One of the four Colab notebooks, NB1 to NB4: "how we got it" | - |
| Topic | One of the four subjects of the story page: lines, depots, the plan, benchmark | - |
| Depot | A site where buses park and charge overnight; the brief lists five | bus station, charging station |
| Duty | One bus's full day of work: the trips it runs between leaving and returning to the depot | block, vehicle block |
| Peak buses | The most buses a line has out at the same moment | - |
| Managed charging | Night charging spread over the 7 hours from 23:00 to 06:00, which lowers the depot's peak power | smart charging |
| S0 | Scenario 0: carry on at the 2021-2025 pace, adjusted for known purchases | - |
| S1 | Scenario 1: 100 % zero-emission by 2030 | - |
| Stage | One of the four build stages of the pipeline, A to D, each with its own independent check | - |
| Assumptions register | The single table of every assumption, with its value, evidence tag, test and status | - |
