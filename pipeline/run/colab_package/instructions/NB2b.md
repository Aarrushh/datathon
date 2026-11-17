## OWNER TO-DO OUTLINE (remove before submission)

**Notebook:** NB2b, roadmap. **Owner:** Person 3 (The plan): *name needed*. **Tasks, in this order:** T-020, T-021, sign-off.

This cell is your complete to-do list. Read `START_HERE.md` first, then `TEAM_OVERVIEW.md` sections 1 to 3, 6 and 9. This cell is removed before submission, because the jury reads the notebooks as they are.

NB2 was one notebook; it is now two files. NB2a is the depot part and belongs to Person 2. NB2b (this one) is the roadmap part. Its set-up cell loads the tables NB2a saved, so NB2a must have been run before NB2b.

### 1. What NB2b does today

The hypothesis NB2b answers: 2030 is a question of cost and timing.

| Section of the notebook | What it does |
|---|---|
| Set-up | Finds the data folder and loads what the roadmap needs from the tables NB1 and NB2a saved |
| 11. Unit costs | Bus prices from the brief; charger, works and grid costs from `evidence/tables/unit_costs.csv` |
| 12. Priority rank and electrification years | The settings of the roadmap (first code cell), the order in which lines convert and the year of each |
| 13. Fleet ledger | Buses bought and retired per year in S0 and S1, from the age profile of the fleet |
| 14. Energy, fuel and CO2 | Electricity, gas and CO2 per year in both scenarios |
| 15. Capex | Investment per year, the cost of acceleration, the earliest credible year for 100 % |
| 16. Stress tests and ranges | Sweeps, the 1,000 random draws, and the depot-led order against the city-wide order |
| 17. Write Files 2, 3 and 4 | Writes the three files and five supplementary tables, then reads the files back |
| 18. Does H3 hold? | The reading of the hypothesis and the recommended path |

**Reads:** from `analysis/handoff/`: `params.json`, `lines_core.csv`, `fleet_baseline.csv`, `fleet_history.csv` (NB1), and the depot tables `depot_alloc.csv` and `depots_model.csv` (NB2a). From `evidence/tables/`: `depots.csv`, `unit_costs.csv`, `fleet_age_profile_2025.csv`. The set-up cell also loads the project settings from `pipeline/settings/`.

**The set-up cell holds copies of NB2a code.** A value the roadmap needs that is in no saved table is re-created in the set-up cell by code copied from NB2a; each block names the NB2a section it comes from. Such a value must be changed in NB2a and in your set-up cell together, so agree it with Person 2 first.

**How NB2b finds the folder.** Unlike the other notebooks, the set-up cell mounts Drive and then searches your Drive for the one folder that holds `pipeline/settings/`. This can take a minute. It stops with a clear message if it finds no such folder or more than one, so keep only one copy of `Datathon` on your Drive. This cell was tested on a computer and with a stand-in for Colab, not on Colab itself: if it stops, tell the user what the message says.

**Writes:** `analysis/files/File_2.csv`, `File_3.csv` and `File_4.csv`; and in `analysis/handoff/`: `line_year_state.csv`, `fleet_ledger_capex.csv`, `energy_by_year.csv`, `roadmap_sweeps.csv`, `roadmap_mc_bands.csv`, `ranking_comparison.csv`. You are the only writer of these.

### 2. Which file your work changes

File_4, and the `priority_rank` and `electrification_year` columns of File_2. You also set `conversion_year` in File_3.

NB2b is the only notebook that writes File_2, File_3 and File_4. The other columns of File_2 come from Person 1's `lines_core.csv` and Person 2's depot column; the other columns of File_3 come from Person 2's `depots_model.csv`. Pass those columns through exactly as you receive them. If one looks wrong, tell its owner; do not correct it in NB2b.

Because you write the three files, you are the one who runs NB2b after Person 1 or Person 2 tells you a table changed.

### 3. Task T-020: Fix the bus life assumption and state the cost checks

**Goal.** Fix or replace the failing 15-year bus life assumption and retest it, and print the two cost checks and the value of gas buses retired early for both scenarios.

**Where it stands.** The bus life is set in the first code cell of section 12 (`SERVICE_LIFE`). It is assumption AS-119 in the register, and it fails its test: with a life of 12, 15 or 18 years the cost of acceleration per tonne changes sign, so the conclusion is not robust, and the value is still used. The notebook already holds: the comparison of three conversion orders (section 16, saved in `ranking_comparison.csv`; the chosen depot-led order has the lowest S1 investment, 1,273.20 against 1,273.38 million euros); the cost per tonne of CO2 avoided (about 1,500 euros for S1 against about 2,600 for S0); and the value of gas buses retired early (column `early_value_eur` of `fleet_ledger_capex.csv`).

**Steps, in order.**

1. Read the full AS-119 row in the register, and the rows about bus retirement age under "research-fleet" (the fleet register in `evidence/data_raw/fleet/` is the evidence they point to).
2. Fix or replace the bus life: either a value with a public source, or a different way to model retirement that the evidence supports. Tag it with its evidence class. Do not pick the value that gives the nicest result.
3. Retest it: run the same sweep the register row asks for and print whether the conclusion still changes. Write the outcome into your assumptions file.
4. Run the whole notebook again, so every table and File_4 use the new value.
5. Add one clearly titled block, in section 18 or just before it, that prints three results with a plain PASS or FAIL each:
   - no tested conversion order reaches 100 % by 2030 at a lower total cost than the chosen order;
   - the S1 cost per tonne of CO2 avoided is below the S0 cost per tonne;
   - the value of gas buses retired early, in euros, for S1 and for S0.
6. Read File_4 back from disk and print its structure.

**Target.** 0 tested orders reach 100 % by 2030 at a lower total cost; the S1 cost per tonne is below the S0 cost per tonne; the value of gas buses retired early is calculated for both scenarios.

**Limits.** Do not change the conversion order to make a check pass. If a check fails after the bus life is fixed, report it to the user as it is. Do not edit another notebook.

**Agree first, and with whom.**

- With Person 2: your conversion order decides which depots are under works in which year, which is what the depot works test (T-017) checks. Tell Person 2 each time `fleet_ledger_capex.csv` or `conversion_year` changes.
- With Person 1: the duty re-cut (T-015) may need extra buses, which conflicts with the assumption that the fleet stays at 2,210 buses. Not decided yet what happens then; send the number to the user.
- With the user: the story page, the report and the pitch take their numbers from the four files once the data is frozen. Not decided yet: the freeze date.

### 4. Task T-021: Faster random draws and the plan assumptions (after T-020)

**Goal.** Make the 1,000 random draws reuse the parts of the model that do not change between draws, and test or fix every open assumption under "nb2-roadmap" and "research-fleet".

**Where it stands.** In section 16, the cell under "1,000 random draws" runs the whole roadmap model once per draw. It takes about 310 seconds on every run of the notebook.

**Steps, in order.**

1. Before you change anything, keep a copy of today's `roadmap_mc_bands.csv` (one is in `start_state/handoff/`).
2. Find what is the same in every draw (the draws hold the ranks and years of the main plan fixed) and compute it once, outside the loop.
3. Keep the number of draws and the random seed as they are.
4. Print the time the draws take, and print the bands next to the earlier ones, so a reader can see that the speed-up did not change the result. A difference has to be explained.

**Open assumptions to close (26, plus the failing AS-119 from T-020).**

{{OPEN:nb2-roadmap,research-fleet}}

**Target.** NB2b runs top to bottom with no error cell and every output saved; 0 open and 0 failing assumptions for The plan.

**Limits.** Do not reduce the number of draws. Write your topic's assumptions files, not the register itself. Do not edit another notebook.

**Also covered by the rules:** the brief's fixed values and the two CO2 factors are typed as numbers in the explanatory text of the roadmap part (the introduction of Part 2, and the text of sections 11, 14 and 15). The text must show the values read from the settings. This is not named in T-020 or T-021; ask the user whether to fix it in T-021.

### 5. Sign-off

One named person confirms that the roadmap part answers its hypothesis: 2030 is a question of cost and timing. Not decided yet: where the sign-off is recorded. Tell the user when you are ready to sign.

### 6. Other people who depend on you

- Person 1 reads `line_year_state.csv` for the duty re-cut. Person 2 reads `fleet_ledger_capex.csv` and File_3 for the depot works test.
- Person 4 (NB3) reads File_2, and the recipe has to name every city-specific input your cost step uses. Tell Person 4 when you add an input.
- NB4 (the user) reads File_2, File_3, File_4, `line_year_state.csv` and `energy_by_year.csv`, and checks that the four files agree. A change of yours shows up in its cross-checks.
