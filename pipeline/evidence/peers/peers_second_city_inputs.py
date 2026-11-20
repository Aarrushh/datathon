"""Write the city inputs of the second-city run (Brussels, STIB/MIVB) as an evidence table.
Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_second_city_inputs.py

Reads (saved copies; nothing is downloaded here):
    pipeline/evidence/data_raw/peers/brussels_docs/STIB_statistic_report_2025_en.pdf.txt
    (the text of the STIB statistics report 2025)
    pipeline/evidence/data_raw/peers/web_text/stib_entreprise.txt
    (the text of the page "entreprise" of the STIB activity report 2025)

Writes:
    pipeline/evidence/tables/peer_second_city_inputs.csv

NB3 section 8b runs the lines step and the night-charge test on Brussels. Besides the timetable feed it
needs the inputs that NB1 takes from Madrid's own files: how many articulated buses the operator has,
the size of its bus fleet, which lines run articulated buses, and the peak buses per line. This script
reads the first two from the fleet table of the statistics report (page 20) and the lines with articulated
buses from the activity report, and records that the peak buses per line were not found in the saved
sources. Classes: V read from the cited source, D derived from source values, P stand-in.
"""

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOCS = ROOT / "pipeline/evidence/data_raw/peers/brussels_docs"
REPORT_TEXT = DOCS / "STIB_statistic_report_2025_en.pdf.txt"
REPORT_RAW = (
    "pipeline/evidence/data_raw/peers/brussels_docs/STIB_statistic_report_2025_en.pdf"
)
REPORT_URL = (
    "https://2025.stib-activityreports.brussels/img/STIB_statistic_report_en.pdf"
)
PAGE_TEXT = ROOT / "pipeline/evidence/data_raw/peers/web_text/stib_entreprise.txt"
PAGE_RAW = "pipeline/evidence/data_raw/peers/web_text/stib_entreprise.txt"
PAGE_URL = "https://2025.stib-activityreports.brussels/entreprise"
OUT = ROOT / "pipeline/evidence/tables/peer_second_city_inputs.csv"
CITY = "Brussels"
AS_OF = "2025-12-31"
TABLE = "table 'Fleet of rolling stock in operation', column 2025, page 20"
COLS = [
    "city",
    "field",
    "value",
    "as_of",
    "class",
    "source_url",
    "raw_file",
    "quote",
    "notes",
]
ARTICULATED_ROWS = [
    "Articulated buses",
    "Articulated hybrid buses",
    "Articulated electric buses",
]
NOT_FOUND = "not_found"


def bus_block(text):
    """The lines of the fleet table between the heading 'Bus' and the bus 'Total' row, both included."""
    lines = text.splitlines()
    start = next(
        i
        for i, line in enumerate(lines)
        if "Fleet of rolling stock in operation" in line
    )
    first = next(i for i in range(start, len(lines)) if lines[i].strip() == "Bus")
    last = next(i for i in range(first, len(lines)) if lines[i].startswith("Total"))
    return lines[first : last + 1]


def row_value(block, label):
    """The first number (the 2025 column) of the one row of the block that starts with `label` and dots."""
    hits = [line for line in block if re.match(re.escape(label) + r"\s*\.", line)]
    if len(hits) != 1:
        raise RuntimeError(
            f"expected one row '{label}' in the bus fleet table, found {len(hits)}"
        )
    numbers = re.findall(r"\d[\d,]*", hits[0][len(label) :])
    return int(numbers[0].replace(",", ""))


def articulated_lines(text):
    """The sentences of the activity report on the articulated electric buses, and the lines they name."""
    found = re.search(
        r"[^.]*articulated electric buses have joined the STIB network\..*?on lines ([\d, and]+)\.",
        text,
    )
    if found is None:
        raise RuntimeError(
            "the sentence naming the lines of the articulated electric buses was not found"
        )
    return " ".join(found.group(0).split()), re.findall(r"\d+", found.group(1))


def build():
    for needed in (REPORT_TEXT, PAGE_TEXT):
        if not needed.is_file():
            raise RuntimeError(f"missing saved source text: {needed}")
    quote, art_lines = articulated_lines(PAGE_TEXT.read_text(encoding="utf-8"))
    block = bus_block(REPORT_TEXT.read_text(encoding="utf-8"))
    parts = {label: row_value(block, label) for label in ARTICULATED_ROWS}
    fleet_total = row_value(block, "Total")
    searched = "searched the saved STIB copies under pipeline/evidence/data_raw/peers/brussels_docs/ and web_text/"
    rows = [
        [
            CITY,
            "bus_fleet_total",
            fleet_total,
            AS_OF,
            "V",
            REPORT_URL,
            REPORT_RAW,
            f"Bus ... Total {fleet_total} ({TABLE})",
            "Same value as fleet_total in peers.csv. Includes 12 TaxiBus (not a bus line in the feed).",
        ]
    ]
    for label, value in parts.items():
        rows.append(
            [
                CITY,
                "fleet_" + label.lower().replace(" ", "_"),
                value,
                AS_OF,
                "V",
                REPORT_URL,
                REPORT_RAW,
                f"{label} {value} ({TABLE})",
                "One of the three articulated rows of the bus fleet table.",
            ]
        )
    rows.append(
        [
            CITY,
            "articulated_fleet",
            sum(parts.values()),
            AS_OF,
            "D",
            REPORT_URL,
            REPORT_RAW,
            " + ".join(f"{label} {value}" for label, value in parts.items()),
            "Sum of the three articulated rows. Takes the place of Madrid's count of articulated buses "
            "in the fleet register on the baseline date.",
        ]
    )
    for line in art_lines:
        rows.append(
            [
                CITY,
                "articulated_line",
                line,
                AS_OF,
                "V",
                PAGE_URL,
                PAGE_RAW,
                quote,
                "A line the articulated electric buses ran on in 2025. Takes the place of a row of Madrid's "
                "articulated_lines.csv. No list of every line with articulated buses was found ("
                + searched
                + "): NB1's rule gives the rest of the articulated stock that can be in service to the busiest "
                "other lines (trips per hour).",
            ]
        )
    rows.append(
        [
            CITY,
            "peak_buses_per_line",
            NOT_FOUND,
            AS_OF,
            "P",
            NOT_FOUND,
            NOT_FOUND,
            NOT_FOUND,
            "No published count of buses in service per line and hour band was found ("
            + searched
            + "). Takes the place of Madrid's supply file: the peak is the timetable peak, the stand-in NB1 "
            "uses for a Madrid line with no supply record.",
        ]
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLS)
        writer.writerows(rows)
    print(
        f"read {REPORT_TEXT.relative_to(ROOT).as_posix()}: bus fleet total {fleet_total}, articulated rows {parts}"
    )
    print(
        f"read {PAGE_TEXT.relative_to(ROOT).as_posix()}: lines with articulated electric buses {art_lines}"
    )
    print(f"saved {OUT.relative_to(ROOT).as_posix()} rows: {len(rows)} columns: {COLS}")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    build()
