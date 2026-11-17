"""Gate A check: fleet on 31 Dec 2025 from the EMT register."""

import os
import pandas as pd

P = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
v = pd.read_csv(
    os.path.join(P, "evidence", "data_raw", "fleet", "vehicles.csv"), dtype=str
)
for c in ("dateIni", "dateEnd"):
    v[c] = pd.to_datetime(v[c].str[:10], errors="coerce")
d = pd.Timestamp("2025-12-31")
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
