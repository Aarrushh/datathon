"""Gate C: read EMT tender 24/141/2 contracted-power annex (untrusted xlsx, read as data only)
and print rows for depot supply points."""

import re, sys
from pathlib import Path
import pandas as pd

P = Path(__file__).resolve().parents[1]
f = (
    P
    / "evidence/data_raw/depots_tenders/place_24_141_2_anexo_potencias_contratadas.xlsx"
)
xl = pd.read_excel(f, sheet_name=None, header=None, engine="openpyxl")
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
