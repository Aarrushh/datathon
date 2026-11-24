"""research-fleet: cross-check counts from the EMT fleet-history dataset (vehicles.csv).

Usage: python -I rf_fleet_crosscheck.py PATH_TO_vehicles.csv OUT_CSV
Counts vehicleId active on each 31 December (dateIni <= date < dateEnd), by fuel type and by
articulated flag (typeCapacity 02). A vehicle with active records under two fuel types on the same
date is counted once in total_unique and once in each fuel column; n_ids_two_fuels reports how many.
This is a cross-check for the research tables only; the official baseline is built in NB1.
Read-only on the input.
"""

import io
import os
import sys

import pandas as pd

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
src, out = sys.argv[1], sys.argv[2]
ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
# source and evidence tag written on every row of the four tables (V-01)
RAW_FILE = os.path.relpath(os.path.abspath(src), ROOT).replace("\\", "/")
TAG = "D: counted from EMT's fleet register (vehicles.csv)"
v = pd.read_csv(src, dtype=str)
for c in v.columns:
    v[c] = v[c].str.strip()
v["ini"] = pd.to_datetime(v["dateIni"], errors="coerce")
v["end"] = pd.to_datetime(
    v["dateEnd"].str.replace("9999", "2262", regex=False), errors="coerce"
)
print(
    "rows",
    len(v),
    "| max dateIni",
    v["ini"].max().date(),
    "| max EL dateIni",
    v.loc[v.fuelType == "EL", "ini"].max().date(),
)
rows = []
for y in range(2019, 2027):
    cut = pd.Timestamp(year=y, month=12, day=31)
    a = v[(v.ini <= cut) & (v.end > cut)]
    by = a.groupby("fuelType").vehicleId.nunique()
    nf = a.groupby("vehicleId").fuelType.nunique()
    two = nf[nf > 1].index.tolist()
    el_only = a[(a.fuelType == "EL") & (~a.vehicleId.isin(two))].vehicleId.nunique()
    rows.append(
        {
            "as_of_date": cut.date().isoformat(),
            "total_unique": int(a.vehicleId.nunique()),
            "electric": int(by.get("EL", 0)),
            "electric_excl_two_fuel_ids": int(el_only),
            "hydrogen": int(by.get("H", 0)),
            "cng": int(by.get("GN", 0)),
            "diesel_or_biodiesel": int(by.get("GB", 0) + by.get("DE", 0)),
            "other": int(by.get("ET", 0)),
            "articulated_18m": int(a[a.typeCapacity == "02"].vehicleId.nunique()),
            "n_ids_two_fuels": len(two),
        }
    )
    if y == 2020 and two:
        print("ids with two fuel types active on 2020-12-31:")
        print(
            a[a.vehicleId.isin(two)][
                [
                    "vehicleId",
                    "dateIni",
                    "dateEnd",
                    "trade",
                    "model",
                    "typeCapacity",
                    "fuelType",
                ]
            ]
            .sort_values(["vehicleId", "fuelType"])
            .to_string(index=False)
        )
d = pd.DataFrame(rows)
d["zero_emission"] = d.electric + d.hydrogen
d["ze_net_increase"] = d.zero_emission.diff()
d.assign(raw_file=RAW_FILE, **{"class": TAG}).to_csv(out, index=False)
print(d.to_string(index=False))
z = d.set_index("as_of_date")
print(
    "pace A (EL incl. two-fuel ids):",
    (z.zero_emission["2025-12-31"] - z.zero_emission["2020-12-31"]) / 5,
)
print(
    "pace B (EL excl. two-fuel ids):",
    (
        z.electric_excl_two_fuel_ids["2025-12-31"]
        + z.hydrogen["2025-12-31"]
        - z.electric_excl_two_fuel_ids["2020-12-31"]
        - z.hydrogen["2020-12-31"]
    )
    / 5,
)
new26 = v[v.ini > pd.Timestamp("2025-12-31")]
print("vehicles entering after 2025-12-31:", new26.vehicleId.nunique())
out26 = v[(v.end > pd.Timestamp("2025-12-31")) & (v.end < pd.Timestamp("2100-01-01"))]
print(
    "vehicles leaving after 2025-12-31:",
    out26.vehicleId.nunique(),
    out26.groupby("fuelType").vehicleId.nunique().to_dict(),
    "| last end date",
    out26.end.max().date(),
)

# --- extra outputs (added 14 Nov 2026, second session) --------------------------------------------
# 1. Snapshots on the dates of the published totals, to reconcile them with the register.
import os

folder = os.path.dirname(os.path.abspath(out))
snap_dates = [
    "2025-03-24",
    "2025-06-30",
    "2025-07-02",
    "2025-12-03",
    "2025-12-31",
    "2026-03-06",
    "2026-03-31",
    "2026-07-30",
    "2026-09-30",
]
snaps = []
for sdate in snap_dates:
    cut = pd.Timestamp(sdate)
    a = v[(v.ini <= cut) & (v.end > cut)]
    by = a.groupby("fuelType").vehicleId.nunique()
    snaps.append(
        {
            "as_of_date": sdate,
            "total_unique": int(a.vehicleId.nunique()),
            "electric": int(by.get("EL", 0)),
            "hydrogen": int(by.get("H", 0)),
            "cng": int(by.get("GN", 0)),
            "articulated_18m": int(a[a.typeCapacity == "02"].vehicleId.nunique()),
        }
    )
s = pd.DataFrame(snaps)
s.assign(raw_file=RAW_FILE, **{"class": TAG}).to_csv(
    os.path.join(folder, "fleet_register_snapshots.csv"), index=False
)
print("\nregister snapshots")
print(s.to_string(index=False))

# 2. Age profile of the buses active on 31 Dec 2025 and the age at which CNG buses left the fleet.
first_ini = v.groupby("vehicleId").ini.min()
last_end = v.groupby("vehicleId").end.max()
last_fuel = v.sort_values("ini").groupby("vehicleId").fuelType.last()
cut = pd.Timestamp("2025-12-31")
act = v[(v.ini <= cut) & (v.end > cut)].drop_duplicates("vehicleId").copy()
act["entry_year"] = act.vehicleId.map(first_ini).dt.year
prof = (
    act.groupby(["entry_year", "fuelType"])
    .vehicleId.nunique()
    .unstack(fill_value=0)
    .rename(columns={"GN": "cng", "EL": "electric", "H": "hydrogen"})
    .reset_index()
)
for c in ["cng", "electric", "hydrogen"]:
    if c not in prof.columns:
        prof[c] = 0
prof = prof[["entry_year", "cng", "electric", "hydrogen"]]
prof["cng_cumulative_share"] = (prof.cng.cumsum() / prof.cng.sum()).round(4)
prof.assign(raw_file=RAW_FILE, **{"class": TAG}).to_csv(
    os.path.join(folder, "fleet_age_profile_2025.csv"), index=False
)
print("\nbuses active on 2025-12-31 by year of entry")
print(prof.to_string(index=False))
gone = pd.DataFrame({"first": first_ini, "end": last_end, "fuel": last_fuel})
gone = gone[
    (gone.fuel == "GN")
    & (gone.end >= pd.Timestamp("2022-01-01"))
    & (gone.end < pd.Timestamp("2100-01-01"))
]
gone["age"] = (gone.end - gone["first"]).dt.days / 365.25
gone["year_out"] = gone.end.dt.year
ret = (
    gone.groupby("year_out")
    .age.agg(["count", "median", "min", "max"])
    .round(1)
    .reset_index()
)
ret.assign(raw_file=RAW_FILE, **{"class": TAG}).to_csv(
    os.path.join(folder, "fleet_cng_retirement_age.csv"), index=False
)
print("\nCNG buses leaving the register, age in years")
print(ret.to_string(index=False))
print(
    "all 2022-2026 CNG exits: n=%d median age %.1f, 10th pct %.1f, 90th pct %.1f"
    % (len(gone), gone.age.median(), gone.age.quantile(0.1), gone.age.quantile(0.9))
)
