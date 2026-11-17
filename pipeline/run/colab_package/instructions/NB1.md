## OWNER TO-DO OUTLINE (remove before submission)

**Notebook:** NB1, lines and fleet. **Owner:** Person 1 (Lines): *name needed*. **Tasks, in this order:** T-015, T-016, sign-off.

This cell is your complete to-do list. Read `START_HERE.md` first, then `TEAM_OVERVIEW.md` sections 1 to 4 and 9. This cell is removed before submission, because the jury reads the notebooks as they are.

### 1. What NB1 does today

The hypothesis NB1 answers: range is not what limits electrification.

| Section of the notebook | What it does |
|---|---|
| 0. Settings | Finds the data folder, sets the city, the two reference dates and the list of input files. The brief's fixed values are typed here (part 0d). Saves all settings to `analysis/handoff/params.json`, which every other notebook reads |
| 1. Get the data | Reads the saved copies in `evidence/data_raw/`. If a copy is missing it downloads it |
| 2 to 4 | Cleans the timetable feed, picks the trips of the reference day, measures distances |
| 5. Vehicle duties and peak buses | Builds one duty per bus from the feed, and each line's peak buses (official supply data, or the timetable where there is no supply record) |
| 6. CO2 factors | Reads the electricity factor and the gas factor from saved evidence |
| 7 to 12 | Line table, ridership, fleet baseline on 31 December 2025, fleet history, zero-emission lines, bus size per line |
| 13. Vehicle duties as tables | The duty tables that are saved later |
| 14 and 15 | Energy per bus, charging strategy and CO2 avoided, exactly by the brief's formulas |
| 16 to 18 | Flags, checks, the duty-level sensitivity, the reading of the hypothesis, the missing-data list |
| 19 to 21 | Route shapes, saving the handoff tables, reading them back and checking them |

**Reads:** `evidence/data_raw/` (timetable feed, bus supply, fleet register, ridership, calendar, line list, electricity factor) and four evidence tables in `evidence/tables/` (`emission_factors.csv`, `articulated_lines.csv`, `ze_lines_2025.csv`, `fleet_published_totals.csv`).

**Writes, all in `analysis/handoff/`:** `params.json`, `lines_core.csv`, `nb1_lines_full.csv`, `duties.csv`, `duty_trips.csv`, `fleet_baseline.csv`, `fleet_history.csv`, `nb1_fleet_by_model.csv`, `nb1_exceptions.csv`, `nb1_action_items.csv`, `route_shapes.geojson`. You are the only writer of these.

### 2. Which file your work changes

File_2, every column except `depot_name`, `priority_rank` and `electrification_year`. Your columns are `line_id`, `daily_km`, `peak_buses`, `km_per_bus_day`, `bus_type`, `energy_kwh_bus_day`, `charging_strategy` and `co2_avoided_t_year`.

NB1 does not write `File_2.csv` itself. Your columns travel in `lines_core.csv`; NB2b (Person 3) reads that table and writes File_2. So a change of yours reaches File_2 only when Person 3 runs NB2b after you. Tell Person 2 and Person 3 each time you save a changed `lines_core.csv`.

### 3. Task T-015: Duty re-cut study

**Goal.** Reassign trips between buses so that every bus finishes its day on its battery. Report the duties still short and what the change costs in extra buses and empty km.

**Where it stands.** In S1 2030, 93 of 2,098 electric duties run short of battery, and no fix is calculated. The count is made in NB4 (section 2.2) and saved in `analysis/handoff/sim/duty_battery.csv`, column `flag` equal to `short`. NB4's rule: a duty is short when the energy for its service km plus its runs to and from the depot is more than the usable battery of its bus type (range times consumption, both fixed by the brief).

**Steps, in order.**

1. Add a new section for the study near the end of NB1, after section 17 and before section 20 "Save the handoff tables", so its table is saved and read back with the others.
2. Reproduce the starting point first. Read `duties.csv` and `duty_trips.csv` (yours), `duties_deadhead.csv` (from NB2a: the km to and from the depot for each duty), `line_year_state.csv` (from NB2b: which lines are electric in which scenario and year, `tech` equal to `BEV`) and the bus type per line. Apply NB4's rule and print the number of short duties for S1 in each year 2026 to 2035. You must get 93 of 2,098 for 2030 before you change anything.
3. Do the re-cut: move trips between buses so that no bus is short. The method is yours to work out.
4. For the re-cut duties, recompute km, depot run km, energy and shortfall with the same rule, and count the duties still short for S1 in each year 2026 to 2035.
5. Report three things, each printed as a table: duties still short per year; extra buses (duties after the re-cut against before, per line and in total); extra empty km per day.
6. Check and print that every timetabled trip of `duty_trips.csv` is run by exactly one bus after the re-cut, and that no trip's times changed.
7. Save the re-cut as a table in `analysis/handoff/`, read it back and print its shape and columns.
8. If some duties still cannot finish the day, name them. The plan says end-of-route top-ups cover them, which the brief allows; show how many duties rely on that.

**Target.** 0 duties short of battery in S1 in every year 2026 to 2035, and every timetabled trip still run by exactly one bus.

**Limits.** Do not change a route or the timetable. Do not add a third bus type. Use only the brief's fixed values. Do not edit another notebook.

**Agree first, and with whom.**

- With the user (NB4 owner): the name and columns of the re-cut table. Not decided yet. It must hold at least one row per trip with the trip and the duty that runs it after the re-cut, so NB4 can replay the day with it. NB4 re-runs the day replay with your table; you do not edit NB4.
- With Person 2: you need `duties_deadhead.csv`, which NB2a makes from your tables. If the re-cut changes where a duty starts or ends, its depot run km change too.
- With Person 3: if the re-cut needs extra buses, that conflicts with the assumption that the fleet stays at 2,210 buses. Tell Person 3 the number as soon as you have it.
- Not decided yet: whether a trip may move to a bus of another line (today no bus is shared between lines), and whether `peak_buses` in File_2 changes after the re-cut. Ask the user before you rely on either.

### 4. Task T-016: NB1 fixes and the lines assumptions (after T-015)

**Goal.** Remove typed-in brief values and run-time downloads from NB1, and test or fix every open assumption under "nb1-lines" and "src-madrid".

**Notebook fixes.**

1. Typed-in brief values. They are typed in section 0 (part 0d), in the explanatory text under the title and in section 14, and once more in the last check of section 21b. Each value must exist in one place only and be read from there everywhere else, the text included. Not decided yet: where that one place is for NB1 on Colab, because NB1 is the notebook that writes `params.json`. Ask the user before you move the values.
2. Downloads while the notebook runs. Section 1 downloads a file when its saved copy is missing, and section 6 calls the electricity-factor source when its saved copy is missing. Remove both: a missing saved copy must stop the notebook with a plain message naming the file.
3. The Colab folder. Section 0 (part 0a) fixes the data folder to one Drive path. The notebook must find the `Datathon/pipeline` folder without a path that only works on one person's Drive. All five notebooks have the same lines, so agree one way with the user; it must keep working with the shared folder described in `START_HERE.md`.

**Open assumptions to close (22).**

{{OPEN:nb1-lines,src-madrid}}

**Target.** NB1 runs top to bottom with no error cell and every output saved; 0 open and 0 failing assumptions for Lines.

**Limits.** Write your topic's assumptions files, not the register itself. Do not edit another notebook.

### 5. Sign-off

One named person confirms that NB1 answers its hypothesis: range is not what limits electrification. Not decided yet: where the sign-off is recorded. Tell the user when you are ready to sign.

**Must show in the notebook:** every step printed with its output, and File_2's structure printed after reading the saved file back.

### 6. Other people who depend on you

- Person 2 (NB2a) and Person 3 (NB2b) read `lines_core.csv`, `duties.csv`, `fleet_baseline.csv`, `fleet_history.csv` and `params.json`. Do not rename or remove a column of these tables without agreeing it with both.
- Person 4 (NB3) reads `params.json`, `fleet_baseline.csv` and File_2, and runs your lines step on another city. The Madrid timetable feed is read in both NB1 and NB3.
- NB4 (the user) reads `duties.csv`, `duty_trips.csv`, `route_shapes.geojson` and `params.json`.
