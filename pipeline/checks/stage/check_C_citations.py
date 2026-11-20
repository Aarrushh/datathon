"""Gate C: re-open cited URLs live and search for the quoted phrases.
Pages are held in memory only (untrusted data); nothing is saved or executed.
Writes pipeline/checks/verdicts/reports/_citation_live_C.json."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import html, json, re, unicodedata, datetime
from pathlib import Path
import requests

P = Path(__file__).resolve().parents[2]
UA = {"User-Agent": "Mozilla/5.0 (research check)"}


def norm(s):
    s = html.unescape(s)
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", s).lower()


CHECKS = [
    (
        "elipa_20mw",
        "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-adjudica-la-ejecucion-de-las-obras-del-nuevo-centro-de-operaciones-de-la-elipa/",
        ["subestacion electrica de hasta 20 mw", "32 meses", "112.119.303", "318"],
    ),
    (
        "sanchinarro_8mw",
        "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-instalara-114-pantografos-para-electrificar-el-centro-de-operaciones-de-sanchinarro/",
        ["8 mw", "12 meses", "12.581.413,59", "20 puntos de recarga"],
    ),
    (
        "budget_2026_70",
        "https://diario.madrid.es/blog/notas-de-prensa/el-presupuesto-de-emt-madrid-para-2026-rozara-los-900-millones-de-euros/",
        ["70 nuevos autobuses electricos", "47,7 millones"],
    ),
    (
        "budget_2027_65",
        "https://diario.madrid.es/blog/notas-de-prensa/el-presupuesto-de-emt-madrid-para-2027-superara-los-930-millones-de-euros/",
        ["65 autobuses electricos", "34,3 millones"],
    ),
    (
        "no_cng_2023",
        "https://diario.madrid.es/blog/notas-de-prensa/la-emt-incorpora-a-su-flota-100-limpia-los-ultimos-autobuses-propulsados-por-gas-natural-comprimido-que-tendra-la-ciudad/",
        ["exclusivamente, en autobuses 100 % electricos", "exclusivamente"],
    ),
    (
        "carabanchel_118",
        "https://diario.madrid.es/blog/notas-de-prensa/arranca-la-nueva-estacion-de-carga-electrica-de-emt-madrid-en-carabanchel-que-puede-abastecer-de-energia-a-118-autobuses-a-la-vez/",
        ["6,7 millones", "11,3 millones", "40 cargadores", "320 puntos de recarga"],
    ),
    (
        "las_tablas_620",
        "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-adjudica-el-proyecto-para-construir-el-nuevo-centro-de-operaciones-de-las-tablas/",
        ["620 autobuses", "subestacion"],
    ),
    (
        "fuencarral_20",
        "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-avanza-en-su-estrategia-de-electrificacion-con-la-nueva-carga-inteligente-para-autobuses/",
        ["20 autobuses electricos conectados"],
    ),
    (
        "cng_520",
        "https://diario.madrid.es/blog/notas-de-prensa/la-emt-invierte-177-millones-en-la-compra-de-520-autobuses-de-gas-y-50-electricos/",
        ["151,5 millones", "520"],
    ),
    (
        "fraunhofer_150",
        "https://publica-rest.fraunhofer.de/server/api/core/bitstreams/c7b00dbe-d594-4ccf-9e01-6f70eecb5ca0/content",
        ["150"],
    ),
    (
        "tender_24_141_2",
        "https://contrataciondelestado.es/wps/poc?uri=deeplink:detalle_licitacion&idEvl=GwK8w6ZtYg7IGlsa0Wad%2Bw%3D%3D",
        ["24/141/2", "energia", "electrica"],
    ),
]
res = []
for key, url, phrases in CHECKS:
    r = {"key": key, "url": url, "accessed": datetime.date.today().isoformat()}
    try:
        resp = requests.get(url, headers=UA, timeout=40)
        r["status"] = resp.status_code
        ctype = resp.headers.get("content-type", "")
        r["ctype"] = ctype
        if "pdf" in ctype or resp.content[:4] == b"%PDF":
            r["note"] = (
                f"pdf {len(resp.content)} bytes; phrase search not done on binary"
            )
            txt = ""
        else:
            txt = norm(resp.text)
        r["found"] = {p: (norm(p) in txt) for p in phrases}
        if txt:
            for p in phrases:
                k = txt.find(norm(p))
                if k >= 0:
                    r.setdefault("ctx", {})[p] = txt[max(0, k - 80) : k + 120]
    except Exception as e:
        r["status"] = "error"
        r["note"] = repr(e)[:200]
    print(json.dumps({k: v for k, v in r.items() if k != "ctx"}, ensure_ascii=False))
    for p, c in r.get("ctx", {}).items():
        print("   ", p, "::", c[:200])
    res.append(r)
report_path = need(P / "checks/verdicts/reports") / "_citation_live_C.json"
report_path.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
unread = [r["key"] for r in res if r.get("status") != 200 or "found" not in r]
unsearched = [r["key"] for r in res if "phrase search not done" in r.get("note", "")]
contradicted = [
    f"{r['key']}: {p!r}"
    for r in res
    if r["key"] not in unsearched
    for p, ok in r.get("found", {}).items()
    if not ok
]
check(
    "every cited page of stage C could be opened by this script",
    len(res) > 0 and not unread,
    f"{len(res) - len(unread)} of {len(res)} opened"
    + (f"; not opened: {unread}" if unread else ""),
)
check(
    "every quoted phrase is found on its cited page",
    not contradicted and not unsearched,
    "all found"
    if not contradicted and not unsearched
    else f"not found: {contradicted[:8]}; not searched (PDF): {unsearched}",
)
finish()
