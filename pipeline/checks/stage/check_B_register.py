"""Gate B: check that every assumption in register/assumptions/ is in register/assumptions_register.csv.

This script used to append the missing rows to the assumptions register. A check must not change
what it checks (rules R-04 and R-10), so it now only reads; merge_register builds the register.
The rows it would have added are listed when the check fails."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

from pathlib import Path
import pandas as pd

G = Path(__file__).resolve().parents[3] / "pipeline/register"
need(G / "assumptions")
reg = pd.read_csv(need(G / "assumptions_register.csv"), dtype=str)
REVIEW = {  # variable -> (status, gate note) for rows introduced at Gate B (nb1-lines)
    "supply_date_for_peak_buses": (
        "tested-holds",
        "Gate A: same-gap test on 2025 gave 0.07%. Supply file ends 30 Sep 2026; no Nov date exists.",
    ),
    "peak_buses_no_supply_record": (
        "tested-holds",
        "Only SE730/SE766 lack supply rows; both 1 bus, 41 km and similar. Effect negligible. List in report.",
    ),
    "ridership_date": (
        "tested-holds",
        "Reproduced: 1,804,139 passengers on 30 Sep 2026, 232 lines, zero difference.",
    ),
    "articulated_evidence_selection": (
        "open",
        "Line 27 tagged V in lines_core but its sources are Wikipedia (P) and a 2012 article; P would be fairer.",
    ),
    "line_70_articulated": (
        "open",
        "Live Wikipedia infobox confirms 'Citaro C2G GNC' only. No official source.",
    ),
    "articulated_in_service_cap": (
        "open",
        "Cap 76 ignores up to 20 articulated buses on the Metro L6 replacement (research row, Sep 2025). If still running, cap is about 65.",
    ),
    "articulated_demand_proxy_lines": (
        "open",
        "Pure proxy; bus-size sweep due at depot gate.",
    ),
    "ze_lines_standard": (
        "tested-holds",
        "Register has 0 articulated electric buses on 31 Dec 2025, so ZE lines cannot be articulated.",
    ),
    "opportunity_rule": (
        "needs-team-decision",
        "Rule 2 lets the team choose. Reproduced 0.1-1.9 min per arrival. Lines 200/203 run to about 24:00, inside the 23:00 window.",
    ),
    "opportunity_charger_power": (
        "open",
        "360 kW is not a brief parameter; label supplementary justification only.",
    ),
    "terminal_recovery_time_usable": (
        "open",
        "Feed has no layovers (median gap 13 s, reproduced). Not testable from the feed.",
    ),
    "duty_definition": (
        "open",
        "Reviewer sweep: +10/20/30 km depot running per duty -> 94/112/133 duties over range (4.5/5.3/6.3%), 31/33/36 lines.",
    ),
    "span_proxy_speed": ("open", "Sensitivity only; not reproduced."),
    "plug_in_hybrids_not_ze": (
        "needs-team-decision",
        "Reproduced: ZE 2020 = 76 pure or 81 with hybrids -> pace 77.2 or 76.2; research file uses 76. NB2 must pick one.",
    ),
    "fleet_age_definition": ("open", "Not reproduced at Gate B."),
    "temporary_line_type": (
        "open",
        "Affects line_type only. NB1 gives 32 night / 5 university vs Carta 2026: 30 night / 6 university.",
    ),
    "cng_factor_choice": (
        "tested-holds",
        "Live MITECO xlsx re-opened: sheet 10 row 168, 2025 = 2.787.",
    ),
    "annualisation_x365": (
        "tested-holds",
        "Mandatory rule; ratio 1.214 to Carta 2026 km reproduced.",
    ),
}
nums = reg.id.str.extract(r"AS-(\d+)")[0].astype(int)
nxt = nums.max() + 1
new = []
for f in sorted((G / "assumptions").glob("*.csv")):
    d = pd.read_csv(f, dtype=str)
    owner = f.stem
    have = set(reg.loc[reg.owner == owner, "variable"])
    for _, r in d.iterrows():
        if r.variable in have:
            continue
        st, note = REVIEW.get(r.variable, ("open", "added at Gate B, not reviewed"))
        new.append(
            {
                "id": f"AS-{nxt:03d}",
                "gate": "B",
                "owner": owner,
                "source_file": f.name,
                "variable": r.variable,
                "value_or_range": r.value_or_range,
                "class": r["class"],
                "evidence_url": r.evidence_url,
                "why_it_matters": r.why_it_matters,
                "sensitivity_check": r.sensitivity_check,
                "model": r.model,
                "builder_status": r.status,
                "status": st,
                "gate_note": note,
            }
        )
        nxt += 1
print("not in the register", len(new), "| register rows", len(reg))
print(reg.status.value_counts().to_dict())
print(reg.groupby("gate").size().to_dict())
check(
    "every assumption of every topic file has an entry in the register",
    len(reg) > 0 and not new,
    "all found"
    if not new
    else f"{len(new)} missing, first: {[(r['owner'], r['variable']) for r in new[:5]]}",
)
check(
    "no register ID is repeated",
    bool(reg.id.is_unique),
    f"{len(reg)} rows, {reg.id.nunique()} IDs",
)
finish()
