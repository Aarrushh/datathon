"""research-fleet: pull the Spanish Wikipedia page of every EMT line and extract fleet/depot hints.

Usage:
  python -I rf_wikipedia_lines.py LINES_CSV RAW_DIR OUT_CSV

LINES_CSV : a table with columns route_id, route_short_name (the team's line dataset).
RAW_DIR   : folder for untouched wikitext downloads (one .txt per page + index.json).
OUT_CSV   : one row per line with the infobox fields and every sentence mentioning articulated buses.

Wikipedia is crowd-sourced. Everything extracted here is class P (proxy) evidence, never V.
Only text is parsed; nothing downloaded is executed.
"""

import csv
import io
import json
import os
import re
import sys
import time

import requests

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

API = "https://es.wikipedia.org/w/api.php"
HEADERS = {
    "User-Agent": "bus-research-script/1.0 (educational data project; python-requests)"
}


def read_lines(path):
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return [(r["route_id"].strip(), r["route_short_name"].strip()) for r in rows]


def fetch(titles):
    params = {
        "action": "query",
        "prop": "revisions",
        "rvprop": "content|timestamp",
        "rvslots": "main",
        "redirects": 1,
        "format": "json",
        "formatversion": 2,
        "titles": "|".join(titles),
    }
    r = requests.get(API, params=params, headers=HEADERS, timeout=60)
    r.raise_for_status()
    return r.json()


def clean(txt):
    txt = re.sub(r"<ref[^>]*/>", "", txt)
    txt = re.sub(r"<ref[^>]*>.*?</ref>", "", txt, flags=re.S)
    txt = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", txt)
    txt = re.sub(r"'{2,}", "", txt)
    txt = re.sub(r"<br\s*/?>", "; ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def infobox_field(wikitext, names):
    # resolve [[target|label]] links first so that their pipes do not cut the field value
    flat = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", wikitext)
    flat = re.sub(r"<ref[^>]*/>", "", flat)
    flat = re.sub(r"<ref[^>]*>.*?</ref>", "", flat, flags=re.S)
    flat = re.sub(r"<br\s*/?>", "; ", flat)
    for name in names:
        m = re.search(r"\|\s*" + name + r"\s*=\s*([^|}\n]*)", flat, flags=re.I)
        if m and m.group(1).strip():
            return clean(m.group(1))[:300]
    return ""


def main():
    lines_csv, raw_dir, out_csv = sys.argv[1:4]
    os.makedirs(raw_dir, exist_ok=True)
    lines = read_lines(lines_csv)
    title_of = {short: "Línea %s (EMT Madrid)" % short for _, short in lines}
    titles = sorted(set(title_of.values()))
    pages, redirects, normalized = {}, {}, {}
    for i in range(0, len(titles), 40):
        data = fetch(titles[i : i + 40])
        q = data.get("query", {})
        for n in q.get("normalized", []):
            normalized[n["from"]] = n["to"]
        for rd in q.get("redirects", []):
            redirects[rd["from"]] = rd["to"]
        for p in q.get("pages", []):
            if p.get("missing"):
                continue
            rev = p["revisions"][0]
            pages[p["title"]] = {
                "timestamp": rev["timestamp"],
                "text": rev["slots"]["main"]["content"],
            }
        time.sleep(1.0)
    index = {}
    for title, p in pages.items():
        fn = re.sub(r"[^A-Za-z0-9_]+", "_", title) + ".txt"
        with open(os.path.join(raw_dir, fn), "w", encoding="utf-8") as fh:
            fh.write(p["text"])
        index[title] = {"file": fn, "last_edit": p["timestamp"]}
    with open(os.path.join(raw_dir, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(
            {"api": API, "pages": index, "redirects": redirects},
            fh,
            ensure_ascii=False,
            indent=1,
        )

    out = []
    for route_id, short in lines:
        t = title_of[short]
        t = normalized.get(t, t)
        final = redirects.get(t, t)
        p = pages.get(final)
        row = {
            "route_id": route_id,
            "line_id": short,
            "wiki_title": final if p else "",
            "redirected": int(final != title_of[short] and p is not None),
            "last_edit": "",
            "depot_field": "",
            "fleet_field": "",
            "articulated_sentences": "",
            "has_articulated": 0,
            "url": "",
            "class": "A: no Wikipedia page found for this line; nothing extracted",
        }
        if p:
            txt = p["text"]
            row["last_edit"] = p["timestamp"][:10]
            row["url"] = "https://es.wikipedia.org/wiki/" + final.replace(" ", "_")
            row["class"] = "P: Spanish Wikipedia page (crowd-sourced)"
            row["depot_field"] = infobox_field(txt, ["dep[oó]sitos?", "cocheras?"])
            row["fleet_field"] = infobox_field(
                txt, ["flota", "veh[ií]culos", "material"]
            )
            body = clean(txt)
            sents = [
                s.strip()
                for s in re.split(r"(?<=[.;])\s+", body)
                if re.search(r"articulad", s, re.I)
            ]
            row["articulated_sentences"] = " || ".join(s[:260] for s in sents[:4])
            row["has_articulated"] = int(bool(sents))
        out.append(row)
    with open(out_csv, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    found = sum(1 for r in out if r["wiki_title"])
    print(
        "lines:",
        len(out),
        "pages found:",
        found,
        "redirected:",
        sum(r["redirected"] for r in out),
        "with 'articulad':",
        sum(r["has_articulated"] for r in out),
    )


if __name__ == "__main__":
    main()
