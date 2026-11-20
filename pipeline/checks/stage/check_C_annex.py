"""Gate C: read EMT tender 24/141/2 contracted-power annex (untrusted xlsx, read as data only)
and print rows for depot supply points."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import re, sys
from pathlib import Path
import pandas as pd

P = Path(__file__).resolve().parents[2]
f = (
    P
    / "evidence/data_raw/depots_tenders/place_24_141_2_anexo_potencias_contratadas.xlsx"
)
need(f, "the contracted-power annex of tender 24/141/2")
xl = pd.read_excel(f, sheet_name=None, header=None, engine="openpyxl")
seen = []
pat = re.compile(
    r"carabanchel|fuencarral|entrev|sanchinarro|elipa|tablas|buses el", re.I
)
for name, df in xl.items():
    print("== sheet", name, df.shape)
    hdr = None
    for i, row in df.iterrows():
        vals = [str(v) for v in row.tolist() if str(v) != "nan"]
        line = " | ".join(vals)
        if i < 6 and hdr is None and re.search(r"P6|P1", line):
            print("HEADER", i, line[:300])
        if pat.search(line):
            print(i, line[:300])
            seen.append(line.lower())
DEPOT_WORDS = ["carabanchel", "fuencarral", "entrev", "sanchinarro", "elipa"]
absent = [w for w in DEPOT_WORDS if not any(w in line for line in seen)]
check(
    "the annex has a supply point row for each of the five depots",
    not absent,
    f"{len(seen)} row(s) name a depot" + (f"; none for {absent}" if absent else ""),
)
finish()
