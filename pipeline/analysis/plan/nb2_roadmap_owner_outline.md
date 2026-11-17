## OWNER TO-DO OUTLINE (remove before submission)

This cell tells the owner of this notebook what they have to work out. It holds the roadmap part; the depot part is the first cell of `NB2a_depots.ipynb`. It is copied from `groundwork/team-outline.md` and the task files `groundwork/tasks/T-020.md` and `T-021.md`. NB2 is two notebooks, each edited directly by its owner: `NB2a_depots.ipynb` (Person 2) and `NB2b_roadmap.ipynb` (Person 3). NB2b reads the tables NB2a saves. This cell was first written by the builder `pipeline/analysis/plan/nb2_roadmap_build.py` from `nb2_roadmap_owner_outline.md`. The jury reads the notebooks as they are, so this cell has to be gone before submission.

The order the topics depend on each other: Lines first, then Depots, then The plan. Benchmark runs beside them. Each topic hands the next one a table, so the columns of that table have to be agreed before both people start.

### Rules everyone follows
The 16 rules are in `groundwork/rules.md`. The ones that matter most day to day:
- Do not type a brief value or a CO2 factor as a number; read it from the settings (R-01).
- Do not edit another person's topic folder; agree a change to the table that passes between you (R-09).
- Edit your notebook directly. Do not run its builder script: it regenerates the notebook and overwrites your work (R-15, decision D-030).
- Do not leave "temporary", "hack" or "fix later" comments (R-16).

### Roadmap part

| Owner | Topic | Notebook part | File | Folder |
|---|---|---|---|---|
| Person 3: *name needed* | The plan | NB2b | File_4 (and the rank and year columns of File_2) | `pipeline/analysis/plan/` |

**Already exists:** the order and year each line converts, scenarios S0 and S1, investment per year, CO2 avoided, the comparison of three conversion orders, and the value of gas buses retired early (F-04).

#### Which file your work affects
- File_4, and the rank and year columns of File_2.
- The team outline and the task files do not name a file task by task for this topic.

#### Task T-020: Fix the bus life assumption and state the cost checks
- **Goal:** Fix or replace the failing 15-year bus life assumption and retest it, and print the two cost checks and the value of gas buses retired early for both scenarios.
- **Fix the failing assumption:** the 15-year bus life (AS-119) fails its test and is still used. Fix or replace it, then retest (SC-05).
- **The two cost checks, stated clearly:** no tested order reaches 100 % by 2030 at a lower total cost (SC-12); S1 costs less per tonne of CO2 avoided than S0 (SC-13); the value of gas buses retired early for both scenarios (SC-16).
- **Proof:** V-06.
- **May touch:** `pipeline/analysis/plan/`
- **Out of scope:** changing the conversion order to make a check pass; editing another topic's folder.

#### Task T-021: Faster random draws and the plan assumptions (depends on T-020)
- **Goal:** Make the 1,000 random draws reuse the parts of the model that do not change between draws, and test or fix every open assumption under nb2-roadmap and research-fleet.
- **Where it stands:** the 1,000 random draws take 310 seconds on every run (A-18).
- **Close the assumptions for this topic:** 10 open under "nb2-roadmap" and 16 open under "research-fleet".
- **Proof:** V-03 and `python pipeline/checks/check_register.py --owner plan`.
- **May touch:** `pipeline/analysis/plan/`
- **Out of scope:** reducing the number of draws; editing another topic's folder.

#### Also in the team outline for this topic
- **Notebook fixes from the audit.** NB2 was one notebook written by two builders (A-15). It is now two notebooks, each edited directly by its owner: NB2a (Person 2) and NB2b (yours). NB2b reads the tables NB2a saves.
- **Sign-off** for the roadmap part: 2030 is a question of cost and timing (SC-04).
