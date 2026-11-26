"""Write pipeline/register/assumptions/nb2-roadmap.csv (assumptions and proxies introduced by the roadmap half of NB2).
URLs are copied from the research tables, not typed. Run: pipeline/.venv/Scripts/python.exe -I pipeline/analysis/plan/nb2_roadmap_assumptions.py
"""

from pathlib import Path
import csv
import json

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "evidence" / "tables"


def url(table, col, startswith):
    with open(R / table, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r[col].startswith(startswith)]
    assert rows, (table, startswith)
    return rows[0]["source_url"]


P = json.loads(
    (ROOT / "analysis" / "handoff" / "params.json").read_text(encoding="utf-8")
)
U_CHARTER = P["PUBLISHED"]["url"]
U_FLEET = P["RAW_FILES"]["fleet"][1]
U_SANCH = url("announced_plans.csv", "item", "Depot capacity: 114 inverted-pantograph")
U_ELIPA = url("announced_plans.csv", "item", "Depot capacity: new La Elipa")
U_B26 = url("announced_plans.csv", "item", "Budget 2026")
U_B27 = url("announced_plans.csv", "item", "Budget 2027")
U_TED90 = url("announced_plans.csv", "item", "Tender notice (TED): lot 1")
U_ART = url("announced_plans.csv", "item", "Tender announced: 30 articulated")
U_NOCNG = url("announced_plans.csv", "item", "Stated policy: no more CNG")
U_H2 = url("announced_plans.csv", "item", "Hydrogen: station opened")
U_CHG = url(
    "unit_costs.csv", "item", "Charger and pantograph equipment per charging position"
)
U_WORKS = url("unit_costs.csv", "item", "Depot civil works per charging position")
U_GRID = url("unit_costs.csv", "item", "Grid connection fee per MW")
U_FEDER = url("unit_costs.csv", "item", "Grid connection reinforcement, EMT's own")
U_CNGBUS = url("unit_costs.csv", "item", "New CNG bus, standard 12 m (EMT award 2021")
U_CHGLO = url("unit_costs.csv", "item", "Depot charger, plug-in, installed (Entrevias")
U_CHGHI = url(
    "unit_costs.csv", "item", "Pantograph installation booked in the 2025 accounts"
)
U_SANCH_TENDER = url("unit_costs.csv", "item", "Depot electrification, tender estimate")
M = "NB2 roadmap"

rows = [
    (
        "fleet_total 2026-2035",
        "2,210 constant (D baseline); no fleet-size plan found",
        "A",
        U_CHARTER,
        "Sets how many buses S1 must buy and the identity n_bev+n_h2+n_cng",
        "Reserve sweep: fleet 2,100-2,400 gives S1 capex 1,262-1,470 M EUR",
        "M12",
        "open: team may adopt 2,150 (EMT page Jul 2026)",
    ),
    (
        "buses per peak bus",
        "1.105 (2,210 / 2,000); sweep 1.05-1.20",
        "D",
        U_FLEET,
        "Buses each line needs when it converts; works positions; S0 line coverage",
        "Reserve sweep and MC uniform(1.05, 1.15)",
        "M11, M12",
        "tested",
    ),
    (
        "service life of CNG and BEV buses",
        "13 years (range 12 to 15): yearly median leaving age of the 388 CNG buses that left EMT's register in 2022-2026, "
        "weighted by buses, 12.52 years, rounded; replaces 15 years (A)",
        "D",
        U_FLEET,
        "Retirements, S0 renewal floor, early-retirement value, acceleration premium",
        "Retest at 12, 13, 14, 15 years (and 18, outside the register range): at every life from 12 to 15 no tested conversion order "
        "is cheaper than the chosen one and S1 costs less per tonne than S0 (1,510-1,653 against 2,463-2,650 EUR/t). "
        "Premium -3.3 EUR/t (12 y), 198.0 (13 y), 624.2 (14 y), 714.6 (15 y): it still changes sign at 12 years",
        "M12, M14, M15",
        "tested in NB2b section 16, saved in analysis/handoff/roadmap_bus_life_retest.csv: value replaced by the register value; "
        "the two cost checks hold at every life the register supports; the premium is reported as a range (-3.3 to 714.6 EUR/t), not as one number",
    ),
    (
        "Critical depots reinforced and usable from",
        "2028; sweep 2029, 2030",
        "A",
        U_SANCH,
        "Caps S1 conversions at Fuencarral, Entrevias, Sanchinarro before that year",
        "2029: S1 profile 51/69/50/788/790 and 87 kt less CO2 avoided",
        "M11",
        "tested",
    ),
    (
        "Sanchinarro connection from 2027",
        "8 MW main (plus 5 MW backup not counted)",
        "V",
        U_SANCH,
        "Lets Sanchinarro electrify 63% of its night energy in 2027",
        "High case counts 13 MW: Sanchinarro Ready",
        "M11, M14",
        "used",
    ),
    (
        "La Elipa usable from",
        "2029 (award 30 Sep 2026 + 32 months); 0.04 MW before",
        "D",
        U_ELIPA,
        "La Elipa lines cannot convert before 2029; it takes the last place in the depot order",
        "Four-depot sweep (never reopens); MC uniform(0, 20) MW",
        "M11",
        "tested",
    ),
    (
        "depot order rule",
        "sort by year the depot can be Ready, then enabling cost per bus",
        "A",
        "",
        "Refines the agreed 'Ready first, then lower enabling cost' with timing; La Elipa goes last",
        "depot_static (File 3 label only) and city-wide ranking compared: 756 and 745 kt vs 843 kt",
        "M11",
        "team decision to confirm",
    ),
    (
        "year assignment",
        "contiguous rank blocks; least sum of squared gaps to 1/5 of buses per year, subject to depot headroom",
        "A",
        "",
        "Makes the yearly bus requirement as even as depot sequencing allows",
        "Profile shown for every sweep",
        "M11",
        "used",
    ),
    (
        "S0 2026 and 2027 deliveries",
        "70 and 65 zero-emission buses",
        "V",
        U_B26 + " ; " + U_B27,
        "S0 adjusted pace",
        "Unadjusted 77.2 a year printed beside it",
        "M12",
        "used",
    ),
    (
        "S0 pace 2028-2035",
        "77.2 a year (2021-2025 pace), integer by cumulative rounding",
        "A",
        U_FLEET,
        "S0 fleet, CO2 and capex",
        "Unadjusted path printed (2030: 38.4% vs 39.0%)",
        "M12",
        "used",
    ),
    (
        "S0 renewal floor",
        "from 2028, buy at least as many electric buses as CNG buses reaching the bus life (13 years)",
        "A",
        U_NOCNG,
        "Binds 2030-2035 (109, 365, 231, 233, 104, 304 buses); S0 reaches 94.9% in 2035 instead of 55.8%",
        "Without floor: 55.8% in 2035",
        "M12",
        "used; argue in report",
    ),
    (
        "no CNG bus bought in S0",
        "0",
        "V",
        U_NOCNG,
        "No CNG price needed",
        "-",
        "M12, M14",
        "used",
    ),
    (
        "hydrogen fleet",
        "10 retained to 2035, none added",
        "V",
        U_H2,
        "n_h2 = 10 in all rows",
        "-",
        "M12",
        "used",
    ),
    (
        "S0 2026-2027 size split",
        "2026: 50 standard + 20 articulated; 2027: 55 + 10",
        "D",
        U_TED90 + " ; " + U_ART,
        "S0 bus capex in 2026-2027",
        "-",
        "M14",
        "used",
    ),
    (
        "S0 line states",
        "same rank order; a line converts once cumulative electric stock covers its peak x 1.105",
        "A",
        "",
        "S0 km, energy and CO2",
        "Fleet-share split compared: CO2 within +1.6% to -7.0%",
        "M13",
        "used",
    ),
    (
        "electric buses replaced at 15 years",
        "now at the bus life found for CNG buses, 13 years: like for like, priced as standard (17, 19, 32, 56, 50 buses in 2031-2035)",
        "A",
        U_FLEET,
        "Same in both scenarios; adds 107.0 M EUR to each",
        "-",
        "M12, M14",
        "used",
    ),
    (
        "charger cost per position",
        "38,983 EUR; sweep 26,333 and 83,324",
        "D",
        U_CHG + " ; " + U_CHGLO + " ; " + U_CHGHI,
        "One position per active electric bus (brief 4.5; a converting line's buses / 1.105, whole positions; D-072)",
        "S1 capex 1,485-1,549 M EUR",
        "M14",
        "tested",
    ),
    (
        "depot works per position",
        "56,780 EUR at every depot (D-072; charger + works = 95,763 EUR, EMT's Carabanchel all-in); high 112,636",
        "D",
        U_WORKS + " ; " + U_SANCH_TENDER,
        "Enabling cost; depot order",
        "MC triangular(56,780, 56,780, 112,636)",
        "M14",
        "tested",
    ),
    (
        "grid reinforcement per MW",
        "150,000 EUR (cross-check 128,031 from EMT contracts); low 58,537, high 300,000 (A)",
        "P",
        U_GRID + " ; " + U_FEDER,
        "Grid capex (3.8 M EUR in S1)",
        "MC triangular(58,537, 150,000, 300,000)",
        "M14",
        "tested; small effect",
    ),
    (
        "timing of works and grid capex",
        "booked the year before the converting line needs it (2026 at the earliest)",
        "A",
        "",
        "Capex profile by year",
        "-",
        "M14",
        "used",
    ),
    (
        "cost basis",
        "all unit costs used as constant 2025 euros without escalation; VAT not stated in some sources",
        "A",
        U_CHG,
        "capex_meur level",
        "-",
        "M14",
        "open",
    ),
    (
        "CNG residual value",
        "straight line over the bus life (13 years) at 291,346 EUR (2021 award, 2021 euros)",
        "D",
        U_CNGBUS,
        "Value of early-retired CNG buses: S1 137.7 M EUR (1,623 buses), S0 4.9 M EUR (165 buses)",
        "Over bus lives of 12 to 15 years: S1 109.7 to 183.9 M EUR, S0 1.3 to 18.0 M EUR",
        "M14",
        "used",
    ),
    (
        "committed projects outside capex_meur",
        "inside capex_meur since D-072 (the variable keeps its earlier name): La Elipa 112.1 M (Oct 2026 to May 2029), Sanchinarro 12.6 M (Apr 2026 to Mar 2027), Carabanchel articulated points 9.5 M (2027, A); the 466 positions they pay for are not charged again",
        "A",
        U_ELIPA + " ; " + U_SANCH,
        "Equal in both scenarios; premium unchanged; adds 134.2 M EUR to the capex of every path",
        "-",
        "M14",
        "decided: D-072",
    ),
    (
        "terminal chargers for the six Opportunity lines",
        "not costed (no sourced unit cost)",
        "A",
        "",
        "S1 capex slightly understated",
        "-",
        "M14",
        "open",
    ),
    (
        "hydrogen production emissions",
        "not added (zero tailpipe, as the brief requires); same in both scenarios",
        "V",
        "",
        "co2_t",
        "-",
        "M13",
        "used",
    ),
    (
        "MC distributions",
        "connection uniform(low, high); nearest rule p=0.2; lines 27/70/136/141 articulated p=0.5; kWh/km x tri(0.9,1.0,1.2); reserve uniform(1.05,1.15)",
        "A",
        "",
        "Bands for managed MW, labels, capex, CO2",
        "1,000 draws, seed 20261115, plan fixed",
        "M15",
        "supplementary",
    ),
    (
        "delivery capacity for the earliest credible year",
        "382 buses a year from 2028 (EMT's best year in the register, 2018)",
        "D",
        U_FLEET,
        "Earliest credible year 2032",
        "300/yr: 2033; 250/yr: 2034",
        "M14",
        "used",
    ),
    (
        "nb2-roadmap renewal floor first year",
        "2028, the first year with no order; in 2026 and 2027 S0 deliveries stay at the ordered 70 and 65, "
        "and a CNG bus past the bus life stays in service until a new bus arrives",
        "A",
        U_B26 + " ; " + U_B27,
        "Keeps the two ordered years (V) as they are when the bus life is 13 years: 55 CNG buses past 13 years stay through 2026, none after 2027",
        "With a bus life of 15 years the floor never binds in 2026-2027 (67 and 39 buses due against 70 and 65 ordered), "
        "so the roadmap gives the same numbers as before the change (premium 714.6 EUR/t)",
        "M12",
        "tested in NB2b section 16 (the 15-year row of analysis/handoff/roadmap_bus_life_retest.csv reproduces the earlier result)",
    ),
]
out = ROOT / "register" / "assumptions" / "nb2-roadmap.csv"
with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(
        [
            "variable",
            "value_or_range",
            "class",
            "evidence_url",
            "why_it_matters",
            "sensitivity_check",
            "model",
            "status",
        ]
    )
    for r in rows:
        w.writerow([r[0], r[1], r[2], r[3], r[4], r[5], f"{M} {r[6]}", r[7]])
print("written", out, len(rows), "rows")
