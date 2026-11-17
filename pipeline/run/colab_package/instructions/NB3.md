## OWNER TO-DO OUTLINE (remove before submission)

**Notebook:** NB3, benchmark. **Owner:** Person 4 (Benchmark): *name needed*. **Tasks, in this order:** T-022, T-023, sign-off.

This cell is your complete to-do list. Read `START_HERE.md` first, then `TEAM_OVERVIEW.md` sections 1 to 3, 7 and 9. This cell is removed before submission, because the jury reads the notebooks as they are.

### 1. What NB3 does today

NB3 puts Madrid next to Helsinki, Berlin, Brussels and Paris, computed with the same method, and draws lessons for Madrid.

| Section of the notebook | What it does |
|---|---|
| 0. Locate the data folder | Finds the data folder |
| 1. Settings block | Everything city-specific: each city's operator, timetable feed, reference date and sources |
| 2. Get the feeds | Reads each city's saved timetable feed from `evidence/data_raw/`. If a copy is missing it downloads it |
| 3. The timetable engine | One function that turns any city's feed into lines, trips and daily km |
| 4. Helsinki in full | Runs the engine on Helsinki, with the line count rule and a validation against published annual km |
| 5 and 6 | Berlin, Brussels and Paris (Paris in two readings, 303 or 254 lines; the team chose 303) |
| 7. Consistency test | Runs the same engine on Madrid and compares it with File_2 |
| 8. Run summary | One table for all cities |
| 9. File 1 | Builds and writes `File_1.csv`, with the evidence for every field |
| 10 and 11 | Normalised comparisons (supplementary) and the lessons for Madrid |
| 12. File 1 read back | Reads File_1 back from disk and checks it |

**Reads:** from `evidence/data_raw/`: the Madrid feed (`emt_gtfs/`) and the four peer feeds (`peers/helsinki/`, `peers/berlin/`, `peers/brussels/`, `peers/paris/`). From `evidence/tables/`: `peers.csv`, `peer_paris_ratp_lines_20251231.csv`, `peer_lessons.csv`. From `analysis/handoff/`: `params.json`, `fleet_baseline.csv` (NB1). From `analysis/files/`: `File_2.csv` (written by NB2b).

**Writes:** `analysis/files/File_1.csv`; and in `analysis/handoff/`: `peer_run_helsinki.csv`, `peer_run_lines.csv`, `peer_run_summary.csv`, `peer_run_steps.csv`, `file1_field_evidence.csv`, `nb3_lessons.csv`, `nb3_benchmark_chart.png`. You are the only writer of these.

NB3 takes several minutes to run: the feeds are large (up to 114 MB each).

### 2. Which file your work changes

File_1. Nobody else writes it.

### 3. Task T-022: Second-city run and the recipe

**Goal.** Run the lines step and the night-charge test on one other city with only the city's inputs swapped, and write the checklist of inputs a city must supply for the depot and cost steps.

**Where it stands.** The other cities are compared at city-average level only. Section 4 already runs the timetable engine on Helsinki line by line (saved in `peer_run_helsinki.csv`: line, trips, km), but it stops at km: no peak buses, bus type, energy per bus or charging strategy per line. No recipe exists.

**Part A, the second-city run. Steps, in order.**

1. Choose the city with the user. Not decided yet which city; Helsinki is the one the notebook already runs in full.
2. Read NB1 to see the lines step: for each line, daily km, peak buses, km per bus per day, bus type, energy per bus per day and charging strategy, by the brief's formulas (NB1 sections 5, 12 and 14).
3. Add a new section after section 8 that runs the same steps on the other city's feed. Only the city's inputs may differ: the feed, the reference date, and any list the city needs (for example which lines run articulated buses). Each city input needs a public source, saved as a file in `evidence/data_raw/peers/`, or a labelled assumption with an evidence tag.
4. Run the test "can every line last the day on a night charge": for each line, km per bus per day against the fixed range of its bus type, exactly as the brief's rule for File_2.
5. Print the result as a table (one row per line) and a short summary: lines that last the day, lines that do not. Save the table in `analysis/handoff/`, read it back and print its shape and columns.
6. Show that the benchmark rows recomputed from each city's timetable feed still match File_1 (section 12 already checks File_1; keep it passing).

**Part B, the recipe. Steps, in order.**

1. Read NB2a (sections 0.1, 0.2 and 1) and NB2b (the set-up, section 11, and the first code cells of sections 12 and 13). List every input that is specific to Madrid: each evidence table they load, each setting about Madrid's depots, grid connections, fleet ages and costs.
2. Write the recipe as a table in a new last section of NB3: one row per input, with what it is, which step uses it (depot or cost), the unit, and where Madrid's value came from.
3. Ask Person 2 and Person 3 to read the list and confirm nothing is missing.

**Target.** Both the lines step and the night-charge test run on 1 other city; the benchmark rows recomputed from each city's timetable feed match File_1; the recipe names every city-specific input used for Madrid's depot and cost steps.

**Limits.** Do not run the depot, roadmap or cost steps on the other city. If the other city does not publish its depots or grid connections, only the lines step can run there. Do not edit another notebook; read NB1, NB2a and NB2b, do not change them.

**Agree first, and with whom.**

- With the user: which city; and the name and columns of the second-city table and the form the recipe is saved in. Not decided yet.
- With Person 1: you reuse the lines step of NB1. If Person 1 changes how a line's values are computed (T-016), the second-city run must follow.
- With Person 2 and Person 3: they tell you when they add a city-specific input, so the recipe stays complete.

### 4. Task T-023: NB3 fixes and the benchmark assumptions (after T-022)

**Goal.** Parse each timetable feed once, remove run-time downloads from NB3, and test or fix every open assumption under "nb3-benchmark" and "research-peers".

**Notebook fixes.**

1. Parse each feed once. Section 6 runs the engine on the Paris feed twice (the two readings), and section 7 parses the Madrid feed again although NB1 already did. Each feed should be read from the zip once and reused.
2. Downloads while the notebook runs. Section 2 downloads a feed when its saved copy is missing. Remove it: a missing saved copy must stop the notebook with a plain message naming the file.

**Also covered by the rules:** the brief's fixed values are typed as numbers in the settings block of section 1 (`FIXED`), in the last check of section 12, and in the text under the title and in section 9, while `params.json` is already loaded. This is not named in T-023; ask the user whether to fix it in T-023.

**Open assumptions to close (17).**

{{OPEN:nb3-benchmark,research-peers}}

**Target.** NB3 runs top to bottom with no error cell and every output saved; 0 open and 0 failing assumptions for Benchmark.

**Limits.** Write your topic's assumptions files, not the register itself. Do not edit another notebook. Where a city publishes no zero-emission target year (Berlin, Paris), the field stays empty: do not fill it with a guess.

### 5. Sign-off

One named person confirms that NB3 answers its hypothesis. Not decided yet: where the sign-off is recorded. Tell the user when you are ready to sign.

### 6. Other people who depend on you

- Benchmark runs beside the other three topics and is not in their chain: nobody's notebook reads your tables.
- NB4 (the user) reads File_1 and checks its Madrid row against File_2 and the fleet baseline.
- The story page, the report and the pitch take their numbers from the four files once the data is frozen.
