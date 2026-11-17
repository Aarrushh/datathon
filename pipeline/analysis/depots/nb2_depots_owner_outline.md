## OWNER TO-DO OUTLINE (remove before submission)

This cell tells the owner of this notebook what they have to work out. It holds the depot part; the roadmap part is the first cell of `NB2b_roadmap.ipynb`. It is copied from `groundwork/team-outline.md` and the task files `groundwork/tasks/T-017.md` to `T-019.md`. NB2 is two notebooks, each edited directly by its owner: `NB2a_depots.ipynb` (Person 2) and `NB2b_roadmap.ipynb` (Person 3). NB2b reads the tables NB2a saves. This cell was first written by the builder `pipeline/analysis/depots/nb2_depots_build.py` from `nb2_depots_owner_outline.md`. The jury reads the notebooks as they are, so this cell has to be gone before submission.

The order the topics depend on each other: Lines first, then Depots, then The plan. Benchmark runs beside them. Each topic hands the next one a table, so the columns of that table have to be agreed before both people start.

### Rules everyone follows
The 16 rules are in `groundwork/rules.md`. The ones that matter most day to day:
- Do not type a brief value or a CO2 factor as a number; read it from the settings (R-01).
- Do not edit another person's topic folder; agree a change to the table that passes between you (R-09).
- Edit your notebook directly. Do not run its builder script: it regenerates the notebook and overwrites your work (R-15, decision D-030).
- Do not leave "temporary", "hack" or "fix later" comments (R-16).

### Depot part

| Owner | Topic | Notebook part | File | Folder |
|---|---|---|---|---|
| Person 2: *name needed* | Depots | NB2a | File_3 (and the depot column of File_2) | `pipeline/analysis/depots/` |

**Already exists:** each line's depot, each depot's night power need against its grid connection, and the Ready, Upgrade or Critical label (F-03).

#### Which file your work affects
- File_3, and the depot column of File_2.
- The solar exploration (T-018) is supplementary only: it cannot change Files 1-4.
- The team outline and the task files do not name a file for the other tasks of this topic.

#### Task T-017: Depot works test (F-09, partial)
- **Goal:** For every year, calculate the depots under works, the share of buses still usable, whether displaced buses fit at other depots, whether every timetabled trip is covered, and the cost of the extra empty km.
- **Targets:** at most 2 depots under works in the same year (SC-17), at least 95 % of buses usable (SC-15), 100 % of displaced buses placed and 100 % of trips covered (SC-18), the cost stated (SC-19).
- **Two gaps to fill with a source or a labelled assumption:** how many places a depot loses during works, and a cost per empty km.
- **Proof:** V-10.
- **May touch:** `pipeline/analysis/depots/`
- **Out of scope:** inventing a number (a missing value is a labelled assumption or a sourced value); editing another topic's folder.

#### Task T-018: Solar exploration (F-10, missing; depends on T-017)
- **Goal:** Calculate, for each depot, whether solar panels could supply the extra power it needs, and say how daytime solar energy reaches the 23:00 to 06:00 charging window.
- **Supplementary only:** it cannot change Files 1-4.
- **Not decided:** whether this goes in the notebook, the report, or both.
- **Proof:** V-11.
- **May touch:** `pipeline/analysis/depots/`
- **Out of scope:** changing any of the four files (this is a supplementary analysis); editing another topic's folder.

#### Task T-019: NB2 depot fixes and the depots assumptions (depends on T-018)
- **Goal:** Remove typed-in brief values from the depot part of NB2, and test or fix every open assumption under nb2-depots and research-depots.
- **Close the assumptions for this topic:** 5 open under "nb2-depots" and 20 open under "research-depots".
- **Proof:** V-03 and `python pipeline/checks/check_register.py --owner depots`.
- **May touch:** `pipeline/analysis/depots/`
- **Out of scope:** writing the register directly; editing another topic's folder.

#### Also in the team outline for this topic
- **Notebook fixes from the audit.** NB2 was one notebook written by two builders (A-15). It is now two notebooks, each edited directly by its owner: NB2a (yours) and NB2b (Person 3). NB2b reads the tables NB2a saves.
- **Sign-off** for the depot part: depot power is the real bottleneck (SC-04).
