# Submission list and final check (T-032)

Checked on 2026-11-24 on branch `gw/integration` (base commit `c921e10`, after the T-027 freeze, T-040 and T-030), with the project Python (`pipeline/.venv`). This file lists what the brief asks us to submit, where each piece is, what the brief checklist now marks met and on what evidence, and what still fails and why.

## What the brief asks for, and where it is

| Deliverable (brief section 5) | What to submit | Where it is in the repository | State |
|---|---|---|---|
| 1. Code files (5.1) | The notebooks as `.ipynb`, already executed, every output saved and visible | `pipeline/analysis/notebooks/NB1_lines_fleet.ipynb`, `NB2a_depots.ipynb`, `NB2b_roadmap.ipynb`, `NB3_benchmark.ipynb`, `NB4_integration_sim.ipynb` | Committed and executed. V-03 passes: every code cell runs top to bottom with no error cell. V-21 passes: each notebook saves at least one chart. The owner to-do outline cell is gone from all five (D-043): no notebook contains "OWNER TO-DO". Format gaps are listed below (Q-175). |
| 2. Output datasets (5.2) | `File_1.csv` to `File_4.csv`, exact names, UTF-8, comma, decimal point | `pipeline/analysis/files/File_1.csv`, `File_2.csv`, `File_3.csv`, `File_4.csv` | Committed. V-04 passes. Every V-05 recomputation and identity line passes (see V-05 below). |
| 3. BI visualisation (5.3) | One self-contained interactive HTML file | `pipeline/output/Madrid_Simulation.html`, built by `pipeline/deliverables/page/build_simulation.py` | The current page (T-028 draft) is one file with Files 1-4 embedded and nothing loaded from outside. It has views (i) to (iv), the readiness legend and the evidenced/estimated marks. D-044 replaces it with the three-level page (T-039), which is not built yet and comes after this freeze. |
| 4. Analytical report (5.4) | A 3 to 5 page report, appendices excluded | The user writes it (T-029). The old draft is `pipeline/deliverables/report/Analytical_Report_draft.pdf` (with `.md`, `.html`, `report_body.md`, `build_report.py`) | Not done: it is the user's. |
| 5. Final presentation (5.5) | A five-minute pitch | `pipeline/deliverables/pitch/pitch_deck.html` (outline `pitch_outline.md`, built by `build_deck.py`) | T-030 draft, timed 0:00 to 5:00. The user works on it next, and D-044 point 7 makes it follow the five questions (T-041). |

Also in the project but not submitted: `EMT_lines_buses1.ipynb` at the project root is the original starting notebook from the first snapshot. It is not one of the five submitted notebooks.

Where data that cannot be downloaded from a public link must be submitted with the notebooks (brief 5.1), the frozen raw copies are in `pipeline/evidence/data_raw/`, listed in `SOURCES.csv`.

## Before submitting (needs a person)
1. **Download from Colab.** The brief asks for `.ipynb` files downloaded from Colab, already executed. The notebooks here were executed locally with `rebuild_all.py --notebooks`.
2. **Sign-offs** (V-13): `pipeline/checks/signoff.csv` has no name and no date for NB1 to NB4. A sign-off needs a person, and no agent signs for anyone.
3. **New-person test** (V-18, V-19, T-031): `pipeline/checks/new_person_test.md` does not exist. It needs a person who has never seen the project.
4. **The report** (T-029) is the user's to write. Deliverable 4, five rows of deliverable 2 and two rows of deliverable 3 wait on it.
5. **The page** (T-039, D-044) and the pitch's move to the five questions (T-041) come after this freeze.

## The brief checklist (V-14)
`pipeline/checks/brief_checklist.csv` was updated by T-032. The file that `check_brief_checklist.py` reads is the `.csv`; T-032's "May touch" names it `brief_checklist.md`. A row is marked met only where a committed file shows it, and the row names that file. A proof is named only when it passes today. Rows whose only independent proof would be V-05 name the notebook print-out and the files instead, and their note says so. V-03 is not named as a proof, though it passes. V-14 runs every proof it names, and V-03 re-executes the five notebooks in place, so naming it would rewrite the committed notebooks on every `verify.py` run. The rows that rest on it (D1-07, D2-03, D2-30) name the executed notebooks, and their note gives the V-03 result.

| Deliverable | Met | Not met, and why |
|---|---|---|
| 1. Code | 2 of 7 (D1-06 no keys, D1-07 executed with outputs) | D1-01 consecutive code cells, D1-03 NB1 cell 60 has no output, D1-04 the read-back is not the final cell (all Q-175); D1-02 V-20 fails (Q-174, Q-172); D1-05 V-01 fails (Q-172) |
| 2. Output files | 26 of 31 | D2-02, D2-18, D2-22, D2-24, D2-25: each needs the report (T-029) |
| 3. BI visualisation | 8 of 10 | D3-04, D3-05: the static captures in a report appendix (T-029) |
| 4. Report | 0 of 7 | the report (T-029) is the user's |
| 5. Pitch | 1 of 2 | D5-02: the five-minute delivery by the team, rehearsed to time (V-19 not done) |

## Result of the final check

### `python pipeline/run/verify.py` (full)
Ended `VERIFY: FAIL` (exit code 1).

| Step | Result |
|---|---|
| plan-lock | PASS |
| format | PASS |
| lint | PASS (153 existing violations, within the baseline) |
| types | SKIP (as configured) |
| imports | PASS |
| tests | FAIL: 2 failed, 239 passed. `test_settings.py::test_settings_hold_exactly_the_agreed_names` fails because `SOLAR_STORAGE_EFF` is not in the list (Q-171, open). `test_colab_package.py::test_open_assumptions_table_lists_only_open_or_failing_rows_of_the_owner` fails with "no open rows found for nb4-simulation" now that V-12 has no open entry (Q-173, open). |
| smoke (`run_proofs.py`) | FAIL: 18 proofs run, 8 failed, 2 slow not run (V-03, V-20) |

### `python pipeline/checks/run_proofs.py --require-all`
Ended with exit code 1: 20 commands run, 9 failed, 0 not built, 0 slow left out.

| Proof | Result | Why |
|---|---|---|
| V-01 evidence tables | FAIL | 100 passed, 44 failed. `SOURCES.csv` checksums of the 5 press pages fail, and 24 evidence tables have no source or evidence-tag column (for example `supply_daily_summary_2026.csv`, `depot_load_curve_hourly.csv`; `wikipedia_line_infobox.csv` has no tag column). No open task may write `pipeline/evidence/`: Q-172, open. |
| V-02 tests | FAIL | the same 2 tests as above (Q-171, Q-173) |
| V-03 rebuild notebooks | PASS | the five notebooks run top to bottom |
| V-04 files | PASS | |
| V-05 stages | FAIL | 62 passed, 4 failed. Every recomputation and identity line passes, and so do the 4 stage verdicts and NB4's 81 cross-checks. 3 of 22 stage checks fail: `check_A_files.py` (SOURCES.csv checksums, Q-172), `check_B_notebook.py` (NB1 has code cells 60-61 and 70-71 in a row, and cell 60 has no output: Q-175), `check_C_notebook.py` (NB2b cell 29 prints "FAIL 3. the acceleration premium keeps one sign: -3.3 to 707.5 EUR per extra tonne", which D-043 decided to report as a range: Q-176) |
| V-06 cost | PASS | |
| V-07 benchmark | PASS | |
| V-08 recipe | PASS | |
| V-09 duty re-cut | PASS | |
| V-10 depot works | PASS | |
| V-11 solar | PASS | |
| V-12 register | PASS | |
| V-13 sign-off | FAIL | 0 of 4 notebooks signed. Expected: it needs a person. |
| V-14 brief checklist | FAIL | 37 of 57 rows met (table above). Expected until the report, the person steps and Q-172, Q-174, Q-175 are settled. |
| V-15 page pictures | PASS | `shoot_page.py` as it is today photographs the current (T-028) page. V-15 now describes the D-044 three-level page, which T-039 builds after this freeze. So this pass does not yet show what V-15 asks, and V-15 is expected to fail until T-039. It was not changed or weakened. |
| V-16 numbers shown | FAIL | page 64 of 64 and pitch 174 of 174 match. The old report draft gives 1,240 of 1,314. Expected: the report half waits on the user's report (T-029). |
| V-17 report | FAIL | every listed section is found, but the report PDF is not produced by a script that names it. Expected: the report is the user's. |
| V-18 new-person test | FAIL | the record does not exist. Expected: it needs a person. |
| V-19 | not a command | manual: one new person explains 6 of 6 points. Expected: it needs a person. |
| V-20 full rebuild | FAIL | the five notebooks run (steps 1-5). Step 6 runs `pipeline/scripts/check_A_factors.py`, which no longer exists: T-025 moved the stage checks to `pipeline/checks/stage/`, and `rebuild_all.py` still points at the old folder. `pipeline/run/rebuild_all.py` is outside T-032's files and no open task owns it: Q-174. After that, step 7 (`check_A_files.py`) would fail on Q-172. |
| V-21 notebook charts | PASS | |

### What fails beyond the expected person and report items
- **V-01 and stage check `check_A_files.py`**: Q-172 (open). Nobody may write `pipeline/evidence/`.
- **V-02 / verify tests**: Q-171 and Q-173 (open). The fixes are in existing test files that no open task owns.
- **V-05**: `check_B_notebook.py` (Q-175), `check_C_notebook.py` (Q-176) and `check_A_files.py` (Q-172).
- **V-20**: the stale paths in `rebuild_all.py` (Q-174).
- **Brief rows D1-01, D1-03, D1-04**: notebook format (Q-175).

None of these can be fixed inside T-032's two files without editing a frozen notebook, a test, a check or an evidence table. No check, test or baseline was changed.

## Side effects of this check
The proof runs (V-03, V-20) re-executed the five notebooks and rewrote `pipeline/analysis/handoff/peer_run_steps.csv` (only run times and how the output streams are split changed). These were put back to the committed T-027 state. `pipeline/checks/verdicts/reports/check_B_lines_recompute.csv` and `check_D_sim.csv` are rewritten by the stage checks on every run. They were already changed before this check, are left uncommitted, and are outside T-032's files.
