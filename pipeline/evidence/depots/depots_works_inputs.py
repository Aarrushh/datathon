"""Build the sourced inputs of the depot works test (feature F-09, task T-017).

Usage:
    python pipeline/evidence/depots/depots_works_inputs.py

It reads saved raw copies only (pipeline/evidence/data_raw/depots_press/), the depot table
(pipeline/evidence/tables/depots.csv) and the settings. It downloads nothing. Every figure is
taken out of the saved text by the pattern next to it, so no value is typed here. The run stops
with an error when a quote is no longer in its raw copy.

It writes pipeline/evidence/tables/depot_works_inputs.csv, one row per value:
    item, value, unit, class, source_name, source_url, published_date, quote, raw_file, notes
class is the evidence tag: V verified source, D derived from source data, P proxy, A assumption.
"""

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from pipeline.common.paths import project_root
from pipeline.common.tables import read_table, write_table
from pipeline.settings.settings import load_settings

PRESS = "pipeline/evidence/data_raw/depots_press"
OUT = "pipeline/evidence/tables/depot_works_inputs.csv"
COLUMNS = [
    "item",
    "value",
    "unit",
    "class",
    "source_name",
    "source_url",
    "published_date",
    "quote",
    "raw_file",
    "notes",
]

# (item, raw copy, public URL, date of the note, quote that must be in the raw copy,
#  pattern whose first group is the figure inside that quote, unit, multiplier, note)
PRESS_VALUES = [
    (
        "crtm_payment_2025_eur",
        "emt_cuentas_2025.txt",
        "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-aprueba-sus-cuentas-anuales-que-arrojan-resultado-positivo-en-2025/",
        "2026-03-25",
        "la aportación del Consorcio Regional de Transportes de Madrid, marcada por el pago de la tarifa "
        "de equilibrio y la facturación de servicios especiales, alcanza una cifra de 776,8 millones de euros",
        r"alcanza una cifra de ([\d.,]+) millones de euros",
        "EUR",
        1e6,
        "What the transport authority paid EMT in 2025 for running the bus service (balance tariff "
        "plus special services). EMT's income from car parks, advertising and the city council is not in it.",
    ),
    (
        "carabanchel_phase3_positions",
        "carabanchel_118.txt",
        "https://diario.madrid.es/blog/notas-de-prensa/arranca-la-nueva-estacion-de-carga-electrica-de-emt-madrid-en-carabanchel-que-puede-abastecer-de-energia-a-118-autobuses-a-la-vez/",
        "2024-03-18",
        "La nueva estación, que dispone de 118 pantógrafos invertidos",
        r"que dispone de (\d+) pantógrafos invertidos",
        "charging positions",
        1,
        "The largest single works phase EMT has finished inside a depot that kept running (phase 3 of 4).",
    ),
    (
        "sanchinarro_contract_positions",
        "sanchinarro_114.txt",
        "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-instalara-114-pantografos-para-electrificar-el-centro-de-operaciones-de-sanchinarro/",
        "2026-03-29",
        "EMT Madrid instalará 114 pantógrafos para electrificar el Centro de Operaciones de Sanchinarro",
        r"instalará (\d+) pantógrafos",
        "charging positions",
        1,
        "One works contract of 12 months, under one canopy at the south end of the site.",
    ),
]


def squeeze(text):
    return re.sub(r"\s+", " ", text)


def figure(text):
    """A Spanish-format figure ('776,8', '12.581.413,59') as a number."""
    return float(text.replace(".", "").replace(",", "."))


def press_rows(root):
    rows = {}
    for item, name, url, date, quote, pattern, unit, times, note in PRESS_VALUES:
        path = root / PRESS / name
        text = squeeze(path.read_text(encoding="utf-8"))
        if squeeze(quote) not in text:
            raise SystemExit(f"quote for {item} is not in {PRESS}/{name}: {quote}")
        found = re.search(pattern, squeeze(quote))
        if found is None:
            raise SystemExit(f"no figure for {item} in its quote: {quote}")
        rows[item] = {
            "item": item,
            "value": figure(found.group(1)) * times,
            "unit": unit,
            "class": "V",
            "source_name": "Ayuntamiento de Madrid, press note (diario.madrid.es)",
            "source_url": url,
            "published_date": date,
            "quote": quote,
            "raw_file": f"{PRESS}/{name}",
            "notes": note,
        }
    return rows


def main():
    root = project_root()
    settings = load_settings()
    published = settings["PUBLISHED"]
    rows = press_rows(root)

    depots = read_table(root / "pipeline/evidence/tables/depots.csv").set_index(
        "depot_name"
    )
    for depot in ("Carabanchel", "Sanchinarro"):
        key = f"{depot.lower()}_buses_2021"
        rows[key] = {
            "item": key,
            "value": float(depots.loc[depot, "buses_2021"]),
            "unit": "buses",
            "class": "V",
            "source_name": "Brief section 4.2 (EMT Resumen Ejecutivo 2021), as held in depots.csv",
            "source_url": "",
            "published_date": "2021",
            "quote": "",
            "raw_file": "pipeline/evidence/tables/depots.csv",
            "notes": "Buses based at the depot in 2021; used as the size of the depot the works phase is compared with.",
        }

    rows["bus_km_2025"] = {
        "item": "bus_km_2025",
        "value": float(published["annual_km_2025"]),
        "unit": "km",
        "class": "V",
        "source_name": published["source"],
        "source_url": published["url"],
        "published_date": "2026",
        "quote": "",
        "raw_file": "pipeline/settings/settings.py (PUBLISHED)",
        "notes": "Km EMT's buses ran in 2025, read from the settings.",
    }

    cost = rows["crtm_payment_2025_eur"]["value"] / rows["bus_km_2025"]["value"]
    rows["cost_per_bus_km_eur"] = {
        "item": "cost_per_bus_km_eur",
        "value": round(cost, 4),
        "unit": "EUR per km",
        "class": "D",
        "source_name": "crtm_payment_2025_eur / bus_km_2025 (both rows of this table)",
        "source_url": rows["crtm_payment_2025_eur"]["source_url"],
        "published_date": "2026-03-25",
        "quote": "",
        "raw_file": "",
        "notes": "Average full cost of one bus km in 2025: driver, energy, maintenance, depreciation and overheads. "
        "Used as the cost of one empty km. An empty km carries no extra overheads, so this is on the high side.",
    }

    shares = {}
    for depot, positions in (
        ("carabanchel", "carabanchel_phase3_positions"),
        ("sanchinarro", "sanchinarro_contract_positions"),
    ):
        share = rows[positions]["value"] / rows[f"{depot}_buses_2021"]["value"]
        shares[depot] = share
        rows[f"works_phase_share_{depot}"] = {
            "item": f"works_phase_share_{depot}",
            "value": round(share, 4),
            "unit": "share of the depot's places",
            "class": "D",
            "source_name": f"{positions} / {depot}_buses_2021 (both rows of this table)",
            "source_url": rows[positions]["source_url"],
            "published_date": rows[positions]["published_date"],
            "quote": "",
            "raw_file": "",
            "notes": "Size of one works phase against the buses the depot held in 2021.",
        }

    rows["works_places_lost_share"] = {
        "item": "works_places_lost_share",
        "value": round(max(shares.values()), 2),
        "unit": "share of the depot's places",
        "class": "A",
        "source_name": "larger of works_phase_share_carabanchel and works_phase_share_sanchinarro, rounded to 2 decimals",
        "source_url": rows["sanchinarro_contract_positions"]["source_url"],
        "published_date": "",
        "quote": "",
        "raw_file": "",
        "notes": "Assumption: while a depot is under works it loses the places of one whole works phase for the whole year. "
        "No source says how many places EMT closes at a time, so the depot works test also runs at lower levels.",
    }

    table = pd.DataFrame(list(rows.values()), columns=COLUMNS)
    write_table(table, root / OUT, index=False, encoding="utf-8")
    print(f"saved {OUT}  rows={len(table)}  columns={list(table.columns)}")
    print(table[["item", "value", "unit", "class"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
