"""Gate C reviewer checks: File 2, 3, 4 schema, Rule 2/3/4, File 4 identities, counterfactual.
Reads only saved files. Writes nothing except stdout. Ends with an error when a check fails."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import json, math
from pathlib import Path
import pandas as pd
import numpy as np

P = Path(__file__).resolve().parents[2]
f2 = pd.read_csv(need(P / "analysis/files/File_2.csv"), dtype={"line_id": str})
f3 = pd.read_csv(need(P / "analysis/files/File_3.csv"))
f4 = pd.read_csv(need(P / "analysis/files/File_4.csv"))
params = json.loads(
    need(P / "analysis/handoff/params.json").read_text(encoding="utf-8")
)
EF = params["RESOLVED"]["ELEC_TCO2_PER_MWH"]
CF = params["RESOLVED"]["CNG_KGCO2_PER_KG"]
issues = []


def chk(name, ok, detail=""):
    if not check(name, ok, detail):
        issues.append(name)


# ---------- schema
C2 = [
    "line_id",
    "daily_km",
    "peak_buses",
    "km_per_bus_day",
    "bus_type",
    "energy_kwh_bus_day",
    "charging_strategy",
    "depot_name",
    "priority_rank",
    "electrification_year",
    "co2_avoided_t_year",
]
C3 = [
    "depot_name",
    "latitude",
    "longitude",
    "n_lines_assigned",
    "buses_assigned",
    "night_energy_mwh",
    "peak_mw_unmanaged",
    "peak_mw_managed",
    "connection_mw_estimate",
    "connection_evidence",
    "readiness_status",
    "conversion_year",
]
C4 = [
    "year",
    "scenario",
    "fleet_total",
    "n_bev",
    "n_h2",
    "n_cng",
    "ze_share_pct",
    "electricity_mwh",
    "cng_t",
    "co2_t",
    "co2_avoided_t",
    "capex_meur",
]
chk("F2 columns", list(f2.columns) == C2, list(f2.columns))
chk("F3 columns", list(f3.columns) == C3, list(f3.columns))
chk("F4 columns", list(f4.columns) == C4, list(f4.columns))
for df, n in [(f2, "F2"), (f3, "F3"), (f4, "F4")]:
    chk(
        f"{n} no empty cell",
        int(df.isna().sum().sum()) == 0,
        df.isna().sum()[df.isna().sum() > 0].to_dict(),
    )
chk("F2 rows 234", len(f2) == 234, len(f2))
chk("F2 line_id unique", f2.line_id.is_unique)
chk("F3 rows 5", len(f3) == 5, len(f3))
chk(
    "F3 depots allowed",
    set(f3.depot_name)
    == {"Carabanchel", "Fuencarral", "La Elipa", "Entrevías", "Sanchinarro"},
    sorted(f3.depot_name),
)
chk("F4 rows 20", len(f4) == 20)
chk(
    "F4 years x scen",
    sorted(zip(f4.year, f4.scenario))
    == sorted([(y, s) for y in range(2026, 2036) for s in (0, 1)]),
)
for c in ["peak_buses", "priority_rank", "electrification_year"]:
    chk(f"F2 {c} integer", pd.api.types.is_integer_dtype(f2[c]))
for c in ["n_lines_assigned", "buses_assigned", "conversion_year"]:
    chk(f"F3 {c} integer", pd.api.types.is_integer_dtype(f3[c]))
for c in ["year", "scenario", "fleet_total", "n_bev", "n_h2", "n_cng"]:
    chk(f"F4 {c} integer", pd.api.types.is_integer_dtype(f4[c]))
chk(
    "F2 bus_type values",
    set(f2.bus_type) <= {"Standard", "Articulated"},
    f2.bus_type.value_counts().to_dict(),
)
chk(
    "F2 strategy values",
    set(f2.charging_strategy) <= {"Depot", "Opportunity", "Not_feasible"},
    f2.charging_strategy.value_counts().to_dict(),
)
chk("F3 evidence values", set(f3.connection_evidence) <= {"Evidenced", "Estimated"})
chk("F3 readiness values", set(f3.readiness_status) <= {"Ready", "Upgrade", "Critical"})
chk("F2 depot_name in F3", set(f2.depot_name) <= set(f3.depot_name))
chk(
    "F2 years 2025-2030",
    f2.electrification_year.between(2025, 2030).all(),
    f2.electrification_year.value_counts().sort_index().to_dict(),
)
chk("F3 conversion 2025-2030", f3.conversion_year.between(2025, 2030).all())

# ---------- File 2 internal formulas (fixed parameters)
kwh = f2.bus_type.map({"Standard": 1.30, "Articulated": 1.85})
cng = f2.bus_type.map({"Standard": 0.45, "Articulated": 0.65})
rng = f2.bus_type.map({"Standard": 300, "Articulated": 240})
chk(
    "F2 km_per_bus_day = daily_km/peak",
    np.allclose(f2.km_per_bus_day, f2.daily_km / f2.peak_buses, atol=0.01),
)
chk(
    "F2 energy = kmpb x fixed kWh",
    np.allclose(f2.energy_kwh_bus_day, f2.km_per_bus_day * kwh, atol=0.01),
)
co2 = f2.daily_km * 365 * (cng * CF / 1000 - kwh / 0.9 * EF / 1000)
chk(
    "F2 co2_avoided formula",
    np.allclose(f2.co2_avoided_t_year, co2, rtol=1e-4, atol=0.01),
    float((f2.co2_avoided_t_year - co2).abs().max()),
)
over = f2.km_per_bus_day > rng
chk(
    "Rule2 Depot iff within range",
    ((f2.charging_strategy == "Depot") == ~over).all(),
    f"over range {int(over.sum())}: "
    + str(
        f2.loc[
            over, ["line_id", "bus_type", "km_per_bus_day", "charging_strategy"]
        ].values.tolist()
    ),
)

# ---------- rank / year consistency
chk("rank unique 1..N", sorted(f2.priority_rank) == list(range(1, len(f2) + 1)))
s = f2.sort_values("priority_rank")
chk("rank monotone with year", s.electrification_year.is_monotonic_increasing)

# ---------- Rule 3 recompute File 3
g = (
    f2.assign(e=f2.peak_buses * f2.energy_kwh_bus_day / 1000)
    .groupby("depot_name")
    .agg(
        n=("line_id", "size"),
        b=("peak_buses", "sum"),
        e=("e", "sum"),
        y=("electrification_year", "max"),
    )
)
m = f3.set_index("depot_name").join(g)
chk(
    "R3 n_lines",
    (m.n_lines_assigned == m.n).all(),
    m[["n_lines_assigned", "n"]].to_dict(),
)
chk("R3 buses", (m.buses_assigned == m.b).all())
chk(
    "R3 night MWh",
    np.allclose(m.night_energy_mwh, m.e, atol=0.002),
    (m.night_energy_mwh - m.e).round(4).to_dict(),
)
chk(
    "R3 conversion_year = max year",
    (m.conversion_year == m.y).all(),
    m[["conversion_year", "y"]].to_dict(),
)
chk(
    "unmanaged = buses x0.1",
    np.allclose(m.peak_mw_unmanaged, m.buses_assigned * 0.1, atol=0.001),
)
chk(
    "managed = MWh/6.3",
    np.allclose(m.peak_mw_managed, m.night_energy_mwh / 6.3, atol=0.001),
)


def r4(man, con):
    return "Ready" if man <= con else ("Upgrade" if man <= 1.5 * con else "Critical")


lab = [r4(a, b) for a, b in zip(m.peak_mw_managed, m.connection_mw_estimate)]
chk("Rule4 labels", list(m.readiness_status) == lab, dict(zip(m.index, lab)))
print(
    "ratio managed/connection:",
    (m.peak_mw_managed / m.connection_mw_estimate).round(2).to_dict(),
)
print(
    "network: MWh",
    round(m.night_energy_mwh.sum(), 2),
    "unmanaged MW",
    round(m.peak_mw_unmanaged.sum(), 1),
    "managed MW",
    round(m.peak_mw_managed.sum(), 2),
    "conn MW",
    m.connection_mw_estimate.sum(),
)
print(
    "kWh per bus per night by depot:",
    (m.night_energy_mwh * 1000 / m.buses_assigned).round(0).to_dict(),
)
print("lines by year:", f2.electrification_year.value_counts().sort_index().to_dict())
print("buses by year:", f2.groupby("electrification_year").peak_buses.sum().to_dict())
print(
    "lines over range:", int(over.sum()), "buses", int(f2.loc[over, "peak_buses"].sum())
)

# ---------- File 4 identities
chk("F4 bev+h2+cng = total", (f4.n_bev + f4.n_h2 + f4.n_cng == f4.fleet_total).all())
ze = ((f4.n_bev + f4.n_h2) / f4.fleet_total * 100).round(1)
chk(
    "F4 ze_share one decimal & formula",
    np.allclose(f4.ze_share_pct, ze, atol=0.051),
    (f4.ze_share_pct - ze).abs().max(),
)
s1 = f4[f4.scenario == 1]
chk("S1 100% from 2030", (s1[s1.year >= 2030].ze_share_pct == 100).all())
co2c = f4.cng_t * CF + f4.electricity_mwh * EF
chk(
    "F4 co2_t = cng_t*CF + MWh*EF",
    np.allclose(f4.co2_t, co2c, rtol=1e-6, atol=0.5),
    float((f4.co2_t - co2c).abs().max()),
)
# counterfactual: fleet & km same, ZE share of fleet and km held at 2025. Km total & mix from energy_by_year
eby = pd.read_csv(need(P / "analysis/handoff/energy_by_year.csv"))
b25 = eby[(eby.year == 2025)].iloc[0]
print(
    "2025 baseline row:",
    b25[
        ["km_total", "km_ze", "ze_km_share_pct", "co2_t", "electricity_mwh", "cng_t"]
    ].to_dict(),
)
cf = b25.co2_t
chk(
    "F4 avoided = baseline-2025 co2 - co2_t",
    np.allclose(f4.co2_avoided_t, cf - f4.co2_t, atol=0.5),
    float((f4.co2_avoided_t - (cf - f4.co2_t)).abs().max()),
)
# independent counterfactual from File 2 (all lines BEV at 2025 share = ze_at_baseline lines)
lc = pd.read_csv(need(P / "analysis/handoff/lines_core.csv"), dtype={"line_id": str})
j = f2.merge(lc[["line_id", "ze_at_baseline"]], on="line_id", how="left")
km = j.daily_km * 365
kw = j.bus_type.map({"Standard": 1.30, "Articulated": 1.85})
cg = j.bus_type.map({"Standard": 0.45, "Articulated": 0.65})
print(
    "F2 annual km",
    round(km.sum() / 1e6, 3),
    "M; ZE-baseline lines km share",
    round(km[j.ze_at_baseline == True].sum() / km.sum() * 100, 2),
    "%; fleet ZE share 20.9%",
)
full_bev_mwh = (km * kw / 0.9).sum() / 1000
print(
    "All-BEV grid MWh/yr from F2:",
    round(full_bev_mwh, 1),
    "x2200/2210 =",
    round(full_bev_mwh * 2200 / 2210, 1),
    "; F4 S1 2030:",
    float(s1[s1.year == 2030].electricity_mwh.iloc[0]),
)
all_cng_t = (km * cg).sum() / 1000
cf_fleetshare = all_cng_t * (1 - 462 / 2210) * CF + full_bev_mwh * (452 / 2210) * EF
print(
    "Counterfactual by fleet share 2025 (452 BEV,10 H2):",
    round(cf_fleetshare, 0),
    "vs used",
    round(cf, 0),
)
# baseline check
chk(
    "S0 2026 & S1 2026 total = baseline 2210",
    (f4[f4.year == 2026].fleet_total == 2210).all(),
)
for sc in (0, 1):
    d = f4[f4.scenario == sc].sort_values("year")
    dz = d.n_bev.diff().fillna(d.n_bev.iloc[0] - 452)
    print(
        f"S{sc} BEV net adds:",
        dz.astype(int).tolist(),
        "H2:",
        d.n_h2.tolist()[:1],
        "capex sum",
        round(d.capex_meur.sum(), 1),
    )
print(
    "energy per BEV per yr S1 2030 MWh:",
    round(float(s1[s1.year == 2030].electricity_mwh.iloc[0]) / 2200, 1),
)
led = pd.read_csv(need(P / "analysis/handoff/fleet_ledger_capex.csv"))
for sc in (0, 1):
    L = led[led.scenario == sc]
    print(
        f"S{sc} ledger: bought {int(L.bev_bought.sum())}, cng retired {int(L.cng_retired.sum())}, early {int(L.cng_retired_early.sum())}, bus {L.bus_eur.sum() / 1e6:.1f} chg {L.charger_eur.sum() / 1e6:.1f} works {L.works_eur.sum() / 1e6:.1f} grid {L.grid_eur.sum() / 1e6:.2f} M, grid MW {L.grid_mw.sum():.1f}"
    )
    cap = (L.bus_eur + L.charger_eur + L.works_eur + L.grid_eur + L.committed_eur) / 1e6
    chk(
        f"S{sc} capex components sum",
        np.allclose(
            cap.values,
            f4[f4.scenario == sc].sort_values("year").capex_meur.values,
            atol=0.001,
        ),
    )
    price = L.buy_std * 615000 + L.buy_art * 800000
    chk(f"S{sc} bus_eur uses fixed prices", np.allclose(price, L.bus_eur))
    stock = 452 + L.bev_bought.cumsum() - L.bev_replaced.cumsum()
    chk(f"S{sc} ledger stock reconciles", (stock.values == L.n_bev.values).all())
    cngs = 1748 - L.cng_retired.cumsum()
    chk(f"S{sc} cng stock reconciles", (cngs.values == L.n_cng.values).all())
L0, L1 = led[led.scenario == 0], led[led.scenario == 1]
dc = L1[L1.year <= 2035].capex_meur.sum() - L0.capex_meur.sum()
da = f4[f4.scenario == 1].co2_avoided_t.sum() - f4[f4.scenario == 0].co2_avoided_t.sum()
print(
    "premium EUR/t:",
    round(dc * 1e6 / da, 1),
    "dcapex",
    round(dc, 1),
    "dCO2 kt",
    round(da / 1000, 1),
)
print(
    "S0 CNG left 2035:",
    int(f4[(f4.scenario == 0) & (f4.year == 2035)].n_cng.iloc[0]),
    "-> deferred capex at 615k ~",
    round(int(f4[(f4.scenario == 0) & (f4.year == 2035)].n_cng.iloc[0]) * 0.615, 1),
    "M EUR",
)
print("\nFAILED:", issues)
finish()
