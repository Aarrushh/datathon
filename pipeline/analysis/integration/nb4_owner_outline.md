## OWNER TO-DO OUTLINE (remove before submission)

This cell tells the owner of this notebook what they have to work out. It is copied from `groundwork/team-outline.md` and the task file `groundwork/tasks/T-024.md`. It was first written by the builder `pipeline/analysis/integration/nb4_build.py` from `nb4_owner_outline.md` in the same folder; the notebook is now edited directly by its owner. The jury reads the notebooks as they are, so this cell has to be gone before submission.

| Owner | Work | Feature | Notebook | Folder |
|---|---|---|---|---|
| Not decided yet | NB4: cross-checks and day replay | F-06 | NB4 | `pipeline/analysis/integration/` |

Nobody is assigned to this work. It is in the confirmed plan.

**What it is:** Checks the four files agree and replays one weekday. The duty re-cut and the depot works test both re-run it. 6 open assumptions under "nb4-simulation".

### Which file your work affects
- The team outline assigns none of the four files to this notebook: NB4 checks the four files agree.
- The duty re-cut (T-015, Lines) and the depot works test (T-017, Depots) both re-run the day replay.

### Task T-024: NB4 fixes and the day replay speed
- **Goal:** Remove typed-in brief values from NB4, replace the slow loops in the day replay, and test or fix every open assumption under nb4-simulation.
- **Close the assumptions:** 6 open under "nb4-simulation".
- **Proof:** V-03 and `python pipeline/checks/check_register.py --owner integration`.
- **May touch:** `pipeline/analysis/integration/`
- **Out of scope:** changing what the replay measures; editing another topic's folder.

### Rules everyone follows
The 16 rules are in `groundwork/rules.md`. The ones that matter most day to day:
- Do not type a brief value or a CO2 factor as a number; read it from the settings (R-01).
- Do not edit another person's topic folder; agree a change to the table that passes between you (R-09).
- Edit your notebook directly. Do not run its builder script: it regenerates the notebook and overwrites your work (R-15, decision D-030).
- Do not leave "temporary", "hack" or "fix later" comments (R-16).
