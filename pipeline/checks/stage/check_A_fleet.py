"""Gate A check: fleet on 31 Dec 2025 from the EMT register."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need
from pipeline.settings import load_settings

import os
import pandas as pd

P = str(Path(__file__).resolve().parents[2])
SETTINGS = load_settings()
v = pd.read_csv(
    need(os.path.join(P, "evidence", "data_raw", "fleet", "vehicles.csv")), dtype=str
)
for c in ("dateIni", "dateEnd"):
    v[c] = pd.to_datetime(v[c].str[:10], errors="coerce")
d = pd.Timestamp(SETTINGS["BASELINE_DATE"])
a = v[(v.dateIni <= d) & (v.dateEnd.isna() | (v.dateEnd > d))]
print(
    "rows",
    len(v),
    "active 31 Dec 2025:",
    len(a),
    "distinct vehicleId",
    a.vehicleId.nunique(),
)
print(a.fuelType.value_counts().to_dict())
print(a.typeCapacity.value_counts().to_dict())
print(pd.crosstab(a.typeCapacity, a.fuelType))
u = a.sort_values("dateIni").drop_duplicates("vehicleId", keep="last")
print("distinct by fuel:", u.fuelType.str.strip().value_counts().to_dict())
print(pd.crosstab(u.typeCapacity.str.strip(), u.fuelType.str.strip()))
published = SETTINGS["PUBLISHED"]["fleet_2025_12_31"]
by_fuel = u.fuelType.str.strip().value_counts().to_dict()
check(
    "distinct buses active on the baseline date = the fleet EMT publishes",
    a.vehicleId.nunique() == published,
    f"{a.vehicleId.nunique()} in the register, {published} published",
)
check(
    "every bus on the baseline date is CNG, electric or hydrogen",
    set(by_fuel) <= {"GN", "EL", "H"} and sum(by_fuel.values()) == len(u),
    str(by_fuel),
)
finish()
