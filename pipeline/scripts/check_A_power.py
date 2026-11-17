import os, openpyxl

P = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
wb = openpyxl.load_workbook(
    os.path.join(
        P,
        "evidence",
        "data_raw",
        "depots_tenders",
        "place_24_141_2_anexo_potencias_contratadas.xlsx",
    ),
    read_only=True,
    data_only=True,
)
for ws in wb.worksheets:
    print("SHEET", ws.title)
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        t = " | ".join(str(c) for c in row if c is not None)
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
