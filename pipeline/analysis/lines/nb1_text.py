"""The narrative text of NB1 (lines and fleet): one entry per new markdown cell.

nb1_build.py puts these between the code cells of nb1_logic.py, in the order it lists.
The markdown cells copied from the team notebook are not here: the builder reads them from it.
"""

TEXT = {
    "title": r"""
# NB1 Lines and fleet: EMT Madrid line-by-line dataset
**IE Sustainability Datathon (Kearney x IE). Notebook 1 of 4.**

This notebook extends the team notebook `EMT_lines_buses1.ipynb` (kept unchanged in the project root).
It builds **one row per EMT line active on the Madrid reference date** and the fleet baseline, and hands them to NB2-NB4.

| Model | What it does here |
|---|---|
| M1 Service km per line | reference-day trips x shape distance, summed by line |
| M2 Peak buses | maximum buses across the hour bands of the official supply file (never the sum) |
| M3 Vehicle duties | trips chained by `block_id`; duty km mean and max |
| M4 Bus size per line | researched articulated lines, then a demand-based proxy for the rest of the articulated stock |
| M5 Energy and strategy | km per bus, kWh per bus, Depot / Opportunity / Not_feasible |
| M6 CO2 avoided | CNG minus electricity emissions over 365 days |
| M7 Checks and tests | reconciliation with EMT figures, vehicle-block sensitivity, a statistical test, the H1 verdict |

Also: fleet on 31 Dec 2025 by technology, size and age (T5); zero-emission stock 2020-2025 (T6); ridership by line (T4); route shapes for the map (T10).

**Fixed brief parameters** (mandatory outputs use only these): 1.30 / 1.85 kWh per km; 300 / 240 km range; 100 kW charger; 23:00-06:00 window;
90 % charging efficiency; CNG 0.45 / 0.65 kg per km; 615,000 / 800,000 EUR per bus; 365 days; 2025 Spanish annual electricity factor.

Evidence tags used throughout: **V** verified source, **D** derived from source data, **P** proxy, **A** assumption.

**Outputs** (folder `pipeline/handoff/`): `lines_core.csv`, `duties.csv`, `duty_trips.csv`, `route_shapes.geojson`, `fleet_baseline.csv`, `fleet_history.csv`, `params.json`,
plus the full working table `nb1_lines_full.csv`, `nb1_exceptions.csv`, `nb1_action_items.csv`, `nb1_fleet_by_model.csv`.
""",
    "settings": r"""
## 0. Settings: every city-specific input and assumption lives here
The first code cell finds the data folder (`BASE`): on Google Colab it mounts Drive and uses `MyDrive/Datathon/pipeline`; elsewhere it walks up
from the current folder to the folder named `pipeline`. Everything else is a setting. To run the same code for another city, change this cell only.
The cell saves the settings to `handoff/params.json`.
""",
    "get_data": r"""
## 1. Get the data
Each raw file is read from `BASE/data_raw` (the frozen copy downloaded at Gate A, listed with sha256 in `data_raw/SOURCES.csv`).
Only if that copy is missing is it downloaded from its public URL. The cell prints which path was used.
Warning: the EMT feed rolls forward; a fresh download after 18 Nov 2026 will not contain the reference date.
""",
    "reference_dates": r"""
### 3b. Reference day: both dates and why (applies `research/reference_day.md`)
No published date has both the timetable and the bus-supply data: the feed starts on 14 Nov 2026 and the supply file ends on 30 Sep 2026.
The brief allows "the closest equivalent weekday" for `peak_buses` when the reference date is not yet published, if it is documented.
This cell prints both dates, the EMT operation-calendar entries for them, and the checks from the Gate A research.
""",
    "co2_factors": r"""
## 6. CO2 factors
**Electricity (mandatory):** the 2025 Spanish annual-average generation factor from Red Eléctrica (REE), series `tCO2 eq./MWh`, national boundary,
production-based, held constant. Read from the frozen REE API response in `data_raw/ree/`; the API is called only if the file is missing.
**CNG (mandatory):** the latest MITECO factor for CNG buses, in kg CO2e per kg of gas, read from the Gate A evidence table.
If the CNG factor is missing the notebook stops; it never assumes one.
""",
    "line_table": r"""
## 7. Build the line table
Every line with at least one trip on the reference date is kept (brief, File 2). Peak buses come from the official supply file: the maximum over
the hour bands of `SUPPLY_DATE`, never the sum (**V**). A line with no supply record keeps its row; its peak is the timetable peak from the
GTFS blocks (**P**), and it is listed. Line types: the team's naming rule, plus `temporary` for EMT line group 171 (**P**).
The two bus-type columns (`std12_*`, `art18_*`) are kept from the team notebook as supplementary comparisons.
""",
    "ridership": r"""
## 8. Ridership by line (T4)
The EMT ridership file gives passengers **per line, per day and per hour band** (no stop, no direction, no vehicle). So a per-line daily total
is supported directly. We use the same date as the supply data (`SUPPLY_DATE`), because the reference date itself is not yet published.
These are boardings per line (a transfer counts once on each line). Class **D**. Lines missing from the file keep an empty value.
""",
    "fleet_baseline": r"""
## 9. Fleet baseline on 31 Dec 2025 (T5)
A bus is in the baseline if one of its fleet-history rows has `dateIni <= 2025-12-31 < dateEnd`. One count per `vehicleId`.
Technology and size are decoded with the portal's data dictionary (fuelType EL, H, GN; typeCapacity 01, 02). A vehicle listed with two fuel
codes at the same time (the five plug-in CNG hybrids of 2012, coded both EL and GN until 2023) counts as `other`, not zero-emission.
Age = years from the vehicle's first entry in the register (same id, make and model) to the baseline date. File 1 and File 4 both use this table.
""",
    "fleet_reconcile": r"""
### 9b. Reconcile the baseline with EMT's published totals
The published figures come from `research/fleet_published_totals.csv` (each with source and quote). Differences are printed with the reason
recorded by the Gate A research.
""",
    "fleet_history": r"""
## 10. Fleet history 2020-2025 and the unadjusted S0 pace (T6)
Zero-emission stock = battery-electric + hydrogen buses active at each year-end, same rule as the baseline.
Unadjusted S0 pace = (ZE stock end-2025 - ZE stock end-2020) / 5. The adjusted pace is built in NB2.
""",
    "ze_lines": r"""
## 11. Zero-emission lines at the baseline
Lines that EMT names as fully zero-emission on 31 Dec 2025 (`research/ze_lines_2025.csv`: 45 battery-electric lines from EMT/City press notes,
plus line 145 on hydrogen). Joined on the feed's `route_id`. Only these lines may later get electrification year 2025 in File 2.
""",
    "bus_size": r"""
## 12. Bus size per line (M4)
Rule (team decision): lines with current evidence of articulated buses are `Articulated` (evidenced). The rest of the articulated stock is
then given to the busiest day lines (passengers per peak bus), tagged **P**, until the articulated peak buses reach the stock that can be in service.

- **Stock that can be in service:** articulated buses on 31 Dec 2025 x (sum of line peak buses / fleet total). The ratio keeps the same reserve
  share as the whole fleet (A).
- **Rows not used as evidence:** part-time night use (N18, N19, N21), mixed operation started after the baseline (A), historic use (19), the
  temporary Metro L6 replacement and the fleet-level row.
- **Never articulated by proxy:** zero-emission lines (no articulated electric bus existed on 31 Dec 2025), night, university, airport and temporary lines.
""",
    "duties": r"""
## 13. Vehicle duties as tables (M3) and terminal layovers
Each `block_id` is one bus's working day in the timetable (2,106 blocks on the reference date, none shared between lines).
`duty_trips` lists every trip in its duty; `duties` has one row per duty with its km and its first and last stop.
Duty km is passenger-service km only: the feed has no empty trips to and from the depot.
Layover = the gap between the arrival of one trip and the departure of the next trip in the same duty (used by the Opportunity rule).
""",
    "energy_strategy": r"""
## 14. Energy and charging strategy (M5), exactly per the brief
- `km_per_bus_day = daily_km / peak_buses`; `energy_kwh_bus_day = km_per_bus_day x 1.30` (Standard) or `x 1.85` (Articulated).
- `Depot` if `km_per_bus_day <= 300` (Standard) or `<= 240` (Articulated).
- Above range, one explicit rule (A): **Opportunity** if the daily battery shortfall per bus, spread over the bus's terminal arrivals
  (`trips_day / peak_buses`), needs **at most 5 minutes of charging per arrival at a 360 kW terminal charger** (90 % efficiency);
  otherwise **Not_feasible**.
- Why arrivals and not scheduled layovers: the EMT feed has no measurable terminal layover (the next trip of a block leaves seconds after the
  previous one arrives; recovery time sits inside the trip times). The cell prints this. So any terminal charging needs the recovery time
  already inside the trip times, or extra minutes in the timetable. This is a schedule cost, recorded as an assumption.
- The tables show how the lines fall at 150, 360 and 600 kW and at 3, 5 and 8 minutes per arrival.
""",
    "co2_avoided": r"""
## 15. CO2 avoided per line (M6), exactly per the brief
`co2_avoided_t_year = daily_km x 365 x (CNG kg/km x CNG factor) / 1000 - daily_km x 365 x (kWh/km / 0.90 x electricity factor) / 1000`,
with the consumption of the line's `bus_type`, for every line whatever its charging strategy.
""",
    "terminals_flags": r"""
## 16. Terminals and flags
Terminal A and B = the most frequent first and last stop of the line's main trips (direction 0 if it exists). Used by NB2 for the depot allocation.
`flags` lists, per line, every warning raised in this notebook (separated by `;`).
""",
    "reconcile_published": r"""
## 17. Checks and tests (M7)
### 17a. Reconcile with EMT's published figures
""",
    "block_sensitivity": r"""
### 17b. Vehicle-block sensitivity (brief Rule 2)
`km_per_bus_day` is an average. Three alternative views of the hardest-working bus on each line:
1. **Maximum duty km**: the longest GTFS block of the line (service km only, no depot runs).
2. **First-to-last-trip span**: one bus in service from the line's first departure to its last arrival at the line's average commercial speed
   (`span hours x daily_km / in-service bus-hours`). Deliberately extreme.
3. **Off-peak buses**: `daily_km / average buses over the line's operating hour bands` on the supply date.
""",
    "range_risk_test": r"""
### 17c. What explains range risk? A simple statistical test
Outcome: the line has at least one duty longer than its bus's range (block view). Candidate explanations: route length, service hours,
night line, articulated bus. Rank tests (Mann-Whitney) for the two numbers, Fisher's exact test for the two yes/no features,
then one small logistic regression with all four (standardised numbers, so the odds ratios compare a one-standard-deviation change).
""",
    "h1_verdict": r"""
### 17d. Does H1 hold? (battery range is not what limits electrification)
""",
    "missing_data": r"""
## 18. Missing data: what is missing, why it might be missing, and what you need to decide
""",
    "route_shapes": r"""
## 19. Route shapes for the map (T10)
One simplified LineString per line and direction: the shape used by most trips in that direction on the reference date.
Simplified with the Douglas-Peucker method at about 5 m tolerance; coordinates rounded to 5 decimals (about 1 m).
""",
    "save_handoff": r"""
## 20. Save the handoff tables
""",
    "read_back": r"""
## 21. Read every handoff table back from disk
What NB2-NB4 will load: columns, types, row count, first 10 rows and missing values per column.
""",
    "consistency_checks": r"""
### 21b. Consistency checks on the saved tables
""",
}
