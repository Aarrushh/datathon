# Gate C: depots and roadmap

## 1. What we just did

- Re-read Files 2, 3 and 4 from disk and ran 58 checks of our own. All pass.
- Confirmed NB2 ran top to bottom with no errors.
- Re-opened 19 sources. All confirmed. The depot power figures match EMT's electricity tender.
- Added 47 assumptions to the register (AS-097 to AS-143).

## 2. The story so far

- **Line: supported.** 228 of 234 lines run a full day on one night charge. Counting the trips to and from the depot, 95.5% of bus duties still fit.
- **Depot: supported.** With managed charging (spread over the night), the depots need 71 MW. EMT has 30.9 MW contracted today. Three of the five depots are Critical, meaning they need more than 1.5 times their power. Entrevías needs 5.0 times. Fuencarral is Critical in every test.
- **City: supported, but not by 2030.** No technical barrier blocks 100%. 2030 needs 485 buses in 2028; EMT's best year was 382. Earliest credible year: 2032. Acceleration costs 715 EUR per extra tonne of CO2, a fragile figure.

## 3. Assumptions we have to test

| Assumption | Why it matters | Test | Status |
|---|---|---|---|
| Fuencarral and Entrevías get grid power by 2028 | 2032 depends on it | Find utility or EMT plans | open, no source |
| Buses last 15 years | At 12 years the extra cost is about 0 EUR per tonne; at 18 years it is 1,275 | Sweep | tested-fails |
| 382 electric buses delivered a year | At 300 a year: 2033 | Peer delivery rates | open |
| S0 replaces every gas bus at 15 years | S0 in 2035: 76.5% zero-emission instead of 55.8% | Argue in report | team decision |
| La Elipa's planned 20 MW counts as Evidenced | Makes La Elipa Ready, though it has 0.04 MW today | Label it "planned" | team decision |
| 134 M EUR of committed depot works left out of capex | The brief asks for all depot investment | Add to both scenarios | team decision |

## 4. Problems and gaps

- La Elipa gets 329 buses, or 363 with spares. The new depot holds 318.
- The 715 EUR per tonne is mostly timing. In 2035, S0 still has 520 gas buses to replace, about 320 M EUR.
- Depot-led ordering spends 599 M EUR by 2028; city-wide ordering spends 58 M EUR. It does not win on every measure.
- Grid work costs 3.8 M EUR for 25.6 MW, which looks low. Five times more would add 1%.
- "Contracted power" is a billing limit, not cable capacity. The report must say so.
- Not yet run on pandas 2 (Colab).

## 5. Verdict: GO

Nothing blocks. Gate D builds NB3 (peer cities, File 1), NB4 (checks, day simulation, HTML) and tests pandas 2.
