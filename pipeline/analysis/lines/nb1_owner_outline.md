## OWNER TO-DO OUTLINE (remove before submission)

This cell tells the owner of this notebook what they have to work out. It is copied from `groundwork/team-outline.md` and the task files `groundwork/tasks/T-015.md` and `T-016.md`. It was first written by the builder `pipeline/analysis/lines/nb1_build.py` from `nb1_owner_outline.md` in the same folder; the notebook is now edited directly by its owner. The jury reads the notebooks as they are, so this cell has to be gone before submission.

| Owner | Topic | Notebook part | File | Folder |
|---|---|---|---|---|
| Person 1: *name needed* | Lines | NB1 | File_2 (all columns except depot, rank and year) | `pipeline/analysis/lines/` |

The order the topics depend on each other: Lines first, then Depots, then The plan. Benchmark runs beside them. Each topic hands the next one a table, so the columns of that table have to be agreed before both people start.

**Already exists:** NB1 works out, for each of the 234 lines, daily km, peak buses, bus type, energy per bus, charging strategy and CO2 avoided, plus the 2025 fleet baseline (F-02).

### Which file your work affects
- File_2, all columns except depot, rank and year. The depot column of File_2 belongs to Depots; the rank and year columns of File_2 belong to The plan.
- The team outline and the task files do not name a file task by task for this topic.

### Task T-015: Duty re-cut study (F-08, missing)
- **Goal:** Reassign trips between buses so that every bus finishes its day on its battery, and report the duties still short and what the change costs in extra buses and empty km.
- **Where it stands:** Today 93 of 2,098 duties run short in S1 2030 and no fix is calculated.
- **Show:** the number of duties still short after the re-cut and what the change costs (extra buses, extra empty km).
- **Target:** 0 duties short in every year 2026-2035 (SC-14).
- **Proof:** V-09.
- **May touch:** `pipeline/analysis/lines/`
- **Out of scope:** changing a route or the timetable; adding a third bus type; editing another topic's folder.

### Task T-016: NB1 fixes and the lines assumptions (depends on T-015)
- **Goal:** Remove typed-in brief values and run-time downloads from NB1, and test or fix every open assumption under nb1-lines and src-madrid.
- **Close the assumptions for this topic:** 10 open under "nb1-lines" and 12 open under "src-madrid" in the register. Each one tested, or fixed and retested (SC-02, SC-05).
- **Notebook fixes from the audit:** no typed-in brief values (A-01); no downloading while the notebook runs (A-14); the Colab folder must not be fixed to one Drive (A-26).
- **Proof:** V-03 and `python pipeline/checks/check_register.py --owner lines`.
- **May touch:** `pipeline/analysis/lines/`
- **Out of scope:** writing the register directly (write the topic's assumptions file); editing another topic's folder.

### Also in the team outline for this topic
- **Sign-off.** One named person confirms NB1 answers its hypothesis: range is not what limits electrification (SC-04).
- **Must show in the notebook:** every step printed with its output, and File_2's structure printed after reading the saved file back.

### Rules everyone follows
The 16 rules are in `groundwork/rules.md`. The ones that matter most day to day:
- Do not type a brief value or a CO2 factor as a number; read it from the settings (R-01).
- Do not edit another person's topic folder; agree a change to the table that passes between you (R-09).
- Edit your notebook directly. Do not run its builder script: it regenerates the notebook and overwrites your work (R-15, decision D-030).
- Do not leave "temporary", "hack" or "fix later" comments (R-16).
