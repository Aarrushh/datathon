"""Gate A check: H1 average screen, km per peak bus by line (18 Nov timetable / 30 Sep supply)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import os, zipfile
import pandas as pd

P = str(Path(__file__).resolve().parents[2])
zf = zipfile.ZipFile(
    need(os.path.join(P, "evidence", "data_raw", "emt_gtfs", "transitemt.zip"))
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
    need(os.path.join(P, "evidence", "data_raw", "emt_supply", "2026busoferta.zip"))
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
check(
    "the screen covers lines that have both a timetable and a supply record",
    len(df) > 0,
    f"{len(df)} line(s), {len(km)} in the timetable, {len(pk)} in the supply file",
)
check(
    "every screened line has distance and at least one peak bus",
    bool((df.km > 0).all() and (df.pk >= 1).all()),
    f"lowest distance {df.km.min():.1f}, fewest peak buses {df.pk.min():.0f}",
)
finish()
