"""Assemble the analytical report draft.

Reads report_body.md, fills the assumptions register (Annex J) and the source
list (Annex L) from the gate-checked files, and writes Markdown and HTML.

Run: pipeline/.venv/Scripts/python.exe -I pipeline/deliverables/report/build_report.py
"""

import csv
from pathlib import Path
from urllib.parse import urlparse

import markdown

HERE = Path(__file__).resolve().parent
PIPE = HERE.parents[1]
REGISTER = PIPE / "register" / "assumptions_register.csv"
FILE1 = PIPE / "analysis" / "files" / "File_1.csv"


def cell(text, limit=None):
    """Make a value safe for a Markdown table cell."""
    t = " ".join(str(text or "").split()).replace("|", "/")
    if t.lower() == "nan":
        t = ""
    if limit and len(t) > limit:
        t = t[: limit - 1].rstrip() + "…"
    return t


def urls_in(text):
    out = []
    for part in str(text or "").replace(" ", ";").split(";"):
        part = part.strip()
        if part.startswith("http"):
            out.append(part)
    return out


with open(REGISTER, encoding="utf-8", newline="") as f:
    reg = list(csv.DictReader(f))
with open(FILE1, encoding="utf-8", newline="") as f:
    file1 = list(csv.DictReader(f))

counts = {}
for r in reg:
    counts[r["status"]] = counts.get(r["status"], 0) + 1
summary = ", ".join(
    f"{n} {s}" for s, n in sorted(counts.items(), key=lambda kv: -kv[1])
)

lines = [
    f"{len(reg)} assumptions: {summary}. Full file with evidence links and reviewer notes: "
    "`pipeline/register/assumptions_register.csv`.",
    "",
    "| Id | Variable | Value or range | Tag | Sensitivity check | Status |",
    "|---|---|---|---|---|---|",
]
for r in reg:
    lines.append(
        f"| {cell(r['id'])} | {cell(r['variable'], 60)} | {cell(r['value_or_range'], 230)} | "
        f"{cell(r['class'], 14)} | {cell(r['sensitivity_check'], 170)} | {cell(r['status'])} |"
    )
register_md = "\n".join(lines)

seen = {}
for row in file1:
    for u in urls_in(row["source_urls"]):
        seen.setdefault(u, set()).add("File 1, " + row["city"])
for r in reg:
    for u in urls_in(r["evidence_url"]):
        seen.setdefault(u, set()).add(r["id"])
by_host = {}
for u, used in seen.items():
    by_host.setdefault(urlparse(u).netloc.replace("www.", ""), []).append((u, used))
src = [
    "Every link cited in File 1 or in the register, grouped by publisher. Access dates are in the register.",
    "",
]
for host in sorted(by_host):
    src.append(f"**{host}**")
    src.append("")
    for u, used in sorted(by_host[host]):
        ids = sorted(used)
        shown = ", ".join(ids[:6]) + (" …" if len(ids) > 6 else "")
        src.append(f"- <{u}> ({shown})")
    src.append("")
sources_md = "\n".join(src)

body = (HERE / "report_body.md").read_text(encoding="utf-8")
full = body.replace("{{REGISTER}}", register_md).replace("{{SOURCES}}", sources_md)
(HERE / "Analytical_Report_draft.md").write_text(full, encoding="utf-8")

CSS = """
@page { size: A4; margin: 17mm 16mm; }
:root { --ink:#16202b; --rule:#c9d1d9; --accent:#0b5cad; --note:#fff6d6; }
body { font: 10.2pt/1.42 "Segoe UI", system-ui, sans-serif; color: var(--ink); background:#fff;
       max-width: 178mm; margin: 0 auto; padding: 0 16px; }
h1 { font-size: 19pt; margin: 0 0 2pt; line-height: 1.15; }
h2 { font-size: 12.5pt; margin: 13pt 0 4pt; color: var(--accent); break-after: avoid; }
p, ul, ol { margin: 0 0 6pt; } li { margin-bottom: 2pt; } ul, ol { padding-left: 16pt; }
table { border-collapse: collapse; width: 100%; margin: 5pt 0 8pt; font-size: 8.8pt; }
th, td { border-bottom: 0.6pt solid var(--rule); padding: 2.5pt 4pt; text-align: left; vertical-align: top;
         overflow-wrap: anywhere; }
th { border-bottom: 1pt solid var(--ink); font-weight: 600; overflow-wrap: normal; }
tr { break-inside: avoid; }
code { font-size: 8.8pt; }
a { color: var(--accent); overflow-wrap: anywhere; }
.draftnote { background: var(--note); border: 0.6pt solid #d9c36a; padding: 6pt 9pt; margin: 0 0 12pt; font-size: 9pt;
             break-after: page; }
.pagebreak { break-after: page; }
img { display: block; max-width: 100%; height: auto; margin: 6pt 0 3pt; border-radius: 3pt; break-inside: avoid; }
p:has(> img) { break-after: avoid; margin-bottom: 0; }
p:has(> img) + p { font-size: 8.8pt; margin-bottom: 10pt; break-before: avoid; }
"""

page = markdown.Markdown(extensions=["tables", "md_in_html", "sane_lists"]).convert(
    full.replace('<div class="draftnote">', '<div class="draftnote" markdown="1">')
)
doc = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width, initial-scale=1">'
    "<title>Madrid bus transition: analytical report (draft)</title>"
    f"<style>{CSS}</style></head><body>{page}</body></html>"
)
(HERE / "Analytical_Report_draft.html").write_text(doc, encoding="utf-8")

main_body = body.split('<div class="pagebreak">')[0].split("</div>", 1)[1]
print(
    f"register rows: {len(reg)} | sources: {len(seen)} | main body words: {len(main_body.split())}"
)
