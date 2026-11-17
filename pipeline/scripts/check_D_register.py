"""Gate D: merge new register/assumptions/*.csv rows into register/assumptions_register.csv.
Keeps existing ids; appends new rows as gate D; updates status of earlier rows that gate D tested."""

from pathlib import Path
import pandas as pd

P = Path(__file__).resolve().parents[1]
REG = P / "register/assumptions_register.csv"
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
for (o, v), (st, note) in UPD.items():
    m = (reg.owner == o) & (reg.variable == v)
    if m.any():
        reg.loc[m, "status"] = st
        reg.loc[m, "gate_note"] = (
            reg.loc[m, "gate_note"].fillna("") + " | " + note
        ).str.strip(" |")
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
out = pd.concat([reg, pd.DataFrame(new, columns=cols)], ignore_index=True)
assert out["id"].is_unique
out.to_csv(REG, index=False, encoding="utf-8")
print(
    "added",
    len(new),
    "rows; total",
    len(out),
    "ids",
    new[0]["id"] if new else "-",
    "to",
    new[-1]["id"] if new else "-",
)
print(out[out.gate == "D"]["status"].value_counts().to_dict())
print(out["status"].value_counts().to_dict())
print(out[out.status == "needs-team-decision"][["id", "gate", "variable"]].to_string())
