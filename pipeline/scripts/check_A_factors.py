"""Gate A check: recompute the 2025 electricity factor from saved REE JSON; read the MITECO CNG factor."""

import json, os
import openpyxl

P = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REE = os.path.join(P, "evidence", "data_raw", "ree")


def items(fn):
    d = json.load(open(os.path.join(REE, fn), encoding="utf-8"))
    out = []
    for inc in d["included"]:
        a = inc["attributes"]
        if "content" in a:  # grouped structure
            for c in a["content"]:
                ca = c["attributes"]
                out.append(
                    (
                        inc.get("type"),
                        ca["title"],
                        ca.get("type"),
                        c.get("groupId"),
                        sum(v["value"] for v in ca["values"]),
                    )
                )
        else:
            out.append(
                (
                    inc.get("groupId"),
                    a["title"],
                    a.get("type"),
                    inc.get("groupId"),
                    sum(v["value"] for v in a["values"]),
                )
            )
    return out


for scope in ("nacional", "peninsular"):
    em = items(f"ree_2025_emisiones_{scope}_year.json")
    print(f"--- emissions {scope}")
    for r in em:
        print("   ", r)
    ge = items(f"ree_2025_estructura_generacion_{scope}_year.json")
    gen_total = [r for r in ge if r[1].lower().startswith("generaci")]
    print(f"--- generation {scope} totals:", gen_total)
    em_total = sum(
        r[4] for r in em if r[2] == "Emisiones totales" and "total" not in r[1].lower()
    )
    fac = [
        r for r in em if "factor" in (r[2] or "").lower() or "factor" in r[1].lower()
    ]
    print(
        "   sum of technology emissions t:",
        round(em_total, 3),
        "| published factor rows:",
        fac,
    )
    if gen_total:
        g = gen_total[0][4]
        print(
            "   recomputed factor t/MWh:",
            round(em_total / g, 6),
            "generation MWh",
            round(g, 3),
        )

for xl in ("calculadora_hc_tcm30-485617.xlsx", "rf_calculadora_hc.xlsx"):
    p = os.path.join(P, "evidence", "data_raw", "miteco", xl)
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    sh = [s for s in wb.sheetnames if s.startswith("10")]
    print(xl, "sheets match:", sh)
    ws = wb[sh[0]]
    for i, row in enumerate(
        ws.iter_rows(min_row=1, max_row=400, values_only=True), start=1
    ):
        txt = " | ".join(str(c) for c in row if c is not None)
        if (
            "GNC" in txt or "natural comprimido" in txt.lower() or "GNL" in txt
        ) or i in (165, 166, 167, 168, 169):
            print(f"   r{i}: {txt[:300]}")
    break
