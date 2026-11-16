# Gate B: Lines (review, 15 Nov 2026)

## 1. What we just did
- Ran NB1, the lines notebook: no errors.
- Recounted the lines running on Wed 18 Nov 2026 from the raw timetable: 234, none dropped.
- Recomputed km, peak buses, energy and CO2 for every line with my own code. All match.
- Rebuilt the 31 Dec 2025 fleet from EMT's vehicle register: 2,210 buses, 462 zero-emission. Matches NB1 and the city's 2026 service charter.
- Re-opened 15 sources: 11 confirm. 4 city press pages block automated access; our saved copies hold the quotes.

## 2. The story so far
- **Line: supported.** 228 of 234 lines pass the brief's average test for one overnight charge. A "duty" is one bus's full day. 96.5% of duties (2,032 of 2,106) fit the range; 94.7% if each adds 20 km of depot runs.
- **Depot: not yet tested.** Next gate.
- **City: not yet tested.** Ready inputs: 462 zero-emission buses at start, 77.2 added per year since 2020, 137,911 t CO2 a year avoidable.

## 3. Assumptions we have to test
| Assumption | Why it matters | How we test it | Status |
|---|---|---|---|
| Duties leave out depot runs | More lines over range | NB2 adds them (+20 km: 33 lines, not 26) | open |
| 6 lines top up at line ends with 360 kW (not a brief value) | Opportunity or Not_feasible label | Show both | team decision |
| 76 articulated buses in service | Energy of 5 lines | Up to 20 may serve the Metro 6 replacement; rerun with 65 | open |
| Lines 70, 136, 141 articulated on weak evidence | Same | Swap size, compare | open |
| Plug-in hybrids not zero-emission | Past pace 77.2 or 76.2 per year | Pick one in NB2 | team decision |
| 30 Sep bus counts stand in for 18 Nov | Peak buses | 2025 gap 0.07% | holds |

## 4. Problems and gaps
- Line 27 is tagged "verified" articulated on Wikipedia and a 2012 article. "Proxy" is fairer.
- Lines 200 and 203 run until about midnight, inside the 23:00 charging window.
- NB1 counts 32 night and 5 university lines; the charter says 30 and 6. Labels only.
- Not checked: the pandas 2 run (Colab's version), fleet ages, the first-to-last-trip view.
- On Colab the first cell expects Drive folder MyDrive/Datathon/pipeline. Say so in the notebook.

## 5. Verdict: GO
Nothing blocks. Gate C builds NB2: depot allocation, power and readiness, ranking and years, Files 2-4. It must add depot runs and choose the past pace.
