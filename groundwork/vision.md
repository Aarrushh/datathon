# Vision

## Problem
How do we move EMT Madrid's bus fleet to zero-emission in the way that is most cost-optimal, most convenient for the people of Madrid, and most efficient to actually install and roll out? And how do we join all of those aspects together and present them clearly and concisely, as a simulation and presentation that shows the transition happening in real time through the years?

We are creating this for Kearney, a consulting group, in the IE Sustainability Datathon, and it is for the Madrid government and EMT. We are also trying to build a framework or model that is reproducible in other major cities around Europe.

Today, without this plan: at the end of 2025, 462 of EMT's 2,210 buses were zero-emission (20.9 %) and the rest run on gas. At the 2021-2025 pace, about 77 buses a year are converted.

## Users
- **Kearney** set the challenge.
- **The Madrid government and EMT** are who the plan is for.
- **The datathon jury** judges it. They read the submitted files as they are, without running any code.
- **Scoring:** technical work plus the BI visualisation counts 50 %; the analytical report plus the pitch counts 50 %.
- **Submission format:** executed notebooks (.ipynb) with outputs saved, File_1.csv to File_4.csv, one self-contained HTML file, a 3-5 page report, and a five-minute pitch for finalist teams.
- **Other major European cities** are future users of the framework.

## Goals
| ID | Goal |
|---|---|
| G-01 | All deliverables are met |
| G-02 | The data analysis is flawless |
| G-03 | The data visualisation and story is pristine |
| G-04 | The plan is the most cost-optimal, convenient for the people, and efficient to install and transition |
| G-05 | The framework or model is reproducible in other major cities around Europe |

## Success criteria
<!-- Target must contain a number, or start with "Pass:" followed by a clear pass/fail check. -->
| ID | Goal | Criterion | Measure | Target |
|---|---|---|---|---|
| SC-01 | G-01 | Every requirement in the brief is checked off for each deliverable, including formatting and specific requirements | A checklist of the brief's requirements, one list per deliverable, each item marked met or not met | 100 % of the brief's requirements are checked off for each of the 5 deliverables |
| SC-02 | G-02 | Every assumption is tested | Number of entries marked "open" in the assumptions register | 0 open assumptions (on 2026-11-16: 96) |
| SC-03 | G-02 | All checks pass | Gate verdicts and the cross-checks between the four files | 4 of 4 gates pass and 0 checks fail |
| SC-04 | G-02 | A person has checked that each notebook answers the hypothesis it was testing | Named sign-off per notebook | 4 of 4 notebooks signed off by 1 person each |
| SC-05 | G-02 | A failed assumption is fixed or replaced, then retested | Number of entries marked "tested-fails" in the assumptions register | 0 failing assumptions (on 2026-11-16: 1) |
| SC-06 | G-03 | The page opens on one bus, then brings in the title text (changed by D-044; before: a black outline of the whole city) | Open the HTML file and look at the first screen | Pass: the first thing shown is one bus on its route with its battery level, followed by the title text, before any other data |
| SC-07 | G-03 | Each topic (lines, depots, the plan, benchmark) is introduced with "how we got it" (the notebook) and "what we found" (the file) | Count of topics introduced with both parts | 4 of 4 topics introduced with both parts |
| SC-08 | G-03 | The page explains how the topics connect to each other | Count of topics shown connected to at least one other | 4 of 4 topics shown connected |
| SC-09 | G-03 | After the explanation, the simulation runs the city from 2026 to 2035, day through night | Years and hours covered by the simulation | All 10 years (2026-2035) and a full 24-hour day are shown |
| SC-10 | G-03 | During the simulation, the viewer sees how each topic feeds into it | Count of topics visibly linked to the simulation | 4 of 4 topics visibly linked to the simulation |
| SC-11 | G-03 | A person with no understanding of the project understands it after going through the presentation | Show it to a person who has never seen the project, then ask them to explain 6 points: (1) what the four files are; (2) what the four notebooks are; (3) which assumptions were made and why each analysis technique was the right one; (4) how the files connect together; (5) how the research report fits with everything; (6) the framework: built on the given parameters, tested on Madrid, and how it could apply to other cities | 1 new person explains 6 of 6 points |
| SC-12 | G-04 | The plan is the cheapest way to reach the target among the conversion orders tested | Total 2026-2035 investment of each tested order | 0 tested orders reach 100 % by 2030 at a lower total cost |
| SC-13 | G-04 | The plan gives better value per euro than carrying on at today's pace | Cost per tonne of CO2 avoided, S1 against S0 | S1 cost per tonne is below S0 cost per tonne (on 2026-11-16: about 1,500 against 2,600 euros) |
| SC-14 | G-04 | Convenient for the people: every bus finishes its day | Number of bus duties flagged as running short of battery in the day simulation, S1, each year 2026-2035 | 0 duties run short of battery (on 2026-11-16: 93 of 2,098 in 2030) |
| SC-15 | G-04 | Buses stay usable while depots are under works | Share of buses that remain usable in each year with depot works | At least 95 % of buses usable in every year |
| SC-16 | G-04 | The money lost by scrapping gas buses early to reach 2030 is known and shown | Euro value of gas buses retired before the end of their life, S1 against S0 | Pass: the report states this euro figure for both scenarios |
| SC-17 | G-04 | Few depots are under works at the same time | Largest number of depots under works in the same year | At most 2 depots under works in the same year |
| SC-18 | G-04 | Displaced buses fit in the other depots and the service still holds during works | Places available at other depots for displaced buses; timetabled trips covered when the day replay is re-run with buses at their temporary depot | 100 % of displaced buses have a place and 100 % of timetabled trips are covered |
| SC-19 | G-04 | The cost of moving buses during depot works is known | Extra empty km during works, priced per km, plus any extra buses | Pass: the report states the euro cost of the extra empty km |
| SC-20 | G-05 | The first thesis step runs on another city with only the city's inputs swapped: the lines step and the test "can every line last the day on a night charge" | Count of other cities where both run | 1 other city |
| SC-21 | G-05 | A recipe lists exactly which inputs a city must supply to run the depot and cost steps | Checklist of city-specific inputs, shown in a notebook or the report | Pass: the checklist names every city-specific input used for Madrid's depot and cost steps |
| SC-22 | G-03 | One bus can be followed through its day and through the years (D-044) | Pick one bus (one duty of one line) on the page and move the year control | All 10 years (2026-2035) show that bus's technology, depot and battery level at the end of its day |
| SC-23 | G-03 | The page has three levels the viewer can move between: bus, depot, city (D-044) | Count of levels reachable by zooming out from the bus, and back | 3 of 3 levels |
| SC-24 | G-03 | The problem is shown as small questions, stepped through like slides (D-044) | Count of chapters reached with the arrow keys, each showing one question, its answer, and the notebook section and file it comes from | 5 of 5 chapters |
| SC-25 | G-02, G-03 | The same small questions are visible in the notebooks (D-044) | Number of the five notebooks with no chart saved in their outputs | 0 notebooks without a chart (on 2026-11-23: 3, NB1, NB2a and NB2b) |

## Non-goals
| ID | Non-goal | Why |
|---|---|---|
| NG-01 | Adding a third, longer-battery bus type for the lines that do not last the day | The brief fixes two bus types for the mandatory files; the user chose re-cutting the duties instead (D-005) |
| NG-02 | Finding what EMT paid per bus and comparing bus makers | "I guess we don't have to find the model of the bus then since we have place holders with standard and 300km range and 240km" |
| NG-03 | A check that the busiest lines convert early | "the passenger density and stuff do not matter as long as the buses are being replaced during off hours and the batteries last the whole day for all buses" (D-004) |
| NG-04 | Running the full framework (depots, roadmap and cost) end to end on a second city | The user chose proof C: the first thesis step on one other city plus a recipe (D-007); much of a second city's depot and cost data is not published |

## Constraints
- **Deadline:** 26 November 2026 at midnight ("The deadline is Nov 26 at midnight").
- **Team:** the user plus 4 other people ("there are 4 people working on this after me").
- **Order of work:** "I first have to set up the whole project which outlines exactly what each person has to do. Then I will do the presentation and actual presentation ui and mapping after all data is done and frozen and the report is being written."
- **Required tools and formats (from the brief):** Google Colab notebooks submitted as executed .ipynb files; four CSV files in UTF-8 with exact names; one self-contained HTML file; a 3-5 page report; a five-minute pitch.
- **Data access:** publicly accessible sources only; no accounts, API keys or log-ins (AGENTS.md:44).
- **Language:** Python 3.12 (pipeline/.venv/pyvenv.cfg).
- **Money and compute:** not stated by the user.

## Quality bar
- **Accuracy:** 0 failing checks, 0 open assumptions and 0 failing assumptions (SC-02, SC-03, SC-05). Every value carries an evidence tag: V verified, D derived, P proxy or A assumption (AGENTS.md:33-35).
- **Fixed parameters:** the mandatory files use only the brief's values: 1.30 / 1.85 kWh per km, 300 / 240 km range, 100 kW chargers, 23:00-06:00 charging, 90 % efficiency, 365 days, 615,000 / 800,000 euros (AGENTS.md:36-38).
- **Reproducibility:** each of the 4 notebooks runs top to bottom on Google Colab from publicly accessible sources, with every output saved and visible, because the jury reads them without running code (brief section 5.1).
- **Reliability:** the HTML opens by double-click in a standard browser with no account, licence or installation, and shows exactly the data of Files 1-4 (brief section 5.3).
- **Human review:** 4 of 4 notebooks signed off by 1 person each (SC-04).
- **Speed:** no speed target was set by the user.

## Where current code disagrees
Checked on 2026-11-16 against the code and its outputs.

**Works against the vision today:**
- **SC-02 open assumptions.** 96 of 167 register entries are still "open" (pipeline/gates/assumptions_register.csv).
- **SC-05 failing assumption.** AS-119, bus service life of 15 years, is "tested-fails" and still used (pipeline/scripts/nb2_roadmap_build.py:165).
- **SC-14 every bus finishes its day.** 93 of 2,098 duties run short in S1 2030 (pipeline/scripts/nb4_text.md:4). The simulation applies no fix: "No terminal charging, no bus swap" (pipeline/scripts/nb4_build.py:350). Re-cutting the duties is not calculated anywhere.
- **SC-06 to SC-10 the page.** Today's page opens with a headline and the live map, with an optional "Play story" button (pipeline/presentation/template.html:179,197,208). It does not open on a city outline, and it has no introduction of the four topics with "how we got it" and "what we found".
- **SC-04 sign-off.** No record of a person signing off a notebook was found in pipeline/gates/, pipeline/codex/README.md or pipeline/report/report_body.md.
- **SC-15, SC-18, SC-19 depot works.** No calculation tests whether buses stay usable or the service holds while a depot is under works, and no cost per empty km exists in pipeline/research/unit_costs.csv. Published depot capacity exists for 2 of 5 depots (pipeline/research/depots.csv).
- **SC-20, SC-21 other cities.** NB3 compares peer cities at city-average level only (pipeline/scripts/nb3_build.py:394-400); the line-by-line night-charge test runs on Madrid only, and no recipe of city inputs exists.
- **Solar.** No calculation asks whether solar could cover a depot's power gap; solar appears only in research notes (pipeline/scripts/rf_build_tables.py:755).
- **Checks.** The 27 check scripts print results and never exit with an error, so "all checks pass" (SC-03) depends on someone reading the output (pipeline/scripts/check_C_files.py:16-17).

**Already in line with the vision today:**
- **SC-03 gates.** All four gate verdicts pass (pipeline/gates/GATE_A.verdict.json:2).
- **SC-12 cheapest tested order.** Of the three orders tested, the chosen depot-led order has the lowest S1 investment: 1,273.20 against 1,273.38 million euros (pipeline/handoff/ranking_comparison.csv).
- **SC-13 value per euro.** S1 costs about 1,500 euros per tonne of CO2 avoided against about 2,600 for S0 (pipeline/files/File_4.csv).
- **SC-16 early scrapping.** The notebook already prints the value of gas buses retired early for S1 and S0 (pipeline/scripts/nb2_roadmap_build.py:998). Whether the report states it was not checked.
- **SC-17 depots under works.** The chosen order has at most 2 depots under works in the same year (pipeline/handoff/ranking_comparison.csv).
- **SC-09 years and day.** File 4 covers 2026-2035 (pipeline/scripts/nb2_roadmap_build.py:158) and NB4 replays a full weekday (pipeline/scripts/nb4_build.py:398).

**Not checked:** SC-01 (every brief requirement per deliverable) and SC-11 (a new person explains 6 points) need a checklist and a test person; neither exists yet.
