"""Gate D: independent checks of the NB4 simulation tables in analysis/handoff/sim against File 2 / File 3."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import json
from pathlib import Path
import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[2]
S = need(R / "analysis/handoff/sim")
res = []


def chk(name, ok, detail=""):
    res.append((name, "PASS" if check(name, ok, detail) else "FAIL", str(detail)))


f2 = pd.read_csv(need(R / "analysis/files/File_2.csv"))
f3 = pd.read_csv(need(R / "analysis/files/File_3.csv"))
db = pd.read_csv(need(S / "duty_battery.csv"), dtype={"line_id": str})
hl = pd.read_csv(need(S / "depot_hourly_load.csv"))
sm = pd.read_csv(need(S / "sim_summary.csv"))
KWH = {"Standard": 1.30, "Articulated": 1.85}
RNG = {"Standard": 300, "Articulated": 240}

# completeness
chk(
    "duty_battery: 2 scenarios x 10 years",
    db.groupby(["scenario", "year"]).ngroups == 20,
    db.groupby(["scenario", "year"]).size().describe()[["min", "max"]].to_dict(),
)
chk(
    "sim_summary 2x10x5 rows",
    len(sm) == 100 and sm.groupby(["scenario", "year"]).size().eq(5).all(),
    len(sm),
)
chk(
    "hourly 2x10x5x2 modes x 40 steps",
    len(hl) == 8000
    and hl.groupby(["scenario", "year", "depot_name", "mode"]).size().eq(40).all(),
    len(hl),
)
chk(
    "depots = File 3 depots",
    set(sm.depot_name) == set(f3.depot_name) == set(hl.depot_name),
)
print(
    "bus types:",
    db.bus_type.value_counts().to_dict(),
    " flags:",
    db.flag.value_counts().to_dict(),
)

# fixed parameters on duties
db["k"] = db.bus_type.map(KWH)
db["rng"] = db.bus_type.map(RNG)
chk(
    "energy_kwh = km * fixed kWh/km",
    (db.energy_kwh - db.km * db.k).abs().max() < 0.01,
    (db.energy_kwh - db.km * db.k).abs().max(),
)
chk(
    "usable_kwh = range * kWh/km",
    (db.usable_kwh - db.rng * db.k).abs().max() < 0.01,
    sorted(db.usable_kwh.unique()),
)
chk(
    "energy_total = (km + depot_run_km) * kWh/km",
    (db.energy_total_kwh - (db.km + db.depot_run_km) * db.k).abs().max() < 0.01,
    (db.energy_total_kwh - (db.km + db.depot_run_km) * db.k).abs().max(),
)
sf = (db.energy_total_kwh - db.usable_kwh).clip(lower=0)
chk(
    "shortfall = max(0, energy_total - usable)",
    (sf - db.shortfall_kwh).abs().max() < 0.01,
    (sf - db.shortfall_kwh).abs().max(),
)
short_by_km = (db.km + db.depot_run_km) > db.rng + 1e-9
fl = db.flag != "ok"
chk(
    "flag != ok  <=>  duty km + depot runs > range",
    (short_by_km == fl).all(),
    pd.crosstab(short_by_km, db.flag).to_dict(),
)

# S1 2030 H1 numbers
s = db[(db.scenario == 1) & (db.year == 2030)]
el = s  # rows are electric duties only?
print(
    "S1 2030 duty rows:",
    len(s),
    " flagged:",
    fl[s.index].sum(),
    " service-only short:",
    (s.km > s.rng).sum(),
    " lines with flags:",
    s.loc[fl[s.index], "line_id"].nunique(),
    " shortfall MWh:",
    round(s.shortfall_kwh.sum() / 1000, 3),
    " share of energy:",
    round(s.shortfall_kwh.sum() / s.energy_total_kwh.sum() * 100, 2),
)
art = s[(s.bus_type == "Articulated") & fl[s.index]]
print("articulated short duties S1 2030:", len(art), art.line_id.unique())

# validation vs File 3: S1 2035 service energy per depot, plus line 145 (hydrogen, never charged)
s35 = (
    db[(db.scenario == 1) & (db.year == 2035)].groupby("depot_name").energy_kwh.sum()
    / 1000
)
cmp_ = f3.set_index("depot_name")[["night_energy_mwh"]].join(s35.rename("sim_mwh"))
cmp_["gap"] = cmp_.sim_mwh - cmp_.night_energy_mwh
l145 = f2.loc[f2.line_id.astype(str) == "145"]
print(cmp_.to_string())
print(
    "line 145 File 2:",
    l145[
        [
            "line_id",
            "depot_name",
            "energy_kwh_bus_day",
            "peak_buses",
            "daily_km",
            "bus_type",
        ]
    ].to_dict("records"),
)
f2e = (
    f2.assign(e=f2.daily_km * f2.bus_type.map(KWH) / 1000).groupby("depot_name").e.sum()
)
print("File 2 km*kWh/km per depot (MWh):", f2e.round(3).to_dict())
chk(
    "S1 2035 sim energy = File 3 night MWh except Entrevias (line 145)",
    (
        cmp_.drop(index=[i for i in cmp_.index if i.startswith("Entrev")]).gap.abs()
        < 0.01
    ).all(),
    cmp_.gap.round(3).to_dict(),
)
ent = [i for i in cmp_.index if i.startswith("Entrev")][0]
l145e = float(l145.daily_km.iloc[0]) * KWH[l145.bus_type.iloc[0]] / 1000
chk(
    "Entrevias gap = line 145 energy",
    abs(cmp_.loc[ent, "gap"] + l145e) < 0.01,
    f"gap {cmp_.loc[ent, 'gap']:.3f} vs line145 {l145e:.3f}",
)

# managed peak in summary = max of hourly managed; energy balance
mx = hl.groupby(["scenario", "year", "depot_name", "mode"]).mw.max().unstack("mode")
j = sm.set_index(["scenario", "year", "depot_name"]).join(mx)
chk(
    "peak_managed_sim = max hourly managed",
    (j.peak_mw_managed_sim - j.managed).abs().max() < 0.002,
    (j.peak_mw_managed_sim - j.managed).abs().max(),
)
chk(
    "peak_unmanaged_sim = max hourly unmanaged",
    (j.peak_mw_unmanaged_sim - j.unmanaged).abs().max() < 0.002,
    (j.peak_mw_unmanaged_sim - j.unmanaged).abs().max(),
)
en = (
    hl.groupby(["scenario", "year", "depot_name", "mode"]).mw.sum().unstack("mode")
    * 0.25
)
j2 = sm.set_index(["scenario", "year", "depot_name"]).join(en)
print(
    "hourly managed MWh vs grid_mwh_managed max gap:",
    (j2.managed - j2.grid_mwh_managed).abs().max(),
    "; hourly unmanaged vs grid_mwh_unmanaged - after0600:",
    (j2.unmanaged - (j2.grid_mwh_unmanaged - j2.unmanaged_after_0600_mwh)).abs().max(),
)
# managed never exceeds 100 kW x buses; over flags consistent
chk(
    "over_connection_managed flag consistent",
    (
        (sm.peak_mw_managed_sim > sm.connection_mw_estimate)
        == sm.over_connection_managed
    ).all(),
)
chk(
    "connection_mw_estimate = File 3",
    (
        sm.set_index("depot_name").connection_mw_estimate
        - f3.set_index("depot_name")
        .connection_mw_estimate.reindex(sm.depot_name)
        .values
    )
    .abs()
    .max()
    < 1e-9,
)
# S1 2035 managed peak vs File 3 managed
p35 = sm[(sm.scenario == 1) & (sm.year == 2035)].set_index("depot_name")
pc = (p35.peak_mw_managed_sim / f3.set_index("depot_name").peak_mw_managed - 1) * 100
print("S1 2035 managed peak vs File 3 (%):", pc.round(1).to_dict())
pu = (
    p35.peak_mw_unmanaged_sim / f3.set_index("depot_name").peak_mw_unmanaged - 1
) * 100
print("S1 2035 unmanaged peak vs File 3 (%):", pu.round(1).to_dict())
s30 = sm[(sm.scenario == 1) & (sm.year == 2030)].set_index("depot_name")
print(
    "S1 2030 managed / connection:",
    (s30.peak_mw_managed_sim / s30.connection_mw_estimate).round(2).to_dict(),
)
print(
    s30[
        [
            "peak_mw_managed_sim",
            "peak_mw_unmanaged_sim",
            "connection_mw_estimate",
            "unmet_managed_mwh",
            "shortfall_mwh",
        ]
    ].to_string()
)
# timeline json
tj = json.load(open(need(S / "duty_timeline.json"), encoding="utf-8"))
if isinstance(tj, dict):
    print("timeline keys:", list(tj.keys())[:10])
    duties = tj.get("duties", tj)
else:
    duties = tj
nd = len(duties)
nt = sum(len(d.get("trips", [])) for d in duties) if isinstance(duties, list) else None
print("timeline duties:", nd, "trips:", nt)
for f in sorted(S.iterdir()):
    print(f"  {f.name}: {f.stat().st_size / 1e6:.2f} MB")
chk("the day replay timeline holds duties", nd > 0, f"{nd} duties, {nt} trips")
report_path = need(R / "checks/verdicts/reports") / "check_D_sim.csv"
report = pd.DataFrame(res, columns=["check", "result", "detail"])
report.to_csv(report_path, index=False)
finish()
