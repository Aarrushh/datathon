"""Gate C: check that every assumption in register/assumptions/ is in register/assumptions_register.csv.

This script used to append the missing rows to the assumptions register. A check must not change
what it checks (rules R-04 and R-10), so it now only reads; merge_register builds the register.
The rows it would have added are listed when the check fails."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

from pathlib import Path
import pandas as pd

P = Path(__file__).resolve().parents[2]
need(P / "register/assumptions")
REG = need(P / "register/assumptions_register.csv")
reg = pd.read_csv(REG, dtype=str)
cols = list(reg.columns)

# reviewer status for the new gate C rows, keyed by (owner, row index)
ST = {
    ("nb2-depots", 0): (
        "needs-team-decision",
        "Five vs four depots; four-site case makes Fuencarral 3.6x its contract",
    ),
    ("nb2-depots", 1): (
        "needs-team-decision",
        "20 MW confirmed live but planned (site has 43.6 kW today); write 'planned' beside Evidenced or use Estimated",
    ),
    ("nb2-depots", 2): (
        "tested-holds",
        "All four P6 sums confirmed in tender annex; 23-24 h period changes no label. Deviates from spec main method (chargers x kW x simultaneity), which is shown as alternative",
    ),
    ("nb2-depots", 3): ("tested-holds", "1.2/1.4 move no line"),
    ("nb2-depots", 4): (
        "tested-holds",
        "Duty-level depot runs computed; H1 still 95.5% of duties",
    ),
    ("nb2-depots", 5): (
        "tested-holds",
        "5%/20% move 12/16 lines; no label change reported",
    ),
    ("nb2-depots", 6): ("tested-holds", "2021 counts confirmed in brief section 4.2"),
    ("nb2-depots", 7): (
        "tested-holds",
        "Duties over range 74 -> 95; 2,011 of 2,106 duties fit",
    ),
    ("nb2-depots", 8): ("tested-holds", "Charger hypothesis changes no label"),
    ("nb2-depots", 9): ("tested-holds", "Fuencarral Critical with 20 or 60 chargers"),
    ("nb2-depots", 10): (
        "tested-holds",
        "Entrevias turns Upgrade; Fuencarral and Sanchinarro stay Critical",
    ),
    ("nb2-depots", 11): (
        "tested-holds",
        "Labels move at Carabanchel, La Elipa, Sanchinarro, Entrevias; Fuencarral Critical in every case",
    ),
    ("nb2-depots", 12): (
        "open",
        "La Elipa gets 329 peak + 34 reserve = 363 buses against 318 places (V); spread rule untested",
    ),
    ("nb2-depots", 13): (
        "needs-team-decision",
        "Not_feasible case leaves File 3 unchanged",
    ),
    ("nb2-depots", 14): ("tested-holds", "Fixed parameters only"),
    ("nb2-depots", 15): (
        "open",
        "92 night-line peak buses run inside the charging window; M20 to treat",
    ),
    ("nb2-depots", 16): ("open", "No opening date published; what-if only"),
    ("nb2-depots", 17): ("tested-holds", "Not binding (9 and 314 buses)"),
    ("nb2-depots", 18): ("open", "Approximate point"),
    ("nb2-depots", 19): ("open", "not_found; Las Tablas correctly kept out of File 3"),
    ("nb2-roadmap", 0): ("needs-team-decision", "2,210 vs 2,150"),
    ("nb2-roadmap", 1): (
        "tested-holds",
        "Sweep 1.05-1.20: S1 capex 1,197-1,405 M EUR; labels unchanged",
    ),
    ("nb2-roadmap", 2): (
        "tested-fails",
        "Premium per tonne flips: -3.5 EUR/t at 12 y, 715 at 15 y, 1,275 at 18 y. The price of acceleration is not robust",
    ),
    ("nb2-roadmap", 3): (
        "open",
        "No source for reinforcing Fuencarral and Entrevias by 2028; 2029 costs 87 kt and reshapes the profile; the 2032 year depends on it",
    ),
    ("nb2-roadmap", 4): (
        "tested-holds",
        "8 MW confirmed live (29/03/2026); 2027 is D (12 months of works)",
    ),
    ("nb2-roadmap", 5): ("tested-holds", "32 months from 30 Sep 2026 confirmed live"),
    ("nb2-roadmap", 6): (
        "needs-team-decision",
        "Time-aware order puts Ready La Elipa last; File 3 reader will see a Ready depot converted last",
    ),
    ("nb2-roadmap", 7): ("open", "Profile shown per sweep"),
    ("nb2-roadmap", 8): (
        "tested-holds",
        "70 and 65 confirmed live in the 2026 and 2027 budget notes",
    ),
    ("nb2-roadmap", 9): ("tested-holds", "(462-76)/5 = 77.2 recomputed"),
    ("nb2-roadmap", 10): (
        "needs-team-decision",
        "Floor lifts S0 2035 from 55.8% to 76.5%; must be argued as an adjustment",
    ),
    ("nb2-roadmap", 11): ("tested-holds", "Policy confirmed live"),
    ("nb2-roadmap", 12): ("open", "Not re-checked at gate C"),
    ("nb2-roadmap", 13): ("open", ""),
    ("nb2-roadmap", 14): ("tested-holds", "Fleet-share split within +1.6% / -7.0% CO2"),
    ("nb2-roadmap", 15): ("open", ""),
    ("nb2-roadmap", 16): (
        "tested-holds",
        "38,983 confirmed live; sweep moves S1 capex 1,251-1,351",
    ),
    ("nb2-roadmap", 17): ("tested-holds", "56,780 confirmed live"),
    ("nb2-roadmap", 18): (
        "tested-holds",
        "150 EUR/kW confirmed in source text; 25.6 MW for 3.8 M EUR looks low for new feeders, but 5x would add only ~15 M EUR (1%)",
    ),
    ("nb2-roadmap", 19): ("open", ""),
    ("nb2-roadmap", 20): ("open", ""),
    ("nb2-roadmap", 21): ("tested-holds", "151.5 M / 520 confirmed live"),
    ("nb2-roadmap", 22): (
        "needs-team-decision",
        "134 M EUR of committed depot works (La Elipa 112.1, Sanchinarro 12.6, Carabanchel 9.5) left out of capex_meur; brief asks for charger/depot/grid investment",
    ),
    ("nb2-roadmap", 23): ("open", "6 lines, 30 buses"),
    ("nb2-roadmap", 24): ("tested-holds", "As the brief requires"),
    ("nb2-roadmap", 25): ("open", "Supplementary"),
    ("nb2-roadmap", 26): (
        "open",
        "382 in 2018 recomputed from the register (mostly CNG buses); whether EMT can sustain 382 electric buses a year is untested; 300/yr gives 2033",
    ),
}

have = set(zip(reg["owner"], reg["variable"]))
n = int(reg["id"].str[3:].astype(int).max())
new = []
for f in sorted((P / "register/assumptions").glob("*.csv")):
    owner = f.stem
    a = pd.read_csv(f, dtype=str)
    for i, r in a.iterrows():
        if (owner, r["variable"]) in have:
            continue
        n += 1
        st, note = ST.get((owner, i), ("open", ""))
        new.append(
            {
                "id": f"AS-{n:03d}",
                "gate": "C",
                "owner": owner,
                "source_file": f.name,
                "variable": r["variable"],
                "value_or_range": r["value_or_range"],
                "class": r["class"],
                "evidence_url": r["evidence_url"],
                "why_it_matters": r["why_it_matters"],
                "sensitivity_check": r["sensitivity_check"],
                "model": r["model"],
                "builder_status": r["status"],
                "status": st,
                "gate_note": note,
            }
        )
missing = [(r["owner"], r["variable"]) for r in new]
print("not in the register", len(new), "| register rows", len(reg))
print(reg["status"].value_counts().to_dict())
check(
    "every assumption of every topic file has an entry in the register",
    len(reg) > 0 and not new,
    "all found" if not new else f"{len(new)} missing, first: {missing[:5]}",
)
check(
    "no register ID is repeated",
    bool(reg["id"].is_unique),
    f"{len(reg)} rows, {reg['id'].nunique()} IDs",
)
finish()
