## OWNER TO-DO OUTLINE (remove before submission)

This cell tells the owner of this notebook what they have to work out. It is copied from `groundwork/team-outline.md` and the task files `groundwork/tasks/T-022.md` and `T-023.md`. It was first written by the builder `pipeline/analysis/benchmark/nb3_build.py` from `nb3_owner_outline.md` in the same folder; the notebook is now edited directly by its owner. The jury reads the notebooks as they are, so this cell has to be gone before submission.

| Owner | Topic | Notebook part | File | Folder |
|---|---|---|---|---|
| Person 4: *name needed* | Benchmark | NB3 | File_1 | `pipeline/analysis/benchmark/` |

The order the topics depend on each other: Lines first, then Depots, then The plan. Benchmark runs beside them. Each topic hands the next one a table, so the columns of that table have to be agreed before both people start.

**Already exists:** Madrid next to Helsinki, Berlin, Brussels and Paris, computed with the same method, and lessons for Madrid (F-05).

### Which file your work affects
- File_1.
- The team outline and the task files do not name a file task by task for this topic.

### Task T-022: Second-city run and the recipe (F-11, partial)
- **Goal:** Run the lines step and the night-charge test on one other city with only the city's inputs swapped, and write the checklist of inputs a city must supply for the depot and cost steps.
- **Second-city run:** on one other city, run the lines step and the test "can every line last the day on a night charge" (SC-20). Today other cities are compared at city-average level only. Proof: V-07.
- **The recipe:** a checklist of every input a city must supply to run the depot and cost steps (SC-21). Proof: V-08.
- **May touch:** `pipeline/analysis/benchmark/` and `pipeline/evidence/peers/`
- **Out of scope:** running the depot, roadmap or cost steps on the other city; editing another topic's folder.

### Task T-023: NB3 fixes and the benchmark assumptions (depends on T-022)
- **Goal:** Parse each timetable feed once, remove run-time downloads from NB3, and test or fix every open assumption under nb3-benchmark and research-peers.
- **Close the assumptions for this topic:** 7 open under "nb3-benchmark" and 10 open under "research-peers".
- **Notebook fixes from the audit:** the Paris feed is parsed twice and the Madrid feed again (A-19); no downloading while the notebook runs (A-14).
- **Proof:** V-03 and `python pipeline/checks/check_register.py --owner benchmark`.
- **May touch:** `pipeline/analysis/benchmark/`
- **Out of scope:** writing the register directly; editing another topic's folder.

### Also in the team outline for this topic
- **Sign-off** for NB3 (SC-04).

### Rules everyone follows
The 16 rules are in `groundwork/rules.md`. The ones that matter most day to day:
- Do not type a brief value or a CO2 factor as a number; read it from the settings (R-01).
- Do not edit another person's topic folder; agree a change to the table that passes between you (R-09).
- Edit your notebook directly. Do not run its builder script: it regenerates the notebook and overwrites your work (R-15, decision D-030).
- Do not leave "temporary", "hack" or "fix later" comments (R-16).
