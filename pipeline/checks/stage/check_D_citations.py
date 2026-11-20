"""Gate D: re-open the peer citations behind File 1 (fleet_total, ze_fleet, ze_target_year,
plus km validation and grid factors) and search for the quoted phrases.
Responses are held in memory only (untrusted data); nothing is saved or executed.
Writes pipeline/checks/verdicts/reports/_citation_live_D.json."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import html, io, json, re, unicodedata, datetime
from pathlib import Path
import requests
from pypdf import PdfReader

P = Path(__file__).resolve().parents[2]
UA = {"User-Agent": "Mozilla/5.0 (research check)"}


def norm(s):
    s = html.unescape(s)
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace(" ", " ").replace(" ", " ").replace("’", "'")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", s).lower()


CHECKS = [
    (
        "hel_ze_target",
        "https://www.hsl.fi/en/hsl/electric-buses",
        [
            "600",
            "2035",
            "completely emission-free by 2035",
            "charged in bus depots at night",
            "approximately 650",
        ],
    ),
    (
        "hel_fleet_share",
        "https://hslfi.oncloudos.com/kokous/2025294-4.PDF",
        ["46 %", "sahkobussej"],
    ),
    (
        "hel_km_93m",
        "https://hslfi.oncloudos.com/kokous/2025258-4.PDF",
        ["93 milj", "1 170"],
    ),
    (
        "ber_fleet",
        "https://www.bvg.de/dam/jcr:b7825abf-7399-4ead-bdd1-5d315d94808a/BVG-in-Zahlen-2025.pdf",
        ["1.532", "277", "89,7", "31.12.2025"],
    ),
    (
        "ber_law",
        "https://www.berlin.de/sen/uvk/_assets/verkehr/verkehrspolitik/mobilitaetsgesetz/berliner-mobilitaetsgesetz-mit-begruendungen.pdf",
        ["nicht fossilen antriebsenergien", "2030"],
    ),
    (
        "ber_pm_2035",
        "https://www.bvg.de/de/unternehmen/medienportal/pressemitteilungen/2026-03-18-voll-auf-kurs-zur-elektromoilitaet",
        ["2035", "fossilfrei"],
    ),
    (
        "bru_fleet",
        "https://2025.stib-activityreports.brussels/img/STIB_statistic_report_en.pdf",
        ["862", "taxibus"],
    ),
    (
        "bru_ze_target",
        "https://2025.stib-activityreports.brussels/entreprise",
        [
            "93 electric buses",
            "full electrification",
            "2035",
            "recharged overnight at the depot",
        ],
    ),
    (
        "par_fleet",
        "https://ratpgroup.com/api/media/20251216---dp---prochain-arret-2026.pdf",
        ["4 700", "1 100", "1 400"],
    ),
    (
        "par_target",
        "https://ratpgroup.com/api/media/20250205-CP-CB-Point-du-Jour-1000e-bus-electrique-1.pdf",
        ["100 % propre", "1 000"],
    ),
    (
        "par_lots",
        "https://ratpgroup.com/en/business-cases/opening-up-the-bus-network-to-competition/",
        ["12 lots"],
    ),
    (
        "eea_grid",
        "https://www.eea.europa.eu/en/analysis/indicators/greenhouse-gas-emission-intensity-of-1/greenhouse-gas-emission-intensity-of-electricity-generation/@@download/file",
        [],
    ),
]
res = []
for key, url, phrases in CHECKS:
    r = {"key": key, "url": url, "accessed": datetime.date.today().isoformat()}
    try:
        resp = requests.get(url, headers=UA, timeout=60)
        r["status"] = resp.status_code
        b = resp.content
        if b[:4] == b"%PDF":
            rd = PdfReader(io.BytesIO(b))
            txt = norm(" ".join((pg.extract_text() or "") for pg in rd.pages))
            r["kind"] = f"pdf {len(rd.pages)} pages"
        else:
            raw = resp.text
            txt = norm(raw)
            r["kind"] = resp.headers.get("content-type", "")
        if key == "eea_grid":
            lines = [
                l
                for l in resp.text.splitlines()
                if re.match(r'^"?(Finland|Germany|Belgium|France|Spain)', l)
            ]
            r["rows"] = [l[:400] for l in lines]
            r["header"] = resp.text.splitlines()[0][:400] if resp.text else ""
        r["found"] = {}
        r["ctx"] = {}
        for p in phrases:
            k = txt.find(norm(p))
            r["found"][p] = k >= 0
            if k >= 0:
                r["ctx"][p] = txt[max(0, k - 90) : k + 110]
    except Exception as e:
        r["status"] = "error"
        r["error"] = repr(e)[:200]
    res.append(r)
    print(key, r.get("status"), r.get("kind", ""), r.get("found"), r.get("error", ""))
    for p, c in r.get("ctx", {}).items():
        print("    ", p, "::", c)
    for l in r.get("rows", []):
        print("    ROW", l)
    if r.get("header"):
        print("    HEADER", r["header"])
report_path = need(P / "checks/verdicts/reports") / "_citation_live_D.json"
report_path.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
unread = [r["key"] for r in res if r.get("status") != 200 or "found" not in r]
contradicted = [
    f"{r['key']}: {p!r}" for r in res for p, ok in r.get("found", {}).items() if not ok
]
check(
    "every cited page of stage D could be opened by this script",
    len(res) > 0 and not unread,
    f"{len(res) - len(unread)} of {len(res)} opened"
    + (f"; not opened: {unread}" if unread else ""),
)
check(
    "every quoted phrase is found on its cited page",
    not contradicted,
    "all found" if not contradicted else f"not found: {contradicted[:8]}",
)
grid_rows = [len(r.get("rows", [])) for r in res if r["key"] == "eea_grid"]
check(
    "the EEA grid intensity file has a row for each of the five countries",
    grid_rows == [5],
    f"{grid_rows[0] if grid_rows else 0} of 5 country rows",
)
finish()
