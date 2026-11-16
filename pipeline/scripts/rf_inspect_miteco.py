"""research-fleet: read-only inspection of the MITECO carbon-footprint calculator workbook.

Usage: python -I rf_inspect_miteco.py PATH_TO_XLSX [regex]
Prints sheet names and every cell whose text matches the regex (default: natural gas / CNG terms).
Nothing in the workbook is executed; openpyxl reads cell values only.
"""
import io
import re
import sys

import openpyxl

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

path = sys.argv[1]
pat = re.compile(sys.argv[2] if len(sys.argv) > 2 else r"GNC|gas natural|GNL|kWh/kg|densidad|PCI|PCS", re.I)
ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 0

wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
print("sheets:", wb.sheetnames)
for ws in wb.worksheets:
    try:
        rows = list(ws.iter_rows(values_only=True))
    except Exception as exc:  # hidden or chart sheets
        print("skip", ws.title, exc)
        continue
    hits = 0
    for i, row in enumerate(rows):
        txt = " | ".join("" if c is None else str(c) for c in row)
        if pat.search(txt):
            lo, hi = max(0, i - ctx), min(len(rows), i + ctx + 1)
            for j in range(lo, hi):
                cells = [str(c) for c in rows[j] if c is not None]
                if cells:
                    print(f"[{ws.title}!r{j + 1}] " + " | ".join(cells)[:600])
            hits += 1
            if hits > 60:
                print("... more hits truncated")
                break
