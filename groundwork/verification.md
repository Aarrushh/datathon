# Verification

> What proves the project works. Agents are judged by this evidence, not by reading their code.
>
> Draft written by Groundwork on 2026-11-17 from the features, success criteria and rules the user confirmed. Most commands name scripts that do not exist yet; the plan turns each one into a task. Nothing here is final until the user confirms it at the bottom.

## Proofs
<!--
Covers:     the features (F-xx) and success criteria (SC-xx) this proof is for, comma-separated.
Proof type: unit-test | property-test | smoke-run | golden-output | data-contract | screenshot | manual
Command:    the exact command that runs it. "-" only for a proof that is not automated.
Automated:  yes | no. Every feature needs at least one "yes".
-->
| ID | Covers | Proof type | What it proves | Command | Automated |
|---|---|---|---|---|---|
| V-01 | F-01 | data-contract | Every raw download exists, is not empty and matches its saved checksum; every evidence table has its expected columns, and every row has a source and an evidence tag | `python pipeline/checks/check_evidence.py` | yes |
| V-02 | F-01 | unit-test | Each shared helper (distance, checksum, PDF and HTML to text, reading and writing tables) returns the expected result on a fixed input | `python pipeline/run/tool.py pytest pipeline/tests -q` | yes |
| V-03 | F-02, F-03, F-04, F-05, F-06 | smoke-run | Each of the four notebooks is rebuilt and runs from top to bottom with no error cell and every output saved | `python pipeline/run/rebuild_all.py --notebooks` | yes |
| V-04 | F-07, SC-01 | data-contract | File_1 to File_4 have the exact names, columns, value types, format and row counts the brief sets | `python pipeline/checks/check_files.py` | yes |
| V-05 | F-02, F-03, F-04, F-06, SC-03 | golden-output | An independent recomputation of line km, energy, depot power and the cross-file identities matches the four files within a stated tolerance; 4 of 4 stage verdicts pass and 0 checks fail | `python pipeline/checks/check_stages.py` | yes |
| V-06 | F-04, SC-12, SC-13, SC-16 | golden-output | No tested conversion order reaches 100 % by 2030 at a lower total cost; the S1 cost per tonne is below the S0 cost per tonne; the value of gas buses retired early is calculated for both scenarios | `python pipeline/checks/check_cost.py` | yes |
| V-07 | F-05, F-11, SC-20 | golden-output | The benchmark rows recomputed from each city's timetable feed match File_1, and the lines step and the night-charge test ran on 1 other city | `python pipeline/checks/check_benchmark.py` | yes |
| V-08 | F-11, SC-21 | data-contract | The recipe exists and names every city-specific input that the depot and cost steps read from the settings | `python pipeline/checks/check_recipe.py` | yes |
| V-09 | F-08, SC-14 | golden-output | After the re-cut, the day replay shows 0 duties short of battery in S1 for every year from 2026 to 2035, and every timetabled trip is still run by exactly one bus | `python pipeline/checks/check_duty_recut.py` | yes |
| V-10 | F-09, SC-15, SC-17, SC-18, SC-19 | data-contract | For every year: at most 2 depots under works, at least 95 % of buses usable, 100 % of displaced buses placed, 100 % of timetabled trips covered, and a euro cost for the extra empty km | `python pipeline/checks/check_depot_works.py` | yes |
| V-11 | F-10 | data-contract | The solar study table exists and gives, for each depot, the daytime solar energy, the night charging need and the share covered, each with a source or an evidence tag | `python pipeline/checks/check_solar.py` | yes |
| V-12 | F-12, SC-02, SC-05 | data-contract | The register has 0 open and 0 failing entries, no repeated ID, and every tested entry names the script, notebook or file that tested it | `python pipeline/checks/check_register.py` | yes |
| V-13 | F-13, SC-04 | data-contract | The sign-off record lists 4 of 4 notebooks, each with one named person and the hypothesis the notebook answers | `python pipeline/checks/check_signoff.py` | yes |
| V-14 | F-14, SC-01 | data-contract | The brief checklist holds every requirement for each of the 5 deliverables, and 100 % are marked met | `python pipeline/checks/check_brief_checklist.py` | yes |
| V-15 | F-15, SC-06, SC-07, SC-08, SC-09, SC-10, SC-22, SC-23, SC-24 | screenshot | A script opens the HTML file and saves a picture of the opening bus and title, the same bus in 2026, in its conversion year and in 2035, the depot level at night, the city level in 2026 and in 2035 by day and by night, each of the six question chapters, and, from the BI page, the brief's four required views and the four files | `python pipeline/checks/shoot_page.py` | yes |
| V-16 | F-15, F-16, F-17 | golden-output | Every number shown in the story page, the report and the pitch equals the value in the four files or the analysis tables | `python pipeline/checks/check_numbers_shown.py` | yes |
| V-17 | F-16 | data-contract | The report PDF is produced by a script, its body is 3 to 5 pages before the annexes, and it has every section the brief lists | `python pipeline/checks/check_report.py` | yes |
| V-18 | F-18 | data-contract | The new-person test record exists, with the person's name, the date and a yes or no on each of the 6 points | `python pipeline/checks/check_new_person_test.py` | yes |
| V-19 | F-18, SC-11 | manual | 1 person who has never seen the project goes through the presentation and explains 6 of 6 points | - | no |
| V-20 | F-19 | smoke-run | On a fresh copy of the repository, the packages install from the requirements file and the one rebuild command runs every step in order without error | `python pipeline/run/rebuild_all.py` | yes |
| V-21 | F-02, F-03, F-04, SC-25 | unit-test | Each of the five executed notebooks has at least one chart saved in its outputs | `python pipeline/run/tool.py pytest pipeline/tests/test_notebook_charts.py -q` | yes |

## Verify command
<!--
Keep all six rows, in this order. Command: the exact command, or "skip: <reason>".
lint, tests and smoke cannot be skipped.
-->
| Step | Stage | Command |
|---|---|---|
| 1 | format | `python pipeline/run/tool.py ruff format --check pipeline` |
| 2 | lint | `python groundwork/tools/lint_all.py` |
| 3 | types | skip: the code is notebook builders and scripts without type annotations, and adding a type checker does not fit before the 26 November deadline |
| 4 | imports | `python pipeline/run/tool.py lint-imports` |
| 5 | tests | `python pipeline/run/tool.py pytest pipeline/tests -q` |
| 6 | smoke | `python pipeline/checks/run_proofs.py` |

## The one command
<!-- The single command that runs every stage above, in backticks. P10 generates the script behind it. -->
`python pipeline/run/verify.py`

**Quick mode (the user's decision, D-010):** `python pipeline/run/verify.py --quick` runs the format, lint, imports and tests stages, and only the proofs for the folders the person changed. The full command without `--quick` runs everything and is the one that counts before the data is frozen and before submission.

**What a failed run means (the user's words):** "the ai just tells them to look over what went wrong". The work is not accepted until the command passes; the failure message says what went wrong and what to do instead, and it goes back to the person or agent who made the change.

## Confirmed by you
- [x] I chose every proof, and I know what a failing verify run means
