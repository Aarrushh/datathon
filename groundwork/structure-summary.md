# Structure summary

> A one-page reference to the target structure, for the team to come back to. Saved on 2026-11-17 at the user's request, from the text the user pasted during P8. The full decisions are in `architecture.md`; if the two ever differ, `architecture.md` wins. This page is a reference only and is not the user's answer to the understanding gate.

## The eight layers

Everything lives under `pipeline/`. Each layer is a folder with one job.

| Layer | Folder | What it owns | What it must never do |
|---|---|---|---|
| Settings | `settings/` | The one settings file: the brief's fixed values (1.30 / 1.85 kWh per km, 300 / 240 km, prices), the reference dates, the CO2 factors, every city-specific input | Calculate anything or read data |
| Shared helpers | `common/` | One copy of each small tool: download, PDF and HTML to text, distance, checksum, finding the project folder, reading and writing tables | Hold analysis or any number about Madrid |
| Evidence | `evidence/` | Downloading public data, the saved raw copies, and the evidence tables with their sources | Run inside a notebook or the page; write any of the four files |
| Analysis | `analysis/` | The notebooks' logic, the tables passed between topics, the four files and the new studies | Download while running; type in a fixed value; edit another topic's folder |
| Register | `register/` | The single assumptions register and the one script that builds it | Be edited by hand or by a check script |
| Checks | `checks/` | Independent checks, stage verdicts, notebook sign-offs, the brief checklist, the new-person test | Change project data; reuse the code it's checking |
| Deliverables | `deliverables/` | Showing the numbers: the story page, the report, the pitch | Calculate a number or type one in |
| Run | `run/` | The one command that rebuilds everything in order, the agent runner, the project documents | Contain analysis |

Analysis is split by topic, which is what lets four people work at once:

- `lines/` holds NB1 and the duty re-cut study.
- `depots/` holds the depot part of NB2, the depot works test and solar.
- `plan/` holds the roadmap part of NB2.
- `benchmark/` holds NB3 and the second-city run.
- `integration/` holds NB4: the cross-checks and the day replay.

## Who may use whose code

- Settings uses nothing.
- Shared helpers use only Settings.
- Evidence, Analysis, Checks and Deliverables each use only Settings and Shared helpers. They never use each other's code.
- Register uses only Shared helpers.
- Run is the only layer that calls the others, because its job is to run them in order.

So the layers don't talk through code. They talk through tables saved on disk.

## How data moves

1. **In.** Public data enters through Evidence only. Each download is saved as a dated raw copy with a checksum, then turned into evidence tables where every value has a source and a tag (verified, derived, proxy or assumption).
2. **Through the topics.** Analysis reads those tables and the settings. Results pass in one direction:
   - Lines works out daily km, buses needed, energy and charging per line.
   - Depots takes that and works out each depot's night power need against its grid connection.
   - The plan takes both and sets the order, year, cost and CO2 for the two scenarios.
   - Benchmark runs alongside, applying the same method to the other cities.
   - Integration cross-checks the results and replays one weekday bus by bus.
3. **Out of analysis.** The four files are written here: File_1 (benchmark), File_2 (lines), File_3 (depots), File_4 (the year-by-year plan).
4. **Assumptions.** Each topic writes its own assumptions file, and Register merges them into the single register.
5. **Checked.** Checks read everything and change nothing. They recalculate results independently and stop with an error if anything fails.
6. **Shown.** Deliverables read only the four files, the day-replay tables and the register, and display them in the story page, the report and the pitch.

Everything is stored as files in the shared repository. There is no database.

## The idea in one line

Numbers are made in exactly one place (Analysis), from data that was saved and checked first (Evidence), using values typed in only once (Settings). Everything after that only checks them or shows them.
