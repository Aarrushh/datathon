import os, openpyxl

P = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
wb = openpyxl.load_workbook(
    os.path.join(
        P, "evidence", "data_raw", "miteco", "calculadora_hc_tcm30-485617.xlsx"
    ),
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
