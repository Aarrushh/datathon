# Running the five notebooks on Google Colab (brief 5.1)

The brief asks for the five notebooks as `.ipynb` files with their outputs. This page gives the steps to run them on Colab and download them.

## 1. Upload

1. Upload the **whole project folder**, not only the notebooks, to Google Drive as `My Drive/Datathon`. The notebooks read the saved raw copies in `pipeline/evidence/data_raw/`, the evidence tables in `pipeline/evidence/tables/`, the settings in `pipeline/settings/` and the tables in `pipeline/analysis/handoff/`. Nothing is downloaded while they run.
2. Keep `pipeline/analysis/handoff/` as it is, with its tables. **Never empty it.** NB1's duty re-cut reads NB2a's depot tables and NB2b's line states, and NB2a's depot works test reads NB2b's ledger: the notebooks are a loop that has settled, so a run in the order below writes every table again with the same bytes (question Q-189). From an empty folder NB1 stops at section 22a.
3. Keep only one copy of the project on the Drive. The first code cell of each notebook mounts Drive and searches it for the one folder that holds `pipeline/settings/`; it stops if it finds none or more than one.

## 2. Run, in this order

Open each notebook from `Datathon/pipeline/analysis/notebooks/` with Google Colaboratory, and run them one after the other, each to its end before the next:

1. `NB1_lines_fleet.ipynb`
2. `NB2a_depots.ipynb`
3. `NB2b_roadmap.ipynb`
4. `NB3_benchmark.ipynb` (the longest: it reads five large timetable feeds)
5. `NB4_integration_sim.ipynb`

For each: "Runtime", then "Run all". When Colab asks, allow it to access your Google Drive. The first code cell prints where it found the project folder. Wait until the last cell has run.

## 3. Download

For each notebook: "File", then "Download", then "Download .ipynb". Keep the file names as they are.

## 4. Check before you submit

Open each downloaded file and check:

- **The first cell** is "Where the data comes from": the frozen copies the notebook reads, the address each came from and the date it was downloaded.
- **Every code cell has run** (a number in its brackets) and **shows its output**; no cell ends in a red error.
- **The read-back printouts are there**: each table a notebook saves is printed again as read back from disk, with its PASS lines (NB1 sections 22g and 24, NB2a section 12.1, NB2b section 17, NB3's File_1 read-back, NB4's checks of Files 1-4).
- **The views are drawn**: view (i), the routes by electrification year and charging strategy, at the end of NB2b; view (ii), the depots and their lines, at the end of NB2a; the benchmark chart behind view (iii) in NB3; the zero-emission share by year behind view (iv) in NB2b section 18.
- **Files 1-4** in `pipeline/analysis/files/` on the Drive are unchanged: the same content as the copies submitted.

If a cell fails, do not fix it on Colab: note the cell and its message. On the computer, `python pipeline/run/rebuild_all.py --notebooks` runs the same five notebooks in the same order.
