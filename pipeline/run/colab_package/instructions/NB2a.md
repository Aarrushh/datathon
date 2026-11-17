## OWNER TO-DO OUTLINE (remove before submission)

**Notebook:** NB2a, depots. **Owner:** Person 2 (Depots): *name needed*. **Tasks, in this order:** T-017, T-018, T-019, sign-off.

This cell is your complete to-do list. Read `START_HERE.md` first, then `TEAM_OVERVIEW.md` sections 1 to 3, 5 and 9. This cell is removed before submission, because the jury reads the notebooks as they are.

NB2 was one notebook; it is now two files. NB2a (this one) is the depot part. NB2b is the roadmap part and belongs to Person 3. NB2b reads the tables NB2a saves.

### 1. What NB2a does today

The hypothesis NB2a answers: depot power is the real bottleneck.

| Section of the notebook | What it does |
|---|---|
| 0. Setup, 0.1, 0.2 | Finds the data folder, reads the brief's fixed values from `params.json`, sets this topic's own choices, loads the inputs |
| 1. Depot register | The five depots of the brief, from `evidence/tables/depots.csv` |
| 2. Depot allocation | Gives each line a depot (main rule and an alternative rule), with sensitivities |
| 3. Depot runs added to every duty | The km each duty drives to and from its depot, and the range check with those km |
| 4. Fleet and reserve reconciliation | Documentation only |
| 5. Depot energy and power | Each depot's night energy, and its peak power unmanaged and with managed charging |
| 6. Connection and readiness | Each depot's grid connection under several hypotheses, and the Ready, Upgrade or Critical label |
| 7 and 8 | Sensitivities and the Las Tablas what-if (supplementary) |
| 9. Save the depot tables | Saves and reads back the tables below |
| 10. Does H2 hold? | The reading of the hypothesis, then the hand-over check for NB2b |

**Reads:** from `analysis/handoff/`: `params.json`, `lines_core.csv`, `duties.csv`, `fleet_baseline.csv` (all written by NB1, Person 1). From `evidence/tables/`: `depots.csv`, `grid_nodes.csv`, `depot_supply_points.csv`, `depot_line_evidence.csv`.

**Writes, all in `analysis/handoff/`:** `depot_alloc.csv`, `depots_model.csv`, `duties_deadhead.csv`, `las_tablas_whatif.csv`. You are the only writer of these.

### 2. Which file your work changes

File_3, and the `depot_name` column of File_2.

NB2a does not write `File_3.csv` or `File_2.csv` itself. Your File_3 columns travel in `depots_model.csv` and your depot column in `depot_alloc.csv`; NB2b (Person 3) reads them, adds `conversion_year`, and writes both files. So a change of yours reaches the files only when Person 3 runs NB2b after you. Tell Person 3 each time you save changed tables.

The solar exploration (T-018) changes none of the four files.

### 3. Task T-017: Depot works test

**Goal.** For every year, calculate the depots under works, the share of buses still usable, whether displaced buses fit at other depots, whether every timetabled trip is covered, and the cost of the extra empty km.

**Where it stands.** Only the number of depots under works per year is calculated today. It is in NB2b: the columns `n_depots_works` and `works_depots` of `analysis/handoff/fleet_ledger_capex.csv`, and `max_depots_works_same_year` in `ranking_comparison.csv`. Two depots finish in the same year (2030), which is exactly the limit of 2.

**Steps, in order.**

1. Add a new section for the test after section 8 and before section 9 "Save the depot tables", so its table is saved and read back with the others.
2. Read which depots are under works in which year from the tables NB2b saved (`fleet_ledger_capex.csv`, and `conversion_year` in `File_3.csv`). These come from Person 3's conversion order; you read them, you do not change them. When Person 3 saves a new order, run your test again.
3. Fill the first gap: how many parking places a depot loses during works. No data exists in the project. Give a public source, or a labelled assumption tested at several levels. Published capacity exists for only 2 of the 5 depots (see `evidence/tables/depots.csv`); the other three need a source or a labelled assumption.
4. For each year 2026 to 2035, calculate: the depots under works; the buses that cannot stay at their depot; the share of all buses still usable.
5. Place the displaced buses at the other depots and print, per year, the share that has a place.
6. For the displaced buses, calculate the extra empty km from their temporary depot. Section 3 of this notebook already calculates depot run km for every duty; use the same method.
7. Fill the second gap: a cost per empty km. No such value exists in the project. Give a public source or a labelled assumption, with an evidence tag. Print the euro cost of the extra empty km per year.
8. Show that every timetabled trip is still covered. This is checked by replaying the day in NB4 with the buses at their temporary depot. You do not edit NB4: save a table that says, per year, which lines or duties run from which temporary depot, and give it to the user.
9. Print one summary table with one row per year and the five results, and save it in `analysis/handoff/`; read it back and print its shape and columns.

**Target.** For every year: at most 2 depots under works, at least 95 % of buses usable, 100 % of displaced buses placed, 100 % of timetabled trips covered, and a euro cost for the extra empty km.

**Limits.** Do not invent a number: a missing value is a sourced value or a labelled assumption. Do not edit another notebook. If a target is not met, report it; do not change Person 3's conversion order yourself.

**Agree first, and with whom.**

- With Person 3: the years of works come from the conversion order. If your test fails for a year, Person 3 has to know, because the plan forbids changing the order just to make a check pass.
- With the user (NB4 owner): the name and columns of the two tables you save (the yearly summary and the temporary-depot table). Not decided yet. The yearly summary must hold at least the five results named in the target.
- With Person 1: the duty re-cut (T-015) changes the duties, and both your test and the re-cut are replayed in NB4.
- Not decided yet: whether the test runs for S1 only or for S0 and S1. Ask the user.

### 4. Task T-018: Solar exploration (after T-017)

**Goal.** Calculate, for each depot, whether solar panels could supply the extra power it needs, and say how daytime solar energy reaches the 23:00 to 06:00 charging window, for example with storage.

**Steps, in order.**

1. Add a new section after the depot works test, clearly marked supplementary.
2. For each of the five depots, take the night charging need from this notebook (`night_energy_mwh` in section 5) and the power it lacks (managed peak against connection, section 6).
3. Estimate the daytime solar energy each depot could produce. Every input (usable area, panel yield, sun hours) needs a public source or a labelled assumption with an evidence tag. `evidence/tables/depots.csv`, `unit_costs.csv` and `announced_plans.csv` already hold some notes that mention solar; start there.
4. Say how the daytime energy reaches the night window, and what that needs.
5. Print and save one solar study table with one row per depot: the daytime solar energy, the night charging need and the share covered, each with a source or an evidence tag.

**Target.** A solar study table that gives, for each depot, the daytime solar energy, the night charging need and the share covered, each with a source or an evidence tag.

**Limits.** Supplementary only: it cannot change Files 1 to 4, and it must not feed any table that NB2b reads. Do not invent a number.

**Not decided yet:** whether the solar exploration is shown in the notebook, the report, or both; and the name and columns of the solar study table beyond the three values in the target. Ask the user.

### 5. Task T-019: NB2a fixes and the depots assumptions (after T-018)

**Goal.** Remove typed-in brief values from the depot part, and test or fix every open assumption under "nb2-depots" and "research-depots".

**Notebook fixes.** The code already reads the brief's fixed values from `params.json` (section 0.1). They are still typed as numbers in the explanatory text under the title, in the text of section 3, and in the comments of section 0.1. Each of these must show the value read from the settings, not a typed copy. Note: the detour factor in section 0.1 is this topic's own assumption, not a brief value; it stays a named, tagged assumption.

**Open assumptions to close (25).**

{{OPEN:nb2-depots,research-depots}}

**Target.** NB2a runs top to bottom with no error cell and every output saved; 0 open and 0 failing assumptions for Depots.

**Limits.** Write your topic's assumptions files, not the register itself. Do not edit another notebook.

### 6. Sign-off

One named person confirms that the depot part answers its hypothesis: depot power is the real bottleneck. Not decided yet: where the sign-off is recorded. Tell the user when you are ready to sign.

### 7. Other people who depend on you

- Person 3 (NB2b) reads `depot_alloc.csv` and `depots_model.csv`. Do not rename or remove a column of these tables without agreeing it with Person 3.
- The set-up cell of NB2b also holds copies of some NB2a code (settings from section 0.1, the depot register, the connection hypotheses, the four-depot allocation of section 7 and the File_3 column list of section 9). If you change one of these in NB2a, Person 3 has to make the same change in NB2b's set-up cell, so tell Person 3 before you do.
- Person 1 reads `duties_deadhead.csv` for the duty re-cut.
- NB4 (the user) reads `depot_alloc.csv`, `depots_model.csv`, `duties_deadhead.csv` and `las_tablas_whatif.csv`.
- Person 4's recipe has to name every city-specific input your depot step uses. Tell Person 4 when you add an input.
