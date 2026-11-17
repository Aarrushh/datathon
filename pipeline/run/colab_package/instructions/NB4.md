## OWNER TO-DO OUTLINE (remove before submission)

**Notebook:** NB4, cross-checks and day replay. **Owner:** the user or an agent, in the repository. **Task:** T-024, then the sign-off.

**Teammates: read this notebook, do not edit it and do not run it.** Running it rewrites the tables in `analysis/handoff/sim/`. Its saved outputs are all visible below. It is here because Person 1's duty re-cut and Person 2's depot works test are both replayed in it.

### 1. What NB4 does today

| Section of the notebook | What it does |
|---|---|
| 0. Setup | Finds the data folder |
| 1. Cross-file checks | Loads File_1 to File_4, checks their columns against the brief, checks that the four files agree with each other and with the brief's formulas, and saves the result in `sim/m19_checks.csv` |
| 2. Day simulation | Replays one weekday bus by bus. 2.2: one row per duty with its energy, lowest battery level and shortfall. 2.3: which duties are electric in each scenario and year. 2.4 and 2.5: charging through the night at each depot, unmanaged and managed, for S0 and S1 in 2026 to 2035. 2.6: the duty timeline for the map |
| 3. Validation against File 3 | Compares the replay with File_3, and a sensitivity for buses that leave before 06:00 |
| 4 and 5 | Two charts, and what the replay adds to the first two hypotheses |
| 6. Read back | Reads the replay tables back from disk and saves the checks again |

**The rule for a short duty (section 2.2).** A duty is short when the energy for its service km plus its runs to and from the depot is more than the usable battery of its bus type (fixed range times fixed consumption). In S1 2030, 93 of 2,098 electric duties are short. A bus that runs short keeps running in the replay and its shortfall is recorded; no fix is applied.

**Reads:** File_1 to File_4; from `analysis/handoff/`: `params.json`, `fleet_baseline.csv`, `duties.csv`, `duty_trips.csv`, `route_shapes.geojson` (NB1), `duties_deadhead.csv`, `depot_alloc.csv`, `depots_model.csv`, `las_tablas_whatif.csv` (NB2a), `line_year_state.csv`, `energy_by_year.csv` (NB2b).

**Writes, all in `analysis/handoff/sim/`:** `m19_checks.csv`, `duty_battery.csv`, `depot_hourly_load.csv`, `sim_summary.csv`, `duty_timeline.json`, `sens_pullout_deadline_S1_2030.csv`, `first_year_over_connection.csv` and two charts.

### 2. Which file its work changes

None of its own. NB4 checks File_1, File_2, File_3 and File_4 against each other.

### 3. Task T-024: NB4 fixes and the day replay speed

**Goal.** Remove typed-in brief values from NB4, replace the slow loops in the day replay, and test or fix every open assumption under "nb4-simulation".

**Steps, in order.**

1. Typed-in brief values. Sections 1.3 and 1.4 type the consumption, the range, the charger power, the window length and the efficiency as numbers, although `params.json` is loaded in section 1.3 and section 2 already reads the same values from it. Read them from the settings in section 1 too. The same values are typed in the text under the title and in the text of section 2.
2. Before changing the replay, keep a copy of today's replay tables (one is in `start_state/handoff/sim/`).
3. Replace the slow loops in sections 2.4 and 2.5, including the look-up through the whole table that is done for each of about 2,100 duties.
4. Run the notebook and compare the new replay tables with the copies. They must hold the same values: the speed-up must not change what the replay measures. Print the comparison.
5. Close the open assumptions below.

**Open assumptions to close (6).**

{{OPEN:nb4-simulation}}

**Target.** NB4 runs top to bottom with no error cell and every output saved; 0 open and 0 failing assumptions for NB4.

**Limit.** Do not change what the replay measures.

### 4. Sign-off

One named person confirms NB4 answers its hypothesis. Not decided yet: who signs, and where the sign-off is recorded.

### 5. What the teammates hand to NB4

- Person 1 (T-015): the re-cut table, one row per trip with the duty that runs it after the re-cut. NB4 replays the day with it and counts the duties still short.
- Person 2 (T-017): the table of which lines or duties run from which temporary depot in each year of works. NB4 replays the day with it and checks that every timetabled trip is covered.
- The names and columns of both tables are not decided yet; each is agreed with the user before it is saved.
- After wave 4, the day replay and the cross-file checks are run again with both included, the notebooks and the four files are rebuilt, and the frozen results are recorded (T-027). A change to a topic's logic found at that point goes back to the topic's owner.
