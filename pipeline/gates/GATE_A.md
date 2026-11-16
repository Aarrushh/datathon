# Gate A: Evidence (review, 15 Nov 2026)

## 1. What we just did
- Downloaded 53 raw files (timetable, bus counts, calendar, ridership, fleet, peers). All checksums match.
- Set the reference day: timetable Wed 18 Nov 2026, bus counts Wed 30 Sep 2026 (latest published).
- Fixed the emission factors: electricity 108.4 g CO2/kWh; gas (CNG) 2.787 kg CO2e per kg.
- Gathered depot, fleet, plan, cost and peer evidence.
- Re-opened 40 sources: all 40 support their values.

## 2. The story so far
- **Line: supported, first screen only.** 226 of 232 lines average under the 300 km range per bus (205 under the 240 km articulated range). 22 sit within one bus of the limit. Each bus's full day is not yet checked.
- **Depot: supported, provisional.** Carabanchel needs 15.3 MW if charging is spread over the night, 45.8 MW if all buses charge at once, against 17.3 MW contracted. Other depots have 2.65-7.75 MW against 13-16 MW needed.
- **City: not yet tested.** Early sign: 100% by 2030 means 350 new buses a year against 76 so far; about 1.09 billion euros for buses.

## 3. Assumptions we have to test
| Assumption | Why it matters | How we test it | Status |
|---|---|---|---|
| 30 Sep bus counts stand in for 18 Nov | Peak buses per line | Same gap in 2025: 0.07% | tested, holds |
| Contracted power is the night limit | Ready or Critical | Tariff hours, see 4 | open |
| Only line 34 is proven articulated | Energy per line | Demand fallback, sweep | open |
| La Elipa closed until mid-2029 | File 3 depot row | Run four and five depots | team decision |
| S0 buys 70, 65, then 76 a year | Cost of speeding up | 36-41% range in 2030 | open |
| Electric buses per depot | Today's load | Proxy only | open |
| Paris network reading A or B | Peer comparison | Team picks | team decision |

## 4. Problems and gaps
- The 2026 bus-count .csv stops at 31 Aug; only the .zip has 30 Sep. Gate B must read the .zip.
- Quoted MW is the night tariff value, from midnight. From 23:00 to 24:00 Fuencarral has 3.9 MW, not 7.75.
- Fuencarral's "20 chargers" means "20 buses connected". Plug totals conflict (160 vs 63).
- The 2030 target covers "the 2,000 buses in service", not the whole fleet.
- 365 x one weekday gives 123.7 M km a year, against 101.9 M published. The brief requires it; disclose it.
- Not found: Las Tablas power, Spanish grid cost per MW (German proxy), Helsinki total fleet.

## 5. Verdict: GO
Nothing blocking. Gate B builds the line model (NB1): km and peak buses per line, bus size, each bus's day against range, CO2 avoided per line.
