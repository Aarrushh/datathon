import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import os, openpyxl

P = str(Path(__file__).resolve().parents[2])
SOURCE = need(
    os.path.join(
        P,
        "evidence",
        "data_raw",
        "depots_tenders",
        "place_24_141_2_anexo_potencias_contratadas.xlsx",
    )
)
DEPOT_WORDS = ("CARABANCHEL", "FUENCARRAL", "ENTREV", "SANCHINARRO", "ELIPA")
found = {word: 0 for word in DEPOT_WORDS}
wb = openpyxl.load_workbook(
    SOURCE,
    read_only=True,
    data_only=True,
)
for ws in wb.worksheets:
    print("SHEET", ws.title)
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        t = " | ".join(str(c) for c in row if c is not None)
        for word in DEPOT_WORDS:
            found[word] += word in t.upper()
        if i <= 6 or any(
            k in t.upper()
            for k in (
                "CARABANCHEL",
                "FUENCARRAL",
                "ENTREV",
                "SANCHINARRO",
                "ELIPA",
                "BUSES",
            )
        ):
            print(f"  r{i}: {t[:260]}")
for word, n in found.items():
    check(
        f"the contracted-power annex has at least one supply point for {word}",
        n > 0,
        f"{n} row(s)",
    )
finish()
