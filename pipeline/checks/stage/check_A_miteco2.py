import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need
from pipeline.settings import load_settings

import os, openpyxl

P = str(Path(__file__).resolve().parents[2])
SOURCE = need(
    os.path.join(
        P, "evidence", "data_raw", "miteco", "calculadora_hc_tcm30-485617.xlsx"
    )
)
CNG = load_settings()["CNG_KGCO2_PER_KG"]
wb = openpyxl.load_workbook(
    SOURCE,
    read_only=True,
    data_only=True,
)
ws = wb[[s for s in wb.sheetnames if s.startswith("10")][0]]
rows = list(ws.iter_rows(min_row=1, max_row=300, values_only=True))


def show(i):
    print(f"r{i}:", " | ".join(str(c) for c in rows[i - 1] if c is not None)[:300])


for i in range(1, len(rows) + 1):
    t = " | ".join(str(c) for c in rows[i - 1] if c is not None)
    if ("2025" in t and "2024" in t) or "Factores de emisi" in t[:60]:
        show(i)
for i in (166, 167, 168, 260, 261, 262, 263, 290):
    show(i)
years = [c for c in rows[114] if c is not None]
buses = [c for c in rows[167] if c is not None]
check(
    "the last column of the factor table (row 115) is the year 2025",
    bool(years) and years[-1] == 2025,
    f"row 115 ends with {years[-1] if years else 'nothing'}",
)
check(
    "row 168 is the bus row (Autobuses) and its 2025 value = the settings CNG factor",
    bool(buses) and str(buses[0]).startswith("Autobuses") and buses[-1] == CNG,
    f"row 168: {buses[0] if buses else 'nothing'} ... {buses[-1] if buses else ''}, settings {CNG}",
)
finish()
