"""src-madrid: quick look at the raw Madrid files (read-only, prints heads and zip listings).

Run from the project root:
    pipeline/.venv/Scripts/python.exe -I pipeline/scripts/src_madrid_peek.py
Downloads are untrusted data: files are only read as bytes/text, nothing is executed.
"""
import io
import json
import os
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RAW = os.path.join(ROOT, "pipeline", "data_raw")


def head_bytes(path, n=1200):
    with open(path, "rb") as f:
        b = f.read(n)
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return enc, b.decode(enc)
        except UnicodeDecodeError:
            continue
    return "?", repr(b)


def show_text(path, n=1200):
    enc, t = head_bytes(path, n)
    print("=== %s  (%d bytes, %s)" % (os.path.relpath(path, RAW), os.path.getsize(path), enc))
    print(t)
    print()


def show_zip(path, peek=600, max_members=40):
    print("=== ZIP %s  (%d bytes)" % (os.path.relpath(path, RAW), os.path.getsize(path)))
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        print("members:", len(infos))
        for i in infos[:max_members]:
            print("  %-50s %12d  %s" % (i.filename, i.file_size, "%04d-%02d-%02d" % i.date_time[:3]))
        for i in infos[:max_members]:
            if i.filename.lower().endswith((".txt", ".csv", ".md")) and i.file_size > 0:
                with z.open(i) as f:
                    b = f.read(peek)
                try:
                    t = b.decode("utf-8-sig")
                except UnicodeDecodeError:
                    t = b.decode("latin-1")
                print("--- %s" % i.filename)
                print(t)
    print()


def main():
    which = sys.argv[1:] or ["all"]
    w = set(which)
    if w & {"all", "gtfs"}:
        show_zip(os.path.join(RAW, "emt_gtfs", "transitemt.zip"), peek=500)
        show_zip(os.path.join(RAW, "emt_gtfs", "gtfs_emt.zip"), peek=300)
    if w & {"all", "supply"}:
        for f in ("contenidocochescc_.md", "2026busoferta.csv", "202509ccr.csv", "202511ccr.csv", "202512ccr.csv"):
            show_text(os.path.join(RAW, "emt_supply", f), 2000 if f.endswith(".md") else 900)
        show_zip(os.path.join(RAW, "emt_supply", "2026busoferta.zip"), peek=600)
    if w & {"all", "calendar"}:
        show_text(os.path.join(RAW, "emt_calendar", "calendar.csv"), 1500)
    if w & {"all", "lines"}:
        show_text(os.path.join(RAW, "emt_lines", "linesemt.csv"), 1500)
        show_zip(os.path.join(RAW, "emt_lines", "lines_detail.zip"), peek=0, max_members=15)
    if w & {"all", "ridership"}:
        show_text(os.path.join(RAW, "emt_ridership", "2026demdialineafranjaanual.csv"), 1200)
        show_zip(os.path.join(RAW, "emt_ridership", "2019_2025_dem_linea_franja.zip"), peek=600)
    if w & {"all", "fleet"}:
        show_text(os.path.join(RAW, "fleet", "vehicles.csv"), 1500)
    if w & {"all", "ckan"}:
        for folder in ("emt_gtfs", "emt_supply", "emt_calendar", "emt_lines", "emt_ridership", "fleet"):
            d = os.path.join(RAW, folder)
            for f in sorted(os.listdir(d)):
                if f.startswith("ckan_package_"):
                    with open(os.path.join(d, f), encoding="utf-8") as fh:
                        j = json.load(fh)
                    r = j.get("result", {})
                    print("=== CKAN", f)
                    print("title:", r.get("title"))
                    print("license:", r.get("license_id"), "|", r.get("license_title"), "|", r.get("license_url"))
                    print("modified:", r.get("metadata_modified"), "created:", r.get("metadata_created"))
                    notes = (r.get("notes") or "").replace("\r", " ").replace("\n", " ")
                    print("notes:", notes[:1500])
                    for e in r.get("extras", []) or []:
                        print("  extra:", e.get("key"), "=", str(e.get("value"))[:200])
                    for res in r.get("resources", []):
                        print("  RES:", res.get("name"), "|", res.get("format"), "|", res.get("last_modified"), "|", res.get("url"))
                        d2 = (res.get("description") or "").replace("\r", " ").replace("\n", " ")
                        if d2:
                            print("       desc:", d2[:400])
                    print()


if __name__ == "__main__":
    main()
