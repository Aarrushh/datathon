# nb2-roadmap report (NB2 part 2: T8, M11-M15, Files 2-4)

## Files produced
- `pipeline/notebooks/NB2_depots_roadmap.ipynb`: 89 cells (52 from part 1, unchanged, plus 37 new). Executed from the top with nbconvert. 0 error cells, 0 stderr outputs. Part 1: 14 of 14 PASS. Part 2: 36 of 36 PASS, 0 FAIL.
- `pipeline/files/File_2.csv`: 234 rows, 11 columns in the brief's order, sorted by priority_rank.
- `pipeline/files/File_3.csv`: 5 rows, 12 columns.
- `pipeline/files/File_4.csv`: 20 rows (2026-2035 x scenario 0 and 1), 12 columns.
- `pipeline/handoff/line_year_state.csv`: 5,148 rows (234 lines x 2 scenarios x 2025-2035), columns line_id, scenario, year, tech (BEV / H2 / CNG).
- Supplementary handoff tables:
  - `fleet_ledger_capex.csv` (20 rows): purchases, retirements, early retirements and capex components.
  - `energy_by_year.csv` (22 rows): km by technology and size, MWh, CNG and CO2, for 2025-2035.
  - `roadmap_sweeps.csv` (26 rows).
  - `roadmap_mc_bands.csv` (13 rows).
  - `ranking_comparison.csv` (3 rows).
- `pipeline/gates/assumptions/nb2-roadmap.csv`: 27 rows.
- Scripts:
  - `pipeline/scripts/nb2_roadmap_build.py` appends the cells. It keeps everything up to the "hand-over check" cell and is safe to re-run.
  - `pipeline/scripts/nb2_roadmap_text.md` holds the reading paragraphs.
  - `pipeline/scripts/nb2_roadmap_assumptions.py` writes the register.

Rebuild order:
1. `nb2_depots_build.py`. It overwrites the notebook with part 1 only.
2. `nb2_roadmap_build.py`.
3. From `pipeline/notebooks`, run nbconvert with `--execute --inplace`. The run takes about 3.5 min; 1,000 Monte Carlo draws take about 190 s of that.

## Method
- Fleet total is held at 2,210 every year. No sourced fleet-size plan exists.
- Buses per peak bus: 1.105.
- Bus service life: 15 years (A).
- No CNG purchases (EMT policy since Aug 2023, V). The 10 hydrogen buses are kept; none are added.
- Depot timeline:
  - Carabanchel is Ready now.
  - Sanchinarro has 8 MW from 2027 (V, awarded works).
  - Fuencarral, Entrevías and Sanchinarro are fully reinforced by 2028 (A).
  - La Elipa opens in 2029 (D).
  - Before reinforcement, a depot can electrify only the share of its night energy that its connection covers.
- Depot order: by the year the depot can be Ready, then by enabling cost per bus. Result: Carabanchel > Sanchinarro > Fuencarral > Entrevías > La Elipa.
  - The three Critical depots are a near tie: 59,096 / 59,809 / 60,755 EUR per bus.
  - La Elipa is Ready only on its planned 20 MW, available in 2029, so it goes last.
  - This refines the agreed rule "Ready first, then cost" to account for timing. A team lead should confirm it.
- Within a depot, lines are ranked by CO2 per euro of capex, then range margin, then passengers. The 46 lines that were zero-emission at the baseline take ranks 1-46 and year 2025.
- S1 years: dynamic programming over contiguous rank blocks. It minimises the squared gap to 1/5 of the buses per year, subject to depot headroom.
- S0: 70 (2026, V) and 65 (2027, V), then the unadjusted pace of 77.2 a year. A renewal floor buys enough electric buses to replace CNG buses that reach 15 years (A).
- S0 line states: lines convert in rank order once the cumulative electric stock covers each line's peak x 1.105. A fleet-share split is printed for comparison: CO2 differs by +1.6% to -7.0%.
- Capex:
  - Buses at the brief's prices.
  - Chargers: one position per added electric bus at 38,983 EUR (D).
  - Works: 56,780 EUR per position (D), at Critical depots only.
  - Grid: 150,000 EUR per MW of shortfall (P); EMT contracts give a cross-check of 128,031 EUR per MW (D).
  - Works and grid are booked the year before the need.

## Key numbers
- Baseline at 31 Dec 2025: 2,210 = 452 BEV + 10 H2 + 1,748 CNG; 20.9% zero-emission. Both scenarios start from it.
- File 2:
  - Year 2025: 46 lines.
  - 2026: 16 lines. 2027: 22. 2028: 48. 2029: 51. 2030: 51.
  - priority_rank 1-234 is unique and its years are non-decreasing.
- File 3 conversion_year: Carabanchel 2027, Sanchinarro 2028, Fuencarral 2029, Entrevías 2030, La Elipa 2030. Readiness is unchanged from part 1 (R/C/R/C/C).
- S1 electric buses added per year, 2026-2030: 159, 158, 485, 472, 474.
  - The average is 4.5 times the 2021-2025 pace.
  - 485 is 1.3 times EMT's best year (382 buses in 2018).
  - Depot power limits 2026-2027 to about 160 buses a year.
- S0 zero-emission share: 37.5% in 2030 and 76.5% in 2035. Unadjusted pace only: 38.4% and 55.8%. The renewal floor binds in 2033-2035.
- Capex 2026-2035: S0 924.1 M EUR, S1 1,273.2 M EUR.
  - S1 split: buses 1,132.2, chargers 68.2, works 69.0, grid 3.8 (25.6 MW).
- CO2 avoided 2026-2035: S0 354.4 kt, S1 843.0 kt.
  - In 2030, S1 emits 19,536 t against a counterfactual of 130,411 t.
- Acceleration premium: 349.1 M EUR extra for 488.6 kt extra, or 715 EUR per extra tonne. Monte Carlo band: 644-880.
- CNG buses retired before 15 years: S1 1,681 buses (residual value 183.9 M EUR); S0 418 buses (18.0 M EUR).
- Earliest credible year for 100%: 2032. This assumes the 135 ordered buses, then 382 a year from 2028, depots reinforced by 2028 and La Elipa in 2029. At 300 a year it is 2033.
- Monte Carlo, p5 / p50 / p95:
  - S1 capex: 1,239 / 1,320 / 1,405 M EUR.
  - S1 CO2 avoided: 820 / 834 / 846 kt.
  - Managed MW: Fuencarral 16.8-20.9, Carabanchel 12.6-17.6.
  - Labels: Fuencarral Critical 100%, Entrevías Critical 77%, Sanchinarro Critical 43%, La Elipa Critical 47%, Carabanchel Upgrade 17%.
- Depot-led against city-wide ranking:
  - CO2 avoided: 843 vs 745 kt.
  - Capex spent by 2028: 599 vs 58 M EUR.
  - Most depots under works in one year: 2 vs 3.
  - City-wide puts 852 and 860 buses into 2029-2030.

## Hypothesis verdict
H3 is supported, with a correction to the date.
- Full electrification needs no new technology. Grid and depot works are 6% of S1 capex; buses are 89%.
- The 2030 date is limited by delivery rate and depot timing. The earliest credible year is 2032.
- The premium is 715 EUR per extra tonne of CO2. Most of it is timing.

Robust:
- Fuencarral and Entrevías stay Critical.
- The S1 capex band is about ±7%.
- The CO2 band is ±2%.
- Depot-led beats city-wide.

Flips:
- The premium depends on service life: about 0 EUR/t at 12 years, 1,275 EUR/t at 18 years.
- The yearly profile depends on the connection case and the reinforcement year. With reinforcement in 2029, S1 avoids 87 kt less.

## Verified and not verified
- V (from research tables, not re-opened in this task):
  - Bus prices and factors.
  - The 70 / 65 budgets.
  - The no-CNG policy.
  - The 10 hydrogen buses.
  - Sanchinarro's 8 MW.
  - The La Elipa award.
- D: unit costs per position, the CNG bus price, cohorts, the 382 a year best year.
- P: grid cost per MW.
- A: everything listed in the assumptions register.

## Not done or open
- Not run on pandas 2 (Colab). The code avoids pandas 3-only features.
- Terminal chargers for the 6 Opportunity lines are not costed; no sourced unit cost exists.
- Committed projects are kept out of capex_meur: La Elipa 112.1 M, Sanchinarro 12.6 M, Carabanchel 9.5 M. They are the same in both scenarios. Team decision.
- Team decisions:
  - Confirm the time-aware depot order.
  - Fleet total 2,210, or 2,150 (EMT page, Jul 2026).
  - Service life of 15 years.
- The earliest credible year (2032) has no File 4 row of its own. It is argued in the notebook only.
