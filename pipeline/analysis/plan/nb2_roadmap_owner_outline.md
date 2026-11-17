### Roadmap part

| Owner | Topic | Notebook part | File | Folder |
|---|---|---|---|---|
| Person 3: *name needed* | The plan | NB2, roadmap part | File_4 (and the rank and year columns of File_2) | `pipeline/analysis/plan/` |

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
- **Notebook fixes from the audit.** The roadmap part becomes its own builder (A-15).
- **Sign-off** for the roadmap part: 2030 is a question of cost and timing (SC-04).
