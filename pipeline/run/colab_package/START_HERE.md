# Start here

One page. Read all of it before you open a notebook. Then read `TEAM_OVERVIEW.md`, then the first cell of your notebook: that cell is your complete to-do list.

## What this folder is

`Datathon` is one shared Google Drive folder. It holds everything you need for your part of the project, and nothing has to be installed. You work in Google Colab, in your own notebook, inside this folder.

| Where | What |
|---|---|
| `TEAM_OVERVIEW.md` | The vision, the decisions already made, who has what, where the work overlaps |
| `pipeline/analysis/notebooks/` | The five notebook files |
| `pipeline/analysis/files/` | The four mandatory files, File_1.csv to File_4.csv, as they stand today |
| `pipeline/analysis/handoff/` | The tables the notebooks pass to each other |
| `pipeline/evidence/data_raw/` | The saved public data the notebooks read |
| `pipeline/evidence/tables/` | The evidence tables, with their sources |
| `pipeline/register/` | The assumptions register, and each topic's assumptions files |
| `pipeline/settings/` | Project code that NB2b loads: the settings. Do not edit |
| `start_state/` | A copy of the notebooks, tables and files as they were on hand-over day. Never edit it |

## Who has which notebook

| Person | Topic | Notebook | Tasks | Writes |
|---|---|---|---|---|
| Person 1: *name needed* | Lines | `NB1_lines_fleet.ipynb` | T-015, T-016 | The lines and duty tables in `handoff/` |
| Person 2: *name needed* | Depots | `NB2a_depots.ipynb` | T-017, T-018, T-019 | The depot tables in `handoff/` |
| Person 3: *name needed* | The plan | `NB2b_roadmap.ipynb` | T-020, T-021 | File_2, File_3, File_4 and the roadmap tables in `handoff/` |
| Person 4: *name needed* | Benchmark | `NB3_benchmark.ipynb` | T-022, T-023 | File_1 and the benchmark tables in `handoff/` |
| The user or an agent | Cross-checks and day replay | `NB4_integration_sim.ipynb` | T-024 | The replay tables in `handoff/sim/`. Teammates read NB4; they do not edit or run it |

## Set up, once

1. The user shares the Drive folder `Datathon` with you as an editor.
2. In Google Drive, open "Shared with me", right-click the folder `Datathon`, choose "Organise", then "Add shortcut", and put the shortcut in "My Drive". The shortcut must be called exactly `Datathon` and sit directly in My Drive, not inside another folder. The notebooks look for the folder there.
3. Open `Datathon/pipeline/analysis/notebooks/` and double-click your notebook. If Drive asks, choose "Open with Google Colaboratory".

## Run it once, unchanged

Do this before you change anything, so you know the notebook worked when you got it.

1. In Colab choose "Runtime", then "Run all". When Colab asks, allow it to access your Google Drive with your own Google account. Nothing else is needed: no other account, no key, no log-in.
2. The first code cell must print `BASE found: Google Drive -> pipeline`. If it stops with `folder 'pipeline' not found`, the shortcut from step 2 above is missing, misnamed or in the wrong place.
3. The notebook must reach its last cell with no error. NB2b must be run after NB2a has run. NB3 reads large timetable feeds and takes the longest.
4. If the unchanged notebook fails, stop and tell the user what the error cell says. Do not try to fix it first.

Person 3: NB2b finds the folder in its own way. It searches your Drive for the one folder that holds `pipeline/settings/`, which can take a minute, and it stops if it finds more than one. Keep only one copy of `Datathon` on your Drive.

## While you work

- One editor per notebook. Edit only your own notebook; you may open the others to read them.
- Colab saves your notebook back into the shared folder. Use "File", then "Revision history", to go back to an earlier version of your notebook.
- Your notebook saves tables and files into the shared folder, and other notebooks read them. The order is: Lines (NB1), then Depots (NB2a), then The plan (NB2b). Benchmark (NB3) runs beside them. When your notebook saves a table that changed, tell the next person in that order, because their results change the next time they run. A saved file can take a few minutes to show up for the others.
- Before you change the columns of a table that another notebook reads, agree it with that notebook's owner. The first cell of your notebook lists who reads what.
- Do not rename or move any file or folder: the notebooks find everything by name.
- `start_state/` is the safety copy. If a table or file gets overwritten by mistake, copy it back from there and tell the user.
- The four mandatory files use only the values the brief fixes. Never type one of those values, or a CO2 factor, as a number.

## Where finished work goes

Finished work stays where it is, in the shared folder.

1. In Colab choose "Runtime", then "Restart session and run all". The notebook must run from top to bottom with no error cell and with every output visible.
2. Save the notebook.
3. Tell the user which task is finished. The user, or an agent, copies your notebook, your tables and your assumptions files into the project repository and runs the project's checks there. If a check fails, it comes back to you with what went wrong.

Do not send notebooks or files by e-mail or chat, and do not put them anywhere else.

## If something is unclear

Ask the user. Do not decide it yourself, and do not guess a number. The things the plan has not decided yet are marked "not decided yet" in your notebook's first cell and in `TEAM_OVERVIEW.md`.
