# Submission list and final check (T-032)

Checked on 2026-11-24 on branch `gw/integration` (base commit `f12845c`, after the T-027 format fixes of Q-175 and Q-176, the merge of T-042 and the sign-off of NB1 to NB4), with the project Python (`pipeline/.venv`). This file lists what the brief asks us to submit, where each piece is, what the brief checklist marks met and on what evidence, and what still fails and why.

## What the brief asks for, and where it is

| Deliverable (brief section 5) | What to submit | Where it is | State |
|---|---|---|---|
| 1. Code files (5.1) | The notebooks as `.ipynb`, already executed, every output saved and visible | `pipeline/analysis/notebooks/NB1_lines_fleet.ipynb`, `pipeline/analysis/notebooks/NB2a_depots.ipynb`, `pipeline/analysis/notebooks/NB2b_roadmap.ipynb`, `pipeline/analysis/notebooks/NB3_benchmark.ipynb`, `pipeline/analysis/notebooks/NB4_integration_sim.ipynb`; data that cannot be downloaded from a public link: `pipeline/evidence/data_raw/` (listed in `pipeline/evidence/data_raw/SOURCES.csv`) | Done. Committed and executed. V-03 and V-20 pass. No two code cells in a row, and every code cell has a saved output. NB2b and NB3 end with a cell that reads the Files back and prints their checks. No notebook contains "OWNER TO-DO". NB1 to NB4 are signed off by Aarrush Gupta on 2026-11-24, and V-13 passes. |
| 2. Output datasets (5.2) | `File_1.csv` to `File_4.csv`: exact names, UTF-8, comma separated, decimal point | `pipeline/analysis/files/File_1.csv`, `pipeline/analysis/files/File_2.csv`, `pipeline/analysis/files/File_3.csv`, `pipeline/analysis/files/File_4.csv` | Done. Committed. V-04 and V-05 pass. |
| 3. BI visualisation (5.3) | One self-contained interactive HTML file | `pipeline/output/EMT_BI_Visualisation.html`, the BI page (D-070, T-050): it opens on the simulation the pitch ends on, free to play, with S0 against S1, the year, the hour and the levels, and lenses that show view (i) the routes by electrification year or charging strategy, view (ii) the depots with readiness and the evidenced or estimated ring, and view (iii) the other cities beside Madrid's path. Below it are views (i) to (iv) as maps and charts, and the four files. Built by `pipeline/deliverables/page/build_simulation.py` from the same template and the same embedded Files 1-4 as the story page `pipeline/output/Madrid_Simulation.html`, which now belongs to Deliverable 5 | Done. V-16 reads both files. Earlier note: The rebuilt story page from `gw/LN-17` (T-039, `48cc85e`) is merged. V-15 and the page half of V-16 pass. `gw/LN-17` has one later commit, `97f36cd` (camera moves), that is not merged here yet. |
| 4. Analytical report (5.4) | A 3 to 5 page report, appendices excluded | The user's report: `pipeline/deliverables/report/Report_The_Datathoners.docx` and its PDF `pipeline/deliverables/report/Analytical_Report_The_Datathoners.pdf` (T-029) | In the repository. The old draft outputs (`Analytical_Report_draft.pdf`, `.md`, `.html`) were removed as the user asked. `report_body.md`, `build_report.py` and `img/` are kept. V-17 still fails on the report's wording (see below). That is the user's text, and no agent edits it. |
| 5. Final presentation (5.5) | A five-minute pitch | `pipeline/output/Pitch_The_Datathoners.pptx`, the pitch as a native PowerPoint (D-088, T-062), written by `pipeline/deliverables/pitch/build_pptx.py` from the story page's text and values: the same chapters in the same order, Morph between slides with a Fade fallback, the page's sentences as captions, the spoken lines in the speaker notes, and a questions index that opens one backup slide per question. The story page `pipeline/output/Madrid_Simulation.html` is submitted beside it as the live version, stepped with Space or Next (D-070). The speaking notes are `pipeline/deliverables/pitch/pitch_outline.md` and `pipeline/deliverables/pitch/presentation_guidelines.md`, written by `build_deck.py` (T-041). | Done, except the team gives the talk and rehearses it to five minutes. |

Also in the project but not submitted: `EMT_lines_buses1.ipynb` at the project root is the original starting notebook from the first snapshot. It is not one of the five submitted notebooks.

## Before submitting (needs a person)
1. **The report (V-17):** settled by D-061 (18cbb9c, merged). The report copy carries the brief's seven section terms, and `build_report_pdf.py` exports the PDF. On merge `43e6233`, V-17 passes 18 of 18 and V-16 passes 10 of 10.
2. **The pitch:** the team gives it from `Pitch_The_Datathoners.pptx` (speaker notes hold the spoken lines), with the story page open beside it as the live version, and rehearses it to five minutes.
3. **New-person test** (V-18, V-19, T-031): `pipeline/checks/new_person_test.md` does not exist. It needs a person who has never seen the project, and no agent writes it.
4. **Download from Colab:** the brief asks for `.ipynb` files downloaded from Colab, already executed. The notebooks here were executed locally with `rebuild_all.py --notebooks`.

## The brief checklist (V-14)
`pipeline/checks/brief_checklist.csv` was updated by T-032. That `.csv` is the file `check_brief_checklist.py` reads, though T-032's "May touch" calls it `brief_checklist.md`. A row is marked met only where a committed file shows it, and the row names that file. A proof is named only when it passes today. V-03 and V-20 pass but are not named as proofs. V-14 runs every proof it names, and both of them re-execute the five notebooks in place, so naming them would rewrite the committed notebooks on every `verify.py` run. The rows that rest on them give the result in their note.

Changed in this pass:
- **D1-01, D1-03, D1-04:** now met on the committed notebooks after the T-027 format fixes (Q-175 option 1, Q-178 option 2). A scan of the five notebooks finds no two code cells in a row and no code cell without output. The final cell of NB2b (section 19) and of NB3 (section 15) reads the Files back and prints columns, dtypes, rows, head(10) and the Rule 3 and File 4 checks, all PASS.
- **D1-02:** now met. V-20 passes after the stage-check paths were fixed (Q-174), and V-01 passes.
- **D1-05:** now met, because V-01 passes (T-042, D-048, D-053).
- The deliverable 2 rows that V-05 recomputes now name V-05 as their proof, because V-05 passes.
- The report rows now say that the report is the user's `.docx` and is not in the repository. The page and pitch rows say they are being rebuilt on `gw/LN-17`.

There is no sign-off row in the checklist. The sign-off is V-13 (`pipeline/checks/signoff.csv`), which passes.

| Deliverable | Met | Not met, and why |
|---|---|---|
| 1. Code | 7 of 7 | |
| 2. Output files | 26 of 31 | D2-02, D2-18, D2-22, D2-24, D2-25: each needs the report, which is not in the repository |
| 3. BI visualisation | 8 of 10 | D3-04, D3-05: the static captures go in a report appendix, and the report is not in the repository |
| 4. Report | 0 of 7 | the report is not in the repository |
| 5. Pitch | 1 of 2 | D5-02: the team delivers the presentation and rehearses it to five minutes (a person); the pitch is being rebuilt on `gw/LN-17` |

## Result of the final check

**Latest state (27 November 2026, `gw/LN-17` after D-088).** Deliverable 5 is the native PowerPoint `pipeline/output/Pitch_The_Datathoners.pptx` (T-062), built by `build_pptx.py` from the values that fill the page's placeholders; the story page is submitted beside it. V-16 also reads the deck's slide text and speaker notes. Checklist rows D5-01 and D5-02 name the deck.

**Latest state (26 November 2026, `gw/LN-17` after D-070).** This replaces what the blocks below say about Deliverables 3 and 5.
- The slideshow and its builder are deleted (T-051). Deliverable 5 is presented from the story page, which no longer has the "Your turn" chapter; the pitch notes, this list and checklist rows D5-01 and D5-02 name the story page.
- Deliverable 3, the BI page, opens on the simulation with the brief's views as lenses on its map and the other cities beside Madrid's path (T-050); V-15 pictures each lens and each view.

**Earlier state (25 November 2026, evening, `gw/LN-17` after D-068 and D-069).** This block replaces what the older text below says about the report, the page, the pitch and the checklist.
- The report is in the repository (`pipeline/deliverables/report/`): 5 body pages, annexes after it. V-17 passes, and V-16 matches every number of the story page, the BI page, the report and the pitch notes.
- Deliverable 3 is `pipeline/output/EMT_BI_Visualisation.html`; Deliverable 5 was then presented from a slideshow (since deleted, D-070), with `pipeline/output/Madrid_Simulation.html` as the live backup.
- Views (i) and (ii) are static output in NB2b and NB2a (T-049); views (iii) and (iv) already were, in NB3 and NB2b.
- The brief checklist stands at 56 of 57 rows met. The open row is D5-02: the team's rehearsal timed against a clock.
- `python pipeline/run/verify.py`: plan-lock, format, lint, imports and tests pass. The smoke step fails only on V-14 (the open row D5-02) and V-18 (the new-person test record, which needs a person). V-03 and V-20 are slow and were not run.
- Still for a person: the notebooks downloaded from Colab (brief 5.1), the new-person test, the timed rehearsal.

**Latest state (merge `43e6233`, after `gw/LN-17` 87830bd and 18cbb9c and main D-061).** The full verify was stopped at the user's request. Only the checks touched by the last merges were run:
- V-17 report: 18 passed, 0 failed.
- V-16 numbers shown: 10 passed, 0 failed (pitch 45 of 45).
- V-15 page pictures: 27 passed, 0 failed, as reported by the planning session on 87830bd.
- lint: within the baseline after the three `# noqa: E402` comments were removed (f70e2db).

Still failing: V-18 and V-19, the new-person test, which needs a person. The tables below are from the earlier full run, before these merges.

### `python pipeline/run/verify.py` (full)
It ended with `VERIFY: FAIL`. Only the smoke step fails, and only on the proofs listed below.

| Step | Result |
|---|---|
| plan-lock | PASS |
| format | PASS |
| lint | PASS (154 existing violations, within the baseline) |
| types | SKIP (as configured) |
| imports | PASS |
| tests | PASS |
| smoke (`run_proofs.py`) | FAIL: 18 proofs run, 4 failed (V-14, V-16, V-17, V-18), 2 slow ones not run (V-03, V-20) |

### `python pipeline/checks/run_proofs.py --require-all`
It ended with exit code 1: 20 commands run, 4 failed, 0 not built, 0 slow ones left out.

| Proof | Result | Why |
|---|---|---|
| V-01 evidence tables | PASS | |
| V-02 tests | PASS | |
| V-03 rebuild notebooks | PASS | |
| V-04 files | PASS | |
| V-05 stages | PASS | |
| V-06 cost | PASS | |
| V-07 benchmark | PASS | |
| V-08 recipe | PASS | |
| V-09 duty re-cut | PASS | |
| V-10 depot works | PASS | |
| V-11 solar | PASS | |
| V-12 register | PASS | |
| V-13 sign-off | PASS | NB1 to NB4 signed off by Aarrush Gupta, 2026-11-24 |
| V-14 brief checklist | FAIL | 42 of 57 rows met (table above). Every met row has its evidence, and every requirement of the brief is listed. The 15 rows that are not met wait on the report (14) or on the team delivering the pitch (1). |
| V-15 page pictures | PASS | It photographs the current page. It is run again on the rebuilt page after `gw/LN-17` is merged. |
| V-16 numbers shown | FAIL | The page (64 of 64) and the pitch (174 of 174) match. The report fails with "no Analytical_Report*.pdf in pipeline/deliverables/report", because the report is not in the repository yet. |
| V-17 report | FAIL | No `Analytical_Report*.pdf` in `pipeline/deliverables/report/`. The report is not in the repository yet. |
| V-18 new-person test | FAIL | `pipeline/checks/new_person_test.md` does not exist. It needs a person. |
| V-19 | not a command | Manual check: one new person explains 6 of 6 points. It needs a person. |
| V-20 full rebuild | PASS | |
| V-21 notebook charts | PASS | |

### What still fails, and why
- **V-18 and V-19:** the new-person test needs a person. This was expected.
- **V-17 and the report half of V-16:** the report is not in the repository yet. This was expected. When the user exports it, the PDF name must match `Analytical_Report*.pdf`, and V-17 also asks for a builder script that names the PDF (see "Before submitting", point 1).
- **V-14:** 15 rows are not met, all for the two reasons above: the report (14 rows) and the pitch delivered by a person (1 row).

Nothing else fails. No check, test, baseline, notebook or computed value was changed.

## Side effects of this check
- V-03 and V-20 re-executed the five notebooks and rewrote run times in `pipeline/analysis/handoff/peer_run_steps.csv` and the build time in `pipeline/output/Madrid_Simulation.html`. The stage checks rewrote `pipeline/checks/verdicts/reports/check_B_lines_recompute.csv` and `check_D_sim.csv`, and V-15 wrote `pipeline/checks/verdicts/reports/shots/`. All of these were put back to their committed state.
- V-20 (`rebuild_all.py`) also rebuilds the old draft outputs `Analytical_Report_draft.md` and `.html` through `pipeline/deliverables/report/build_report.py`. They were deleted again. Every full rebuild brings them back until `rebuild_all.py` or `build_report.py` stops making them. Those files are outside T-032's files.
