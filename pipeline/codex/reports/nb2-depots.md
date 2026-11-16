# nb2-depots report (NB2 part 1: T7, M8, M9, M10, M16)

## Files produced
- pipeline/notebooks/NB2_depots_roadmap.ipynb: 52 cells, executed with nbconvert, 0 error cells, 0 stderr outputs. 14 of 14 PASS checks.
- pipeline/scripts/nb2_depots_build.py: builds the notebook with nbformat. pipeline/scripts/nb2_depots_h2_text.md: H2 paragraph inserted by the build.
- pipeline/handoff/depot_alloc.csv: 234 rows (line_id, depot_name, depot_alt_rule, deadhead_km_est).
- pipeline/handoff/depots_model.csv: 5 rows, 40 columns: File 3 columns except conversion_year, then alternative hypotheses and sensitivities.
- pipeline/handoff/las_tablas_whatif.csv: 360 rows (10 years x 3 opening cases x 2 variants x 6 depots).
- pipeline/handoff/duties_deadhead.csv: 2,106 rows (one per duty, with pull-out and pull-in km), for M20.
- pipeline/gates/assumptions/nb2-depots.csv: 20 rows.

Rebuild: `pipeline/.venv/Scripts/python.exe -I pipeline/scripts/nb2_depots_build.py`, then from pipeline/notebooks run
`../.venv/Scripts/python.exe -m nbconvert --to notebook --execute --inplace NB2_depots_roadmap.ipynb --ExecutePreprocessor.timeout=3600`.
The roadmap agent should append cells to the notebook, or extend the build script, after the last cell, "Hand-over to the roadmap half".
Rebuilding with the script as it is overwrites any appended cells.

## Method notes
- Solver: PuLP 4.2 in the venv has no CBC solver (`listSolvers` returned an empty list). The exact assignment uses `scipy.optimize.milp` (HiGHS), which is also on Colab. It reached optimal status.
- Empty km per bus per day = (dist(terminal A, depot) + dist(terminal B, depot)) x 1.30. The line's empty km = that x peak_buses.
- Cap = 2021 bus share x 2,000 x 1.10.

## Key numbers
M8 allocation:
| Depot | Lines | Buses | Cap | Nearest-rule buses | 2021 share |
|---|---|---|---|---|---|
| Carabanchel | 53 | 446 | 481 | 358 | 21.9% |
| Fuencarral | 53 | 510 | 510 | 519 | 23.2% |
| La Elipa | 37 | 329 | 330 | 737 | 15.0% |
| Entrevías | 50 | 418 | 419 | 242 | 19.0% |
| Sanchinarro | 41 | 297 | 460 | 144 | 20.9% |

- Empty running: 22,430 km a day (11.2 km per bus) under the main rule. The nearest rule gives 21,500 km a day, so the cap costs 4.3%.
- The nearest rule puts 56 lines (518 buses) at a different depot. Mean gap to the 2021 shares: 2.4 points (main) against 9.8 (nearest).
- Match with evidenced pairings: EMT open-data depot codes 74.2% of 233 lines (nearest rule: 59.2%); Wikipedia 65.4% of 205 lines; any evidence 75.6% of 234 lines. Using EMT's code depots would cost 23,989 empty km a day.
- Detour factor 1.2 or 1.4 moves no line. A 5% tolerance moves 12 lines and a 20% tolerance moves 16.

Depot runs (Gate B request):
- Mean 10.1 km per duty and maximum 29.2 km.
- Duties over range rise from 74 to 95, and lines with at least one duty over range from 26 to 31.
- 95.5% of duties (2,011 of 2,106) still fit one overnight charge.

Reserve:
- The fleet is 2,210 buses and the line peaks sum to 2,000. The reserve of 210 is 10.5% of peak buses.
- The reserve is spread over depots in proportion to buses assigned (47 / 54 / 34 / 44 / 31). It is not in buses_assigned.

M9 and M10 (main hypothesis: contracted P6 power, all Evidenced):
| Depot | Night MWh | Unmanaged MW | Managed MW | Connection MW | Ratio | Readiness |
|---|---|---|---|---|---|---|
| Carabanchel | 97.51 | 44.6 | 15.48 | 17.30 | 0.89 | Ready |
| Fuencarral | 113.77 | 51.0 | 18.06 | 7.75 | 2.33 | Critical |
| La Elipa | 72.32 | 32.9 | 11.48 | 20.00 (planned) | 0.57 | Ready |
| Entrevías | 83.48 | 41.8 | 13.25 | 2.65 | 5.00 | Critical |
| Sanchinarro | 80.06 | 29.7 | 12.71 | 3.235 | 3.93 | Critical |

- Network: 447.1 MWh a night, 200 MW unmanaged and 71.0 MW managed. Today's contracts total 30.9 MW, or 50.9 MW with La Elipa's planned 20 MW.
- Readiness changes against the main hypothesis:
  - 23-24 h tariff period: none.
  - Chargers x 100 kW x 0.58: none.
  - Contract plus grid-node spare: Entrevías becomes Upgrade.
  - Low case: Carabanchel becomes Upgrade and La Elipa Critical.
  - High case: Entrevías becomes Upgrade and Sanchinarro Ready.
  - Announced by 2030: none.
  - Unmanaged charging: every depot is Critical.
  - Nearest-depot allocation: La Elipa becomes Upgrade (24.5 MW against 20).
- La Elipa closed (four depots): Fuencarral carries 779 buses and needs 27.5 MW against 7.75 MW, 3.6 times its contract.
- Opportunity-adjusted case: 3.33 MWh a night (0.74%) moves to line ends, all of it from Sanchinarro and Fuencarral, and no label changes.
- If the six lines were Not_feasible: File 3 does not change. Six lines with 30 buses (1.5%) would have no solution with the brief's buses.
- Las Tablas (M16), base opening 2031:
  - Variant a (sixth site): it takes only 3 lines and 9 buses, all from Sanchinarro.
  - Variant b (replaces Fuencarral): it takes 314 of Fuencarral's 510 buses. Sanchinarro gains 162 and Carabanchel 34.
  - Las Tablas would need 11.9 MW managed. Its connection MW is not_found.

## Hypothesis verdict
H2 is supported. The bottleneck is Entrevías: it needs 5.0 times its connection, a gap of 10.6 MW. Sanchinarro (3.9 times, 9.5 MW short) and Fuencarral (2.3 times, 10.3 MW short) are also Critical.
Managing the charge is what makes Carabanchel and La Elipa Ready: they would be Critical if every bus charged at once.
Fuencarral is Critical under all 7 connection hypotheses. Entrevías is Critical under 5 of 7 and Sanchinarro under 6 of 7.
For H3: about 30 MW of reinforcement is needed at three depots.

## Verified and not verified
- V: contracted kW per supply point (EMT tender 24/141/2 annex, Feb 2025), the La Elipa 20 MW substation (works award 30 Sep 2026), charger counts, 2021 counts and the Las Tablas capacity of 620. All were taken from research/ files that the research agent sourced. I did not re-open these URLs in this task.
- D: allocation, energy and power, depot runs, simultaneity 0.58.
- P: Fuencarral's 60 chargers, the grid-node spare capacity and the Las Tablas location.
- A: detour 1.30, cap tolerance 10%, reserve spread, Las Tablas opening 2031 and active cap of 561, La Elipa counted as Evidenced, Opportunity labels kept.

## Not done or open
- conversion_year (roadmap half), File_3.csv itself (roadmap half writes it).
- Not tested here: running the notebook on pandas 2. The code avoids pandas 3-only features.
- Not found: the Las Tablas connection MW and opening year.
- Team decisions:
  - Five depots or four.
  - Whether La Elipa's planned 20 MW counts as Evidenced.
  - Whether the six lines keep the Opportunity label or become Not_feasible.
- Caveat: night-line buses (92 peak buses) run inside the charging window but are counted in the brief's night energy.

## Assumptions introduced (pipeline/gates/assumptions/nb2-depots.csv)
- Five-depot set. Team decision.
- La Elipa connection of 20 MW tagged Evidenced. Team decision.
- Connection is the contracted P6 power.
- Detour factor 1.30.
- Line empty-running model.
- Cap tolerance 10%.
- 2021 cap shares (V).
- Depot runs added to duties.
- Simultaneity 0.58.
- Fuencarral has 60 chargers (P).
- Grid-node alternative rule (P).
- Low, high and announced-2030 connection values.
- Reserve spread rule.
- Opportunity labels kept. Team decision.
- Usable battery in the opportunity case.
- Night lines run inside the charging window (open).
- Las Tablas opening year.
- Las Tablas active cap.
- Las Tablas location (P).
- Las Tablas connection MW: not_found.
