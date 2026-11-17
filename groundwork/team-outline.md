# Team outline: who produces what

> Written on 2026-11-17 at the user's request, outside the Groundwork phases. **This is not phase P9.** It has no gate behind it, and Groundwork's status stays at P8 (the understanding gate is not passed). It is built only from documents the user already confirmed: `feature-map.md`, `vision.md`, `audit.md`, `architecture.md`, `rules.md` and `verification.md`. Where a decision has not been made, it says so instead of guessing.

Deadline: 26 November 2026 at midnight. Team: the user plus 4 people.

## The split

The user's rule: "Each person will be assigned a notebook and an output files with clear deliberables of what they have to show and produce."

| Owner | Topic | Notebook part | File | Folder (target) |
|---|---|---|---|---|
| Person 1: *name needed* | Lines | NB1 | File_2 (all columns except depot, rank and year) | `pipeline/analysis/lines/` |
| Person 2: *name needed* | Depots | NB2, depot part | File_3 (and the depot column of File_2) | `pipeline/analysis/depots/` |
| Person 3: *name needed* | The plan | NB2, roadmap part | File_4 (and the rank and year columns of File_2) | `pipeline/analysis/plan/` |
| Person 4: *name needed* | Benchmark | NB3 | File_1 | `pipeline/analysis/benchmark/` |
| The user | Set-up first, then the story page | - | - | `pipeline/run/`, then `pipeline/deliverables/page/` |

The order the topics depend on each other: Lines first, then Depots, then The plan. Benchmark runs beside them. Each topic hands the next one a table, so the columns of that table have to be agreed before both people start.

## Person 1: Lines (NB1, File_2)

**Already exists:** NB1 works out, for each of the 234 lines, daily km, peak buses, bus type, energy per bus, charging strategy and CO2 avoided, plus the 2025 fleet baseline (F-02).

**To produce:**
1. **Duty re-cut study (F-08, missing).** Reassign trips between buses so that every bus finishes its day. Today 93 of 2,098 duties run short in S1 2030 and no fix is calculated. Show the number of duties still short after the re-cut and what the change costs (extra buses, extra empty km). Target: 0 duties short in every year 2026-2035 (SC-14). Proof: V-09.
2. **Close the assumptions for this topic.** 10 open under "nb1-lines" and 12 open under "src-madrid" in the register. Each one tested, or fixed and retested (SC-02, SC-05).
3. **Notebook fixes from the audit.** No typed-in brief values (A-01); no downloading while the notebook runs (A-14); the Colab folder must not be fixed to one Drive (A-26).
4. **Sign-off.** One named person confirms NB1 answers its hypothesis: range is not what limits electrification (SC-04).

**Must show in the notebook:** every step printed with its output, and File_2's structure printed after reading the saved file back.

## Person 2: Depots (NB2 depot part, File_3)

**Already exists:** each line's depot, each depot's night power need against its grid connection, and the Ready, Upgrade or Critical label (F-03).

**To produce:**
1. **Depot works test (F-09, partial).** For every year: depots under works, share of buses still usable, whether displaced buses fit at other depots, whether every timetabled trip is still covered, and the cost of the extra empty km. Targets: at most 2 depots under works in the same year (SC-17), at least 95 % of buses usable (SC-15), 100 % of displaced buses placed and 100 % of trips covered (SC-18), the cost stated (SC-19). Proof: V-10. Two gaps to fill with a source or a labelled assumption: how many places a depot loses during works, and a cost per empty km.
2. **Solar exploration (F-10, missing).** Whether solar panels could supply the extra power the depots need. It has to say how daytime solar energy reaches the 23:00-06:00 charging window. Supplementary only: it cannot change Files 1-4. Proof: V-11. *Not decided: whether this goes in the notebook, the report, or both.*
3. **Close the assumptions for this topic.** 5 open under "nb2-depots" and 20 open under "research-depots".
4. **Notebook fixes from the audit.** NB2 is written by two builders today (A-15): the depot part has to become its own builder.
5. **Sign-off** for the depot part: depot power is the real bottleneck (SC-04).

## Person 3: The plan (NB2 roadmap part, File_4)

**Already exists:** the order and year each line converts, scenarios S0 and S1, investment per year, CO2 avoided, the comparison of three conversion orders, and the value of gas buses retired early (F-04).

**To produce:**
1. **Fix the failing assumption.** The 15-year bus life (AS-119) fails its test and is still used. Fix or replace it, then retest (SC-05).
2. **The two cost checks, stated clearly.** No tested order reaches 100 % by 2030 at a lower total cost (SC-12); S1 costs less per tonne of CO2 avoided than S0 (SC-13); the value of gas buses retired early for both scenarios (SC-16). Proof: V-06.
3. **Close the assumptions for this topic.** 10 open under "nb2-roadmap" and 16 open under "research-fleet".
4. **Notebook fixes from the audit.** The roadmap part becomes its own builder (A-15); the 1,000 random draws take 310 seconds on every run (A-18).
5. **Sign-off** for the roadmap part: 2030 is a question of cost and timing (SC-04).

## Person 4: Benchmark (NB3, File_1)

**Already exists:** Madrid next to Helsinki, Berlin, Brussels and Paris, computed with the same method, and lessons for Madrid (F-05).

**To produce:**
1. **Second-city run (F-11, partial).** On one other city, run the lines step and the test "can every line last the day on a night charge" (SC-20). Today other cities are compared at city-average level only. Proof: V-07.
2. **The recipe (F-11).** A checklist of every input a city must supply to run the depot and cost steps (SC-21). Proof: V-08.
3. **Close the assumptions for this topic.** 7 open under "nb3-benchmark" and 10 open under "research-peers".
4. **Notebook fixes from the audit.** The Paris feed is parsed twice and the Madrid feed again (A-19); no downloading while the notebook runs (A-14).
5. **Sign-off** for NB3 (SC-04).

## The user: set-up, then the story page

**Set-up (F-19, missing), before the others start:**
1. The shared GitHub repository. Two data files are over GitHub's 100 MB limit, so that needs a decision first.
2. The folder structure in `structure-summary.md`.
3. A requirements file listing the packages (A-28).
4. This outline, with names filled in.

**Story page (F-15, partial), after the data is frozen:**
- Opens on a black outline of the city, then the title (SC-06).
- Introduces the four topics, each with "how we got it" and "what we found" (SC-07), and how they connect (SC-08).
- Then the simulation from 2026 to 2035, day through night (SC-09), showing how each topic feeds it (SC-10).
- Keeps the brief's four required views, each also visible as a static image.
- Shows only numbers from the four files; calculates none (rule R-05). Proofs: V-15, V-16.

## Needs an owner: not decided yet

Nobody is assigned to these. Each one is in the confirmed plan.

| Work | Feature | What it is |
|---|---|---|
| NB4: cross-checks and day replay | F-06 | Checks the four files agree and replays one weekday. The duty re-cut and the depot works test both re-run it. 6 open assumptions under "nb4-simulation" |
| Shared helpers and settings | F-01 | One copy of each helper and one settings file, so the four topics stop copying code (A-01, A-03) |
| The assumptions register | F-12 | One script that merges every topic's assumptions; zero open and zero failing at the end. 96 open and 1 failing today |
| Checks and the verify command | F-13 | The independent checks, the quick mode, and the sign-off record |
| Brief requirements checklist | F-14 | Every requirement of the brief, per deliverable, ticked off (SC-01) |
| Analytical report | F-16 | 3-5 pages plus annexes; a draft exists; its numbers are typed by hand today (A-12) |
| Pitch | F-17 | Five minutes; a deck exists; some numbers are typed in (A-11) |
| New-person test | F-18 | One person who has never seen the project explains 6 points. The user said on 2026-11-17 that it "doesn't have to be something formal" |
| Clean-up | A-06 to A-09 | Delete the retired builder, the stray files and the one-off scripts |

## Decisions still open

1. The four names.
2. An owner for each row in the table above.
3. The date the data is frozen, after which only the page, report and pitch change.
4. Whether the folders are reorganised before submission or after. Moving them breaks the paths in about 85 scripts until each is updated.
5. Where the solar exploration is shown: notebook, report, or both.
6. How the two files over 100 MB are handled for GitHub.

## Rules everyone follows

The 16 rules are in `rules.md`. The ones that matter most day to day:
- Do not type a brief value or a CO2 factor as a number; read it from the settings (R-01).
- Do not edit another person's topic folder; agree a change to the table that passes between you (R-09).
- Edit your notebook directly. Do not run its builder script: it regenerates the notebook and overwrites your work (R-15, decision D-030).
- Do not leave "temporary", "hack" or "fix later" comments (R-16).
