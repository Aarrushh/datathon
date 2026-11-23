"""Summarise the quarter-hourly load curves EMT published with its 2025 electricity tender.

Usage:
    python -I depots_load_curves.py CURVES_XLSX POWERS_XLSX OUT_SUMMARY_CSV OUT_HOURLY_CSV

CURVES_XLSX : "INFORME CURVAS CARGA CUARTOHORARIA" (expediente 24/141/2). One row per supply
              point (CUPS) and quarter-hour, 1 Aug 2023 to 31 Jul 2024.
POWERS_XLSX : "PUNTOS DE SUMINISTRO POTENCIAS CONTRATADAS" from the same tender (name, tariff,
              contracted kW per period P1..P6 for every supply point).
The files are read as data only. Nothing in them is executed.

Unit of ACTIVA_IMPORTACION is not stated in the file. Despite the file name, every complete
supply point has 8,784 rows = 366 days x 24 hours, so the rows are hourly. Read as kWh per
hour (= average kW over the hour) the maxima sit just under the contracted power of each
supply point, which is the reading adopted. The "times 4" column is kept only to show the
alternative (kWh per quarter-hour) reading, which would put most points far above contract.
"""

import csv
import os
import sys
from collections import defaultdict

from openpyxl import load_workbook

DEPOT_WORDS = ("CARABANCHEL", "FUENCARRAL", "ENTREVIAS", "SANCHINARRO", "ELIPA")
ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
TAG = "D: summarised from the hourly load curves EMT published with its electricity tender 24/141/2"


def project_path(path):
    """The path of a saved raw copy as written in the tables: from the project root, with /."""
    return os.path.relpath(os.path.abspath(path), ROOT).replace("\\", "/")


def load_powers(path):
    out = {}
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if i == 1 or not row or row[4] is None:
            continue
        cups = str(row[4]).strip()
        try:
            p = [float(v) if v is not None else 0.0 for v in row[6:12]]
        except (TypeError, ValueError):
            continue
        out[cups] = {
            "name": str(row[1]).strip(),
            "address": str(row[3]).strip(),
            "tariff": str(row[5]).strip(),
            "p": p,
        }
    return out


def main():
    curves, powers_path, out_summary, out_hourly = sys.argv[1:5]
    raw_file = project_path(curves) + "; " + project_path(powers_path)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    powers = load_powers(powers_path)
    print("supply points in the contracted-power annex:", len(powers))
    wb = load_workbook(curves, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    stat = defaultdict(
        lambda: {
            "n": 0,
            "sum": 0.0,
            "max": -1.0,
            "max_at": None,
            "first": None,
            "last": None,
            "night_max": -1.0,
            "night_max_at": None,
            "over_p6_qh": 0,
            "hour_sum": [0.0] * 24,
            "hour_n": [0] * 24,
            "hour_max": [0.0] * 24,
            "month_max": defaultdict(float),
        }
    )
    header_seen = False
    for row in ws.iter_rows(values_only=True):
        if not header_seen:
            if row and len(row) > 2 and row[1] == "CUPS":
                header_seen = True
            continue
        if not row or row[1] is None or row[2] is None:
            continue
        cups, ts, val = str(row[1]).strip(), row[2], row[3]
        try:
            v = float(val)
        except (TypeError, ValueError):
            continue
        if isinstance(ts, str):
            import datetime as dt

            ts = dt.datetime.strptime(ts[:19], "%Y-%m-%d %H:%M:%S")
        s = stat[cups]
        # A reading above 3x the highest contracted power is treated as a meter artefact
        # (EC Fuencarral shows 25,000-40,000 on its first metered day only). It is counted, not used.
        pw = powers.get(cups)
        if pw and max(pw["p"]) > 0 and v > 3 * max(pw["p"]):
            s["anomalies"] = s.get("anomalies", 0) + 1
            continue
        s["n"] += 1
        s["sum"] += v
        if s["first"] is None or ts < s["first"]:
            s["first"] = ts
        if s["last"] is None or ts > s["last"]:
            s["last"] = ts
        if v > s["max"]:
            s["max"], s["max_at"] = v, ts
        h = ts.hour
        if (h >= 23 or h < 6) and v > s["night_max"]:
            s["night_max"], s["night_max_at"] = v, ts
        s["hour_sum"][h] += v
        s["hour_n"][h] += 1
        if v > s["hour_max"][h]:
            s["hour_max"][h] = v
        key = ts.strftime("%Y-%m")
        if v > s["month_max"][key]:
            s["month_max"][key] = v
    print("supply points in the load-curve file:", len(stat))
    rows, hourly = [], []
    for cups in sorted(stat, key=lambda c: -stat[c]["max"]):
        s = stat[cups]
        p = (
            powers.get(cups)
            or powers.get(cups[:20])
            or {"name": "not in annex", "address": "", "tariff": "", "p": [0.0] * 6}
        )
        p6 = max(p["p"]) if p["p"] else 0.0
        is_depot = any(w in p["name"].upper() for w in DEPOT_WORDS) and not p[
            "name"
        ].upper().startswith(("APARCAMIENTO", "BICIMAD"))
        months = sorted(s["month_max"].items())
        rows.append(
            [
                cups,
                p["name"],
                p["tariff"],
                "yes" if is_depot else "no",
                s["n"],
                s["first"].strftime("%Y-%m-%d"),
                s["last"].strftime("%Y-%m-%d"),
                "%.0f" % p6,
                "%.1f" % s["max"],
                s["max_at"].strftime("%Y-%m-%d %H:%M"),
                "%.1f" % (4 * s["max"]),
                "%.1f" % s["night_max"],
                s["night_max_at"].strftime("%Y-%m-%d %H:%M")
                if s["night_max_at"]
                else "",
                "%.1f" % (s["sum"] / s["n"]),
                "%.0f" % s["sum"],
                "; ".join("%s=%.0f" % (k, v) for k, v in months),
                s.get("anomalies", 0),
                raw_file,
                TAG,
            ]
        )
        print(
            "%s | %-34s | %s | n=%d | contracted max %.0f kW | raw max %.1f at %s | x4 = %.0f | night raw max %.1f | raw mean %.1f | raw sum %.0f"
            % (
                cups,
                p["name"][:34],
                p["tariff"],
                s["n"],
                p6,
                s["max"],
                s["max_at"],
                4 * s["max"],
                s["night_max"],
                s["sum"] / s["n"],
                s["sum"],
            )
        )
        if is_depot:
            for h in range(24):
                n = s["hour_n"][h]
                hourly.append(
                    [
                        cups,
                        p["name"],
                        h,
                        "%.1f" % (s["hour_sum"][h] / n if n else 0.0),
                        "%.1f" % s["hour_max"][h],
                        n,
                        raw_file,
                        TAG,
                    ]
                )
    with open(out_summary, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "cups",
                "supply_point_name",
                "tariff",
                "is_depot_supply",
                "n_quarter_hours",
                "first_day",
                "last_day",
                "contracted_kw_max_period",
                "raw_max_value",
                "raw_max_at",
                "raw_max_times_4",
                "raw_max_23h_06h",
                "raw_max_23h_06h_at",
                "raw_mean_value",
                "raw_sum_value",
                "raw_max_by_month",
                "readings_dropped_as_artefacts",
                "raw_file",
                "class",
            ]
        )
        w.writerows(rows)
    with open(out_hourly, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "cups",
                "supply_point_name",
                "hour",
                "raw_mean_value",
                "raw_max_value",
                "n_quarter_hours",
                "raw_file",
                "class",
            ]
        )
        w.writerows(hourly)
    print("wrote", out_summary, len(rows), "rows;", out_hourly, len(hourly), "rows")


if __name__ == "__main__":
    main()
