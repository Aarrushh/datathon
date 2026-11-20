"""Gate D: check that every assumption in register/assumptions/ is in register/assumptions_register.csv,
and that no earlier entry that stage D tested is still recorded as open.

This script used to append rows to the assumptions register and change statuses in it. A check
must not change what it checks (rules R-04 and R-10), so it now only reads; merge_register builds
the register. The rows it would have added are listed when the check fails."""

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

ST = {
    ("nb3-benchmark", 0): (
        "open",
        "Builder reports Tue 17 Nov gives the same trips; not re-run by gate D",
    ),
    ("nb3-benchmark", 1): (
        "needs-team-decision",
        "Reading B 303 lines / 523,071 km vs A 254 / 449,719 (-14.0%); Keolis lot (1 Nov 2025) in neither; brief keeps transferred lines in the perimeter",
    ),
    ("nb3-benchmark", 2): (
        "tested-holds",
        "Helsinki 390 lines reproduced from the feed; matches the brief's 'distinct bus lines' rule. HSL publishes 268 routes: disclose",
    ),
    ("nb3-benchmark", 3): (
        "open",
        "Shape-length km for Berlin, Brussels, Paris not re-run by gate D",
    ),
    ("nb3-benchmark", 4): ("open", "Only Paris affected (3 trips); not re-run"),
    ("nb3-benchmark", 5): (
        "tested-holds",
        "Helsinki feed has no frequencies.txt (checked)",
    ),
    ("nb3-benchmark", 6): (
        "needs-team-decision",
        "2030 (Aug/Nov 2024) vs 2033 (Aug 2023); Nov 2024 wording covers the 2,000 buses in service. Gate C earliest credible year is 2032",
    ),
    ("nb3-benchmark", 7): ("open", ""),
    ("nb3-benchmark", 8): (
        "tested-holds",
        "HSL 93 M and BVG 89.7 M confirmed live; week-mix ratios 1.03-1.10",
    ),
    ("nb3-benchmark", 9): (
        "open",
        "8% subcontracted share confirmed at gate A; ~1.01 ratio not recomputed",
    ),
    ("nb3-benchmark", 10): (
        "open",
        "Network km per bus is a coarse H1 test; the duty test (NB4) is the real one",
    ),
    ("nb3-benchmark", 11): ("open", "not_found; Paris km unvalidated"),
    ("nb4-simulation", 0): (
        "tested-holds",
        "390 / 444 kWh recomputed on all 25,852 duty rows",
    ),
    ("nb4-simulation", 1): ("open", "Not swept"),
    ("nb4-simulation", 2): (
        "tested-holds",
        "93 short with depot runs, 72 without, recomputed",
    ),
    ("nb4-simulation", 3): (
        "open",
        "Shortfall 7.55 MWh/day (1.6%) left uncharged; real operation would need a top-up or a vehicle swap",
    ),
    ("nb4-simulation", 4): ("open", "85 night duties charged outside 23:00-06:00"),
    ("nb4-simulation", 5): (
        "open",
        "Builder sensitivity (503 early pull-outs) not re-run by gate D",
    ),
    ("nb4-simulation", 6): ("tested-holds", "Same definition as File 3"),
    ("nb4-simulation", 7): (
        "tested-holds",
        "S1 2035 managed peak within -4.7% to +3.9% of File 3 (recomputed)",
    ),
    ("nb4-simulation", 8): (
        "open",
        "2,106 duties vs 2,000 peak buses; unmanaged peak 12-23% below File 3",
    ),
    ("nb4-simulation", 9): (
        "tested-holds",
        "Entrevias gap -2.726 MWh = hydrogen line 145 (recomputed)",
    ),
    ("nb4-simulation", 10): (
        "tested-holds",
        "Sanchinarro 8 MW and La Elipa 32 months confirmed live at gate C",
    ),
    ("nb4-simulation", 11): ("open", "Not swept"),
}
UPD = {  # earlier rows tested at gate D: (owner, variable) -> (status, note)
    ("research-peers", "helsinki_bus_route_types"): (
        "tested-holds",
        "D: route types 701/702/704 only bus types in feed; 390 lines, 289,726.94 km reproduced",
    ),
    ("research-peers", "ze_target_year_rule"): (
        "tested-holds",
        "D: Berlin and Paris clean-only targets confirmed live/frozen; Helsinki 2035 'completely emission-free' is a judgement",
    ),
    ("research-peers", "peer_grid_factor_source"): (
        "tested-holds",
        "D: EEA 2025 values 24/291/160/35 confirmed live",
    ),
}

have = set(zip(reg["owner"], reg["variable"]))
still_open = []
for (o, v), (st, note) in UPD.items():
    m = (reg.owner == o) & (reg.variable == v)
    if not m.any() or (reg.loc[m, "status"] == "open").any():
        still_open.append((o, v))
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
                "gate": "D",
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
check(
    "no earlier assumption that stage D tested is recorded as open or is absent",
    not still_open,
    f"{len(UPD)} tested at stage D"
    + (f"; open or absent: {still_open}" if still_open else ""),
)
print(reg[reg.status == "needs-team-decision"][["id", "gate", "variable"]].to_string())
finish()
