"""Gate B citation re-check: open each cited URL again (in memory, nothing saved) and look for the quoted value.
Writes pipeline/checks/verdicts/reports/citation_audit_B.csv."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import csv, html, io, json, re, sys, unicodedata
from datetime import date
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[3] / "pipeline"
UA = {"User-Agent": "Mozilla/5.0 (research datathon checker)"}


def norm(t):
    t = html.unescape(t)
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = unicodedata.normalize("NFKC", t)
    return re.sub(r"\s+", " ", t)


def get(url):
    r = requests.get(url, headers=UA, timeout=60, verify=True)
    r.raise_for_status()
    return r


def text_of(url):
    r = get(url)
    ct = r.headers.get("content-type", "")
    if url.lower().endswith(".pdf") or "pdf" in ct:
        from pypdf import PdfReader

        return norm(
            " ".join(
                (p.extract_text() or "") for p in PdfReader(io.BytesIO(r.content)).pages
            )
        )
    return norm(
        r.content.decode(r.encoding or "utf-8", errors="replace")
        if r.encoding
        else r.text
    )


CHECKS = [
    # file, row, value, url, needles (all must appear), kind
    (
        "handoff/params.json RESOLVED / research/emission_factors.csv",
        "ELEC_TCO2_PER_MWH",
        "0.108393 tCO2e/MWh (2025, national)",
        "https://apidatos.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?start_date=2025-01-01T00:00&end_date=2025-12-31T23:59&time_trunc=year",
        None,
        "ree",
    ),
    (
        "research/emission_factors.csv",
        "cng_bus_ttw_co2e_per_kg",
        "2.787 kg CO2e/kg CNG (2025)",
        "https://www.miteco.gob.es/content/dam/miteco/es/cambio-climatico/temas/mitigacion-politicas-y-medidas/calculadora_hc_tcm30-485617.xlsx",
        None,
        "miteco",
    ),
    (
        "NB1 PUBLISHED",
        "fleet_2025_12_31",
        "2210",
        "https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/CS_TransporteUrbano_2026.pdf",
        [r"2\.?210"],
        "text",
    ),
    (
        "NB1 PUBLISHED",
        "annual_km_2025",
        "101,903,622.714 km",
        "https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/CS_TransporteUrbano_2026.pdf",
        [r"101\.?903\.?622"],
        "text",
    ),
    (
        "NB1 PUBLISHED",
        "lines_2025",
        "228 lines",
        "https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/CS_TransporteUrbano_2026.pdf",
        [r"228"],
        "text",
    ),
    (
        "research/fleet_published_totals.csv",
        "row 2 (Folleto)",
        "2210 autobuses",
        "https://www.madrid.es/UnidadesDescentralizadas/Calidad/CARTAS%20SERVICIOS/SistemaCartasServicio/66%20CS_Transporte%20en%20Autob%C3%BAs%20Urbano/DEFINITIVA/Folleto_AutBusUrb_2026.pdf",
        [r"2\.?210 autobuses"],
        "text",
    ),
    (
        "research/fleet_published_totals.csv",
        "row 0 (Principales cifras)",
        "2150",
        "https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Somos/Principales-cifras-(1)?lang=es-ES",
        [r"2\.150 autobuses"],
        "text",
    ),
    (
        "research/fleet_published_totals.csv",
        "row 1 (2025 accounts)",
        "456 BEV, 10 H2, 1773 CNG",
        "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-aprueba-sus-cuentas-anuales-que-arrojan-resultado-positivo-en-2025/",
        [r"456 autobuses el", r"1\.773"],
        "text",
    ),
    (
        "research/articulated_lines.csv",
        "line 34 (2025-12-03)",
        "Articulated (V)",
        "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-licita-el-suministro-de-120-nuevos-autobuses-electricos-para-2026-y-2027/",
        [r"articulados", r"l[ií]nea 34"],
        "text",
    ),
    (
        "research/articulated_lines.csv",
        "line 34 (2026-03-30)",
        "Articulated (V)",
        "https://diario.madrid.es/blog/notas-de-prensa/el-ayuntamiento-incorporara-a-la-flota-de-emt-madrid-120-nuevos-autobuses-electricos-de-los-que-30-seran-articulados-por-primera-vez/",
        [r"l[ií]nea 34"],
        "text",
    ),
    (
        "research/articulated_lines.csv",
        "line 27 (Wikipedia)",
        "Articulated (tagged V in lines_core)",
        "https://es.wikipedia.org/wiki/L%C3%ADnea_27_(EMT_Madrid)",
        [r"articulados de 18 metros"],
        "text",
    ),
    (
        "research/articulated_lines.csv",
        "line 27 (2012 trade press)",
        "Articulated (tagged V in lines_core)",
        "https://movilidadelectrica.com/la-emt-de-madrid-ejemplo-de-sostenibilidad/",
        [r"l[ií]nea 27", r"articulado"],
        "text",
    ),
    (
        "research/articulated_lines.csv",
        "line 70 (Wikipedia infobox)",
        "Articulated (P)",
        "https://es.wikipedia.org/wiki/L%C3%ADnea_70_(EMT_Madrid)",
        [r"C2G"],
        "text",
    ),
    (
        "research/articulated_lines.csv",
        "FLEET share",
        "Articulado 18 metros 3.91%",
        "https://www.emtmadrid.es/Empresa/Somos/NuestraFlota?lang=es-ES",
        [r"3,91"],
        "text",
    ),
    (
        "research/ze_lines_2025.csv",
        "40 lines (press note)",
        "40 fully zero-emission lines",
        "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-alcanza-las-40-lineas-completamente-operadas-con-autobuses-cero-emisiones/",
        [r"40 l[ií]neas"],
        "text",
    ),
]

LOCAL = {  # frozen copies saved at Gate A, used only when the live site refuses the request
    "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-aprueba-sus-cuentas-anuales-que-arrojan-resultado-positivo-en-2025/": "evidence/data_raw/fleet_press/cuentas_2025.txt",
    "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-licita-el-suministro-de-120-nuevos-autobuses-electricos-para-2026-y-2027/": "evidence/data_raw/fleet_press/licita_120.txt",
    "https://diario.madrid.es/blog/notas-de-prensa/el-ayuntamiento-incorporara-a-la-flota-de-emt-madrid-120-nuevos-autobuses-electricos-de-los-que-30-seran-articulados-por-primera-vez/": "evidence/data_raw/fleet_press/incorpora_120.txt",
    "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-alcanza-las-40-lineas-completamente-operadas-con-autobuses-cero-emisiones/": "evidence/data_raw/fleet_press/lineas_40.txt",
}
need(ROOT / "checks/verdicts/reports")
rows = []
for f, row, val, url, needles, kind in CHECKS:
    res, note = "unreachable", ""
    try:
        if kind == "ree":
            j = get(url).json()
            v = [
                i["attributes"]["values"][0]["value"]
                for i in j["included"]
                if i["attributes"]["title"] == "tCO2 eq./MWh"
            ][0]
            res = "confirmed" if abs(v - 0.10839290929) < 1e-6 else "not_supported"
            note = f"live API tCO2 eq./MWh 2025 = {v:.6f}"
        elif kind == "miteco":
            import openpyxl

            wb = openpyxl.load_workbook(
                io.BytesIO(get(url).content), read_only=True, data_only=True
            )
            ws = wb[[n for n in wb.sheetnames if n.startswith("10")][0]]
            r = [
                c
                for c in next(ws.iter_rows(min_row=168, max_row=168, values_only=True))
            ]
            hdr = next(ws.iter_rows(min_row=115, max_row=115, values_only=True))
            v = r[list(hdr).index(2025)]
            res = (
                "confirmed"
                if (r[5] or "").startswith("Autobuses") and abs(v - 2.787) < 1e-9
                else "not_supported"
            )
            note = f"live xlsx sheet 10 row 168 '{r[5]}' col 2025 = {v}"
        else:
            t = text_of(url)
            miss = [n for n in needles if not re.search(n, t, re.I)]
            res = "confirmed" if not miss else "not_supported"
            hit = re.search(needles[0], t, re.I)
            note = (
                (
                    "found: '"
                    + t[max(0, hit.start() - 50) : hit.end() + 50].strip()
                    + "'"
                )
                if hit
                else ""
            )
            if miss:
                note += f" | missing {miss}"
    except Exception as e:
        note = f"live {type(e).__name__}: {str(e)[:60]}"
        loc = LOCAL.get(url)
        if loc and needles:
            t = norm((ROOT / loc).read_text(encoding="utf-8", errors="replace"))
            miss = [n for n in needles if not re.search(n, t, re.I)]
            note += f" | frozen copy {loc}: " + (
                "quote present" if not miss else f"missing {miss}"
            )
    print(res, "|", row, "|", note[:220])
    rows.append(
        {
            "file": f,
            "row": row,
            "value": val,
            "url": url,
            "result": res,
            "note": note[:300],
            "checked": str(date.today()),
        }
    )

report_path = ROOT / "checks/verdicts/reports/citation_audit_B.csv"
with open(report_path, "w", newline="", encoding="utf-8") as report:
    w = csv.DictWriter(report, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("written", report_path, len(rows))
by_result = {}
for item in rows:
    by_result[item["result"]] = by_result.get(item["result"], 0) + 1
check(
    "no cited page contradicts the value quoted from it",
    by_result.get("not_supported", 0) == 0,
    str(by_result),
)
check(
    "every cited page could be opened and read by this script",
    len(rows) > 0 and by_result.get("unreachable", 0) == 0,
    str(by_result),
)
finish()
