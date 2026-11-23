# Submission list and final check (T-032)

Checked on 2026-11-23 on branch `gw/integration` (commit `8d5ca7f`), with the project Python
(`pipeline/.venv`). This file lists what the brief asks us to submit, where each piece is, and
what still fails and why. It does not mark anything as met: the brief checklist
(`pipeline/checks/brief_checklist.csv`) is unchanged.

## What the brief asks for, and where it is

| Deliverable (brief section 5) | What to submit | Where it is in the repository | State |
|---|---|---|---|
| 1. Code files (5.1) | The notebooks as `.ipynb`, already executed, every output saved and visible | `pipeline/analysis/notebooks/NB1_lines_fleet.ipynb`, `NB2a_depots.ipynb`, `NB2b_roadmap.ipynb`, `NB3_benchmark.ipynb`, `NB4_integration_sim.ipynb` | Committed and executed (every code cell has an output, no saved error). Each still opens with the owner to-do outline cell, which must be removed before submission (see below). |
| 2. Output datasets (5.2) | `File_1.csv` to `File_4.csv`, exact names, UTF-8, comma, decimal point | `pipeline/analysis/files/File_1.csv`, `File_2.csv`, `File_3.csv`, `File_4.csv` | Committed. V-04 (`check_files.py`) passes. |
| 3. BI visualisation (5.3) | One self-contained interactive HTML file | `pipeline/output/Madrid_Simulation.html`, built by `pipeline/deliverables/page/build_simulation.py` | First draft (T-028); the user works on it next. The rebuilt page is in the worktree but not committed (question Q-165). V-15 passes (pictures saved) and V-16 passes for the page (64 of 64 numbers match). |
| 4. Analytical report (5.4) | A 3 to 5 page report, appendices excluded | Written by the user (T-029). The old draft is `pipeline/deliverables/report/Analytical_Report_draft.pdf` (with `.md`, `.html`, `report_body.md`, `build_report.py`) | Not done: it is the user's. |
| 5. Final presentation (5.5) | A five-minute pitch | `pipeline/deliverables/pitch/pitch_deck.html` (outline `pitch_outline.md`, built by `build_deck.py`) | First draft (T-030); the user works on it next. V-16 passes for the pitch (178 of 178 numbers match). |

`EMT_lines_buses1.ipynb` at the project root is the original starting notebook from the first
snapshot. It is not one of the five submitted notebooks.

## Before submitting
1. **Remove the owner to-do outline cell** from each notebook. In all five notebooks, cell 0 is
   the markdown cell headed "OWNER TO-DO OUTLINE (remove before submission)". It is still there.
   It is a markdown cell, so removing it changes no output.
2. **Download from Colab.** The brief asks for `.ipynb` files downloaded from Colab, already
   executed. The notebooks here were executed locally.
3. **Sign-offs** (V-13): `pipeline/checks/signoff.csv` has no name and no date for NB1 to NB4.
   A sign-off needs a person; no agent signs for anyone.
4. **New-person test** (V-18, V-19, T-031): `pipeline/checks/new_person_test.md` does not exist.
   It needs a person who has never seen the project.
5. **The report** (T-029) is the user's to write.
6. **The brief checklist** (V-14) needs each requirement marked met with its evidence.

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
| tests | FAIL: 4 failed, 223 passed, all in `pipeline/tests/test_second_city_recipe.py` (T-022). Example: "NB2a_depots.ipynb types numbers by depot in PLUGS_ELSEWHERE, which the recipe does not give to the depot step" |
| smoke (`run_proofs.py`) | FAIL: 17 proofs run, 13 failed, 2 slow not run (V-03, V-20). Inside verify V-16 stopped with `No module named 'numpy'` (the proofs were started with a Python that is not the project's; see Q-166) |

### `python pipeline/checks/run_proofs.py --require-all`
Ended with exit code 1: 19 commands run, 15 failed, 0 not built, 0 slow left out.

| Proof | Result | Why |
|---|---|---|
| V-01 evidence tables | FAIL | 100 passed, 44 failed: several evidence tables have no source or evidence-tag column (for example `supply_daily_summary_2026.csv`, `wikipedia_line_infobox.csv`), and `SOURCES.csv` checksums |
| V-02 tests | FAIL | the same 4 tests in `test_second_city_recipe.py` |
| V-03 rebuild notebooks | FAIL | the chain stops in `NB3_benchmark.ipynb`, cell 23: "the recipe does not match the settings file, the files on disk or the code of NB2a and NB2b". The committed NB3 was executed before NB2a's T-027 changes, so its saved outputs pass but a fresh run does not |
| V-04 files | PASS | |
| V-05 stages | FAIL | 3 of 22 stage checks fail: `check_A_files.py`, `check_B_notebook.py`, `check_C_notebook.py` |
| V-06 cost | PASS | |
| V-07 benchmark | PASS | |
| V-08 recipe | FAIL | `recipe.csv` lacks the columns `city_specific` and `meaning` |
| V-09 duty re-cut | FAIL | 1,943 of 2,115 duties in 2035 have replay km within 0.05 km of their trips; S1 2029 has 2 of 1,669 duties short of battery |
| V-10 depot works | FAIL | the depot works table lacks `displaced_buses`, `displaced_placed`, `trips_timetabled`, `extra_empty_km`, `eur_per_km` |
| V-11 solar | FAIL | the solar table lacks `solar_day_mwh`, `night_need_mwh`, `share_covered_pct` |
| V-12 register | FAIL | 4 open entries (AS-168, AS-171, AS-191, AS-192) and 2 failing (AS-119, AS-159) |
| V-13 sign-off | FAIL | 0 of 4 notebooks signed: needs a person |
| V-14 brief checklist | FAIL | met: deliverable 1 0 of 7, deliverable 2 6 of 31, deliverable 3 0 of 10, deliverable 4 0 of 7, deliverable 5 0 of 2 |
| V-15 page pictures | PASS | |
| V-16 numbers shown | FAIL | page 64 of 64 and pitch 178 of 178 match; the old report draft 1,240 of 1,314 (the report is the user's) |
| V-17 report | FAIL | every listed section is found, but the report PDF is not produced by a script that names it (the report is the user's) |
| V-18 new-person test | FAIL | the record does not exist: needs a person |
| V-20 full rebuild | FAIL | the same NB3 stop as V-03 |

## Side effects of this check
The full rebuild in `--require-all` re-executed NB1, NB2a and NB2b before it stopped in NB3, and
rewrote `pipeline/analysis/handoff/peer_run_steps.csv`. These changes are left in the worktree
and are not committed, so the committed notebooks are the ones executed in T-027.
