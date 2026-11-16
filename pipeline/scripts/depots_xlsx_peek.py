"""Print the contents of a downloaded .xlsx as plain text (values only, nothing is executed).

Usage:
    python -I depots_xlsx_peek.py FILE.xlsx [MAX_ROWS_PER_SHEET] [FILTER_REGEX]

For each sheet prints its size, then up to MAX_ROWS rows (default 60) with empty cells dropped.
With FILTER_REGEX only rows whose text matches (case-insensitive) are printed, plus the first 3 rows.
"""
import re
import sys

from openpyxl import load_workbook


def main():
    path = sys.argv[1]
    max_rows = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    flt = re.compile(sys.argv[3], re.I) if len(sys.argv) > 3 else None
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    wb = load_workbook(path, read_only=True, data_only=True)
    for ws in wb.worksheets:
        try:
            dims = ws.calculate_dimension()
        except Exception:
            dims = "unknown"
        print("=== sheet", repr(ws.title), "| dims", dims)
        shown = 0
        for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
            cells = ["" if v is None else str(v).strip() for v in row]
            if not any(cells):
                continue
            line = " | ".join(cells).rstrip(" |")
            if flt is not None and i > 3 and not flt.search(line):
                continue
            print("%5d: %s" % (i, line[:600]))
            shown += 1
            if shown >= max_rows:
                print("   ... (row limit reached)")
                break


if __name__ == "__main__":
    main()
