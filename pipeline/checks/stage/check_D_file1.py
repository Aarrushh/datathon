"""Gate D: independent checks of File_1.csv against the brief, File 2, the baseline and File 4."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import csv, json
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parents[2]
res = []


def chk(name, ok, detail=""):
    res.append((name, "PASS" if check(name, ok, detail) else "FAIL", str(detail)))


COLS = [
    "city",
    "operator",
    "reference_date",
    "n_bus_lines",
    "daily_bus_km",
    "fleet_total",
    "ze_fleet",
    "ze_share_pct",
    "fleet_data_year",
    "ze_target_year",
    "charging_model",
    "energy_full_bev_mwh_day",
    "grid_co2_g_kwh",
    "source_urls",
]
raw = list(csv.reader(open(need(R / "analysis/files/File_1.csv"), encoding="utf-8")))
chk("header exact order", raw[0] == COLS, raw[0])
chk("5 data rows", len(raw) == 6, len(raw) - 1)
f1 = pd.read_csv(
    need(R / "analysis/files/File_1.csv"), dtype=str, keep_default_na=False
)
chk(
    "cities allowed",
    set(f1.city)
    <= {"Madrid", "London", "Paris", "Berlin", "Brussels", "Helsinki", "Copenhagen"},
    list(f1.city),
)
chk("Madrid + >=3 peers", "Madrid" in set(f1.city) and len(f1) >= 4)
chk("no literal zeros", not (f1[COLS[3:13]] == "0").any().any())
emp = {c: list(f1.loc[f1[c] == "", "city"]) for c in COLS if (f1[c] == "").any()}
chk("only ze_target_year empty", set(emp) <= {"ze_target_year"}, emp)
chk(
    "source_urls filled, all http",
    all(
        all(u.strip().startswith("http") for u in s.split(";")) for s in f1.source_urls
    ),
)
for c in ["n_bus_lines", "fleet_total", "ze_fleet", "fleet_data_year"]:
    chk(f"{c} integer text", all(v.isdigit() for v in f1[c]), list(f1[c]))
chk(
    "ze_target_year integer or empty",
    all(v == "" or v.isdigit() for v in f1.ze_target_year),
    list(f1.ze_target_year),
)
chk(
    "charging_model categories",
    set(f1.charging_model) <= {"Depot", "Opportunity", "Mixed"},
    list(f1.charging_model),
)
d = pd.to_datetime(f1.reference_date)
chk(
    "reference_date Tue/Wed",
    all(x.weekday() in (1, 2) for x in d),
    list(f1.reference_date),
)
n = f1.copy()
for c in [
    "daily_bus_km",
    "fleet_total",
    "ze_fleet",
    "ze_share_pct",
    "energy_full_bev_mwh_day",
    "grid_co2_g_kwh",
]:
    n[c] = n[c].astype(float)
e = (n.daily_bus_km * 1.30 / 1000 - n.energy_full_bev_mwh_day).abs()
chk("energy = km*1.30/1000 (<=0.001)", e.max() <= 0.001, round(e.max(), 5))
s = (n.ze_fleet / n.fleet_total * 100).round(1)
chk(
    "ze_share = round(ze/fleet*100,1) exactly",
    (s - n.ze_share_pct).abs().max() < 1e-9,
    list(zip(s, n.ze_share_pct)),
)
chk(
    "ze_share written with one decimal",
    all(len(v.split(".")[-1]) == 1 for v in f1.ze_share_pct),
    list(f1.ze_share_pct),
)
m = n[n.city == "Madrid"].iloc[0]
f2 = pd.read_csv(need(R / "analysis/files/File_2.csv"))
chk(
    "Madrid km = sum File 2",
    abs(m.daily_bus_km - f2.daily_km.sum()) < 0.01,
    f"{m.daily_bus_km} vs {f2.daily_km.sum():.2f}",
)
chk(
    "Madrid lines = File 2 rows",
    int(m.n_bus_lines) == len(f2) == f2.line_id.nunique(),
    f"{m.n_bus_lines} vs {len(f2)}",
)
P = json.load(open(need(R / "analysis/handoff/params.json")))
rd = pd.to_datetime(P["GTFS_DATE"]).strftime("%Y-%m-%d")
chk(
    "Madrid reference_date = File 2 date",
    f1.loc[f1.city == "Madrid", "reference_date"].iloc[0] == rd,
    rd,
)
chk("all peers same reference_date", f1.reference_date.nunique() == 1)
b = pd.read_csv(need(R / "analysis/handoff/fleet_baseline.csv"))
chk("Madrid fleet = baseline", int(m.fleet_total) == b.n_buses.sum(), b.n_buses.sum())
chk(
    "Madrid ZE = baseline ZE",
    int(m.ze_fleet) == b.loc[b.zero_emission.astype(str) == "True", "n_buses"].sum(),
)
f4 = pd.read_csv(need(R / "analysis/files/File_4.csv"))
print("File 4 columns:", list(f4.columns))
f4_2026 = f4[(f4.year == f4.year.min())]
print(f4_2026.to_string())
print(
    "params electricity keys:",
    {k: v for k, v in P.items() if "ELEC" in k or "GRID" in k or "REE" in k},
)
ef = pd.read_csv(need(R / "evidence/tables/emission_factors.csv"))
print(ef.iloc[:, :6].to_string()[:3000])
report_path = need(R / "checks/verdicts/reports") / "check_D_file1.csv"
report = pd.DataFrame(res, columns=["check", "result", "detail"])
report.to_csv(report_path, index=False)
finish()
