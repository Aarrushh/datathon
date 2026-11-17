"""Gate A check: H1 average screen, km per peak bus by line (18 Nov timetable / 30 Sep supply)."""

import os, zipfile
import pandas as pd

P = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
zf = zipfile.ZipFile(
    os.path.join(P, "evidence", "data_raw", "emt_gtfs", "transitemt.zip")
)
trips = pd.read_csv(zf.open("trips.txt"), dtype=str)
sh = pd.read_csv(
    zf.open("shapes.txt"),
    usecols=["shape_id", "shape_dist_traveled"],
    dtype={"shape_id": str},
)
L = sh.groupby("shape_id").shape_dist_traveled.max() / 1000
t = trips[trips.service_id.isin(["LA", "LJ"])].copy()
t["km"] = t.shape_id.map(L)
km = t.groupby("route_id").km.sum()
with zipfile.ZipFile(
    os.path.join(P, "evidence", "data_raw", "emt_supply", "2026busoferta.zip")
) as z:
    s = pd.read_csv(z.open(z.namelist()[0]), sep=";", dtype={"Linea": str})
s = s[s.FechaSer.str[:10] == "2026-09-30"]
pk = s.groupby("Linea").NumCCReal.max()
df = pd.DataFrame({"km": km, "pk": pk}).dropna()
df["kmpb"] = df.km / df.pk
print(
    "lines with both",
    len(df),
    "| under 300 km/bus:",
    (df.kmpb <= 300).sum(),
    "| under 240:",
    (df.kmpb <= 240).sum(),
)
print(
    "within one bus of limit (km/(pk-1) > 300 but km/pk<=300):",
    ((df.kmpb <= 300) & (df.km / (df.pk - 1).clip(lower=1) > 300)).sum(),
)
print(df.sort_values("kmpb", ascending=False).head(8).round(1))
