# Lanes

> Which tasks run side by side, and in what order. Every row is the user's decision.
>
> Draft written by Groundwork on 2026-11-17 from the user's confirmed plan and `team-outline.md`. Nothing here is final until the user confirms it at the bottom.

## Lanes
<!--
A lane is a group of tasks one agent does in order. Lanes in the same wave run at the same time,
so they must not touch the same files. At most 10 lanes per wave.
Tasks: task IDs in the order they run, comma-separated. Wave: 1, 2, 3 ...
-->
| ID | Lane | Tasks | Wave |
|---|---|---|---|
| LN-1 | Set-up (agents) | T-001, T-002, T-003, T-004, T-005 | 1 |
| LN-2 | Move: evidence (agents) | T-006 | 2 |
| LN-3 | Move: lines (agents) | T-007 | 2 |
| LN-4 | Move: depots and plan (agents) | T-008 | 2 |
| LN-5 | Move: benchmark and integration (agents) | T-009 | 2 |
| LN-6 | Move: checks and register (agents) | T-010 | 2 |
| LN-7 | Move: deliverables (agents) | T-011 | 2 |
| LN-8 | Move: run (agents) | T-012 | 2 |
| LN-9 | Move the outputs, rebuild and write the owners' outlines (agents) | T-013, T-014, T-033, T-034, T-035, T-036, T-037, T-038 | 3 |
| LN-10 | Lines (Person 1) | T-015, T-016 | 4 |
| LN-11 | Depots (Person 2) | T-017, T-018, T-019 | 4 |
| LN-12 | The plan (Person 3) | T-020, T-021 | 4 |
| LN-13 | Benchmark (Person 4) | T-022, T-023 | 4 |
| LN-14 | Integration: NB4 (owner needed) | T-024 | 4 |
| LN-15 | Checks (owner needed) | T-025 | 4 |
| LN-16 | Register and data freeze (owner needed) | T-026, T-027 | 5 |
| LN-17 | Story page (the user) | T-028 (first draft, replaced), T-039, T-043 | 6 |
| LN-18 | Report (owner needed) | T-029 | 6 |
| LN-19 | Pitch (owner needed) | T-030, T-041 | 6 |
| LN-20 | Final checks | T-031, T-032 | 7 |
| LN-21 | Charts in the notebooks (agents, D-044) | T-040 | 6 |
| LN-22 | Evidence sources and tags (agents, D-048) | T-042 | 5 |

## Order of work
The user's words:
- On doing the folder moves before the 26 November submission and not after: "Before submission".
- On who goes first: "I first have to set up the whole project which outlines exactly what each person has to do. Then I will do the presentation and actual presentation ui and mapping after all data is done and frozen and the report is being written."
- On the split: "Eech person will be assigned a notebook and an output files with clear deliberables of what they have to show and produce."

- On who does the first three waves, said when approving the plan: "ln1 thorugh ln9 will be done agentically in the datathon folder and the folder structure will be reorganised for github with the rest of the tasks clearly laid out for each person in the notebook. Eahc notebook will outline exactly what to do for the user to figure out and the impact they have on the four output files."

So the order is: set-up (wave 1), move the code (wave 2), move the outputs, prove nothing changed and write each owner's outline into their notebook (wave 3), all done by agents; then the four topics side by side, each person working from the outline in their notebook (wave 4), close the register and freeze the data (wave 5), the page, report and pitch on frozen data (wave 6), final checks (wave 7).

Steps on `main` between waves (the plan can only change on `main`, so agents cannot do these):
- After wave 1 is merged: switch on the format stage in verification.md (`python pipeline/run/tool.py ruff format --check pipeline`).
- After wave 3 is merged: switch on the imports stage (`python pipeline/run/tool.py lint-imports`).
- The smoke stage needs no switch: it already runs every proof whose script exists and lists the ones not built yet. The final check (T-032) requires all of them.
- After any merge that removes violations: run `python groundwork/tools/lint_all.py | python groundwork/tools/ratchet.py update --baseline groundwork/baseline.json` so the baseline shrinks.

## Confirmed by you
- [x] I wrote or approved every task, and this is the order I want
