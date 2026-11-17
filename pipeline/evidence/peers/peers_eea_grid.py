"""Fetch the EEA country-level figure 'GHG emission intensity of electricity generation'
and print the latest values for the benchmark countries. Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_eea_grid.py OUT_DIR

Tries the public EEA content API for the figure object (no login, no key), saves the raw
JSON to OUT_DIR/eea_figure_country_level.json and, when a year-by-country table is found
inside it, prints the rows for Finland, Germany, Belgium, France and Spain.
The JSON is treated as data only.
"""

import datetime as dt
import hashlib
import json
import os
import sys

import requests

UA = "Mozilla/5.0 (research-client)"
BASE = "https://www.eea.europa.eu"
PATH = "/en/analysis/indicators/greenhouse-gas-emission-intensity-of-1/greenhouse-gas-emission-intensity-1"
WANT = ["Finland", "Germany", "Belgium", "France", "Spain", "EU-27"]


def walk(o, path=""):
    """Yield (path, value) for every dict that looks like a column table."""
    if isinstance(o, dict):
        keys = list(o.keys())
        if "Countries" in keys or any(k in ("2024", "2025") for k in keys):
            yield path, o
        for k, v in o.items():
            for x in walk(v, path + "/" + str(k)):
                yield x
    elif isinstance(o, list):
        for i, v in enumerate(o):
            for x in walk(v, path + "/" + str(i)):
                yield x


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    tried = []
    data = None
    for url in (BASE + "/++api++" + PATH, BASE + "/api/SITE" + PATH, BASE + PATH):
        try:
            r = requests.get(
                url,
                headers={"User-Agent": UA, "Accept": "application/json"},
                timeout=90,
            )
        except Exception as e:
            tried.append((url, repr(e)[:120]))
            continue
        tried.append(
            (url, r.status_code, r.headers.get("content-type"), len(r.content))
        )
        if r.status_code == 200 and "json" in (r.headers.get("content-type") or ""):
            data = r.json()
            raw = r.content
            used = url
            break
    for t in tried:
        print("tried", t)
    if data is None:
        print("no JSON found")
        return
    out = os.path.join(out_dir, "eea_figure_country_level.json")
    with open(out, "wb") as f:
        f.write(raw)
    print(
        "saved",
        out,
        len(raw),
        hashlib.sha256(raw).hexdigest(),
        dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "from",
        used,
    )
    for k in ("title", "effective", "modified", "created", "description"):
        print(k, "=", str(data.get(k))[:300])
    for path, tab in walk(data):
        if "Countries" in tab and isinstance(tab["Countries"], list):
            names = tab["Countries"]
            years = sorted(k for k in tab if k.isdigit())
            print(
                "table at",
                path,
                "| countries",
                len(names),
                "| years",
                years[0],
                "to",
                years[-1],
            )
            for c in WANT:
                if c in names or ("<b>%s</b>" % c) in names:
                    i = names.index(c) if c in names else names.index("<b>%s</b>" % c)
                    print("  ", c, {y: tab[y][i] for y in years[-4:]})
            break
    else:
        print("no column table found; top-level keys:", list(data.keys())[:40])


if __name__ == "__main__":
    main()
