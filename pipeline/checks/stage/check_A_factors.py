"""Gate A check: recompute the 2025 electricity factor from saved REE JSON; read the MITECO CNG factor."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need
from pipeline.settings import load_settings

import json, os
import openpyxl

P = str(Path(__file__).resolve().parents[2])
REE = os.path.join(P, "evidence", "data_raw", "ree")
MITECO = os.path.join(P, "evidence", "data_raw", "miteco")
SETTINGS = load_settings()
ELEC, CNG = SETTINGS["ELEC_TCO2_PER_MWH"], SETTINGS["CNG_KGCO2_PER_KG"]
for scope in ("nacional", "peninsular"):
    need(os.path.join(REE, f"ree_2025_emisiones_{scope}_year.json"))
    need(os.path.join(REE, f"ree_2025_estructura_generacion_{scope}_year.json"))
need(os.path.join(MITECO, "calculadora_hc_tcm30-485617.xlsx"))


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
    recomputed = em_total / gen_total[0][4] if gen_total else None
    if scope == "nacional":
        check(
            "electricity factor recomputed from the saved REE files = the settings value "
            "(within 0.000001 t/MWh)",
            recomputed is not None and abs(recomputed - ELEC) < 1e-6,
            f"recomputed {recomputed}, settings {ELEC}",
        )
    else:
        check(
            "the settings value is the national series, not the peninsular one",
            recomputed is not None and abs(recomputed - ELEC) > 1e-3,
            f"peninsular {recomputed}, settings {ELEC}",
        )

for xl in ("calculadora_hc_tcm30-485617.xlsx", "rf_calculadora_hc.xlsx"):
    p = os.path.join(P, "evidence", "data_raw", "miteco", xl)
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    sh = [s for s in wb.sheetnames if s.startswith("10")]
    print(xl, "sheets match:", sh)
    ws = wb[sh[0]]
    seen = {}
    for i, row in enumerate(
        ws.iter_rows(min_row=1, max_row=400, values_only=True), start=1
    ):
        seen[i] = [c for c in row if c is not None]
        txt = " | ".join(str(c) for c in row if c is not None)
        if (
            "GNC" in txt or "natural comprimido" in txt.lower() or "GNL" in txt
        ) or i in (165, 166, 167, 168, 169):
            print(f"   r{i}: {txt[:300]}")
    years, buses = seen.get(115, []), seen.get(168, [])
    check(
        "MITECO sheet 10: the last column of the factor table is the year 2025",
        bool(years) and years[-1] == 2025,
        f"row 115 ends with {years[-1] if years else 'nothing'}",
    )
    check(
        "MITECO sheet 10 row 168 is the bus row (Autobuses) of the CNG block",
        bool(buses) and str(buses[0]).startswith("Autobuses"),
        f"row 168 starts with {buses[0] if buses else 'nothing'}",
    )
    check(
        "MITECO CNG factor for buses, 2025 = the settings value",
        bool(buses) and buses[-1] == CNG,
        f"row 168 ends with {buses[-1] if buses else 'nothing'}, settings {CNG}",
    )
    break
finish()
