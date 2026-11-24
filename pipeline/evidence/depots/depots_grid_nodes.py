"""Spare demand capacity at distribution-grid nodes near each EMT depot.

Usage:
    python -I depots_grid_nodes.py DEPOTS_CSV IDE_CSV UFD_CSV OUT_CSV

Inputs (untouched downloads, read as data only):
  IDE_CSV : i-DE (Iberdrola) "mapa de capacidad de consumo", file published 2026-11-04.
  UFD_CSV : UFD (Naturgy) "capacidad de demanda", file published 2026-11-01.
Both follow the CNMC format: one row per busbar above 1 kV, with UTM coordinates
(ETRS89, zone 30N), voltage and "Capacidad firme disponible (MW)".

Output: one row per busbar for the substations closest to each depot (the 3 nearest
substations of each distributor, up to 8 km). Distances are straight-line, depot centre
to substation. Published node capacity is indicative. It is not the depot's contracted
power and not a connection offer.
"""

import csv
import math
import sys

SRC = {
    "i-DE": (
        "https://www.i-de.es/documents/d/guest/2026_11_04_r1-001_demanda-1-",
        "2026-11-04",
    ),
    "UFD": (
        "https://www.ufd.es/wp-content/uploads/2026/11/2026_11_01_R1-002_demanda.csv",
        "2026-11-01",
    ),
}
N_NEAREST = 3
MAX_KM = 8.0

# Distributor of each depot's own supply points, read from the CUPS codes EMT published with its
# electricity tender 24/141/2 (annex "Puntos de suministro - potencias contratadas", Feb 2025).
# CUPS ES0021... = Iberdrola Distribucion (i-DE), stated in BOE-B-2013-37950 for Fuencarral and
# Carabanchel. CUPS ES0022... = Union Fenosa Distribucion (UFD): standard distributor code, and
# UFD substations are the nearest ones to those three sites. Las Tablas has no supply point yet.
SERVING = {
    "Carabanchel": "i-DE",
    "Fuencarral": "i-DE",
    "Entrevías": "UFD",
    "Sanchinarro": "UFD",
    "La Elipa": "UFD",
    "Las Tablas": None,
}


def fmt(s):
    v = num(s)
    return "" if v is None else ("%.2f" % v).rstrip("0").rstrip(".")


def utm30n_to_latlon(x, y):
    """Inverse transverse Mercator, GRS80 ellipsoid, zone 30N (central meridian 3 W)."""
    a, f = 6378137.0, 1 / 298.257222101
    k0, lon0 = 0.9996, math.radians(-3.0)
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    m = y / k0
    mu = m / (a * (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    p1 = (
        mu
        + (3 * e1 / 2 - 27 * e1**3 / 32) * math.sin(2 * mu)
        + (21 * e1**2 / 16 - 55 * e1**4 / 32) * math.sin(4 * mu)
        + (151 * e1**3 / 96) * math.sin(6 * mu)
        + (1097 * e1**4 / 512) * math.sin(8 * mu)
    )
    c1 = ep2 * math.cos(p1) ** 2
    t1 = math.tan(p1) ** 2
    n1 = a / math.sqrt(1 - e2 * math.sin(p1) ** 2)
    r1 = a * (1 - e2) / (1 - e2 * math.sin(p1) ** 2) ** 1.5
    d = (x - 500000.0) / (n1 * k0)
    lat = p1 - (n1 * math.tan(p1) / r1) * (
        d**2 / 2
        - (5 + 3 * t1 + 10 * c1 - 4 * c1**2 - 9 * ep2) * d**4 / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * t1**2 - 252 * ep2 - 3 * c1**2) * d**6 / 720
    )
    lon = lon0 + (
        d
        - (1 + 2 * t1 + c1) * d**3 / 6
        + (5 - 2 * c1 + 28 * t1 - 3 * c1**2 + 8 * ep2 + 24 * t1**2) * d**5 / 120
    ) / math.cos(p1)
    return math.degrees(lat), math.degrees(lon)


def km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def num(s):
    s = (
        (s or "").strip().replace(".", "").replace(",", ".")
        if (s or "").count(",") == 1
        else (s or "").strip()
    )
    try:
        return float(s)
    except ValueError:
        return None


def col(row, start):
    for k in row:
        if k and k.strip().lower().startswith(start.lower()):
            return (row[k] or "").strip()
    return ""


def load(path, distributor):
    out = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f, delimiter=";"):
            if col(row, "Provincia").lower() != "madrid":
                continue
            x, y = num(col(row, "Coordenada UTM X")), num(col(row, "Coordenada UTM Y"))
            if x is None or y is None:
                continue
            lat, lon = utm30n_to_latlon(x, y)
            if distributor == "i-DE":
                name = " ".join(col(row, "Denominación del Punto").split())
                site = col(row, "Subestación")
            else:
                name = col(row, "Nombre Subestación")
                site = col(row, "Matrícula Sub") or name
            out.append(
                {
                    "distributor": distributor,
                    "site": site,
                    "name": name,
                    "lat": lat,
                    "lon": lon,
                    "municipio": col(row, "Municipio"),
                    "kv": col(row, "Nivel de tensi"),
                    "spare": col(row, "Capacidad firme disponible"),
                    "occupied": col(
                        row, "Capacidad de acceso firme de demanda ocupada"
                    ),
                    "pending": col(row, "Capacidad de acceso firme admitida")
                    or col(row, "Capacidad firme admitida"),
                    "nudo0": col(row, "Nudo 0"),
                    "comment": col(row, "Comentarios"),
                    "rdt": col(row, "Nudo Afección RdT"),
                }
            )
    return out


def main():
    depots_csv, ide_csv, ufd_csv, out_csv = sys.argv[1:5]
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with open(depots_csv, encoding="utf-8-sig", newline="") as f:
        depots = [
            (r["depot_name"], float(r["latitude"]), float(r["longitude"]))
            for r in csv.DictReader(f)
        ]
    nodes = load(ide_csv, "i-DE") + load(ufd_csv, "UFD")
    print(
        "Madrid-province busbars: i-DE %d, UFD %d"
        % (
            sum(n["distributor"] == "i-DE" for n in nodes),
            sum(n["distributor"] == "UFD" for n in nodes),
        )
    )
    lats = [n["lat"] for n in nodes]
    lons = [n["lon"] for n in nodes]
    print(
        "coordinate check: lat %.3f..%.3f, lon %.3f..%.3f (Madrid province is about 39.9..41.2, -4.6..-3.05)"
        % (min(lats), max(lats), min(lons), max(lons))
    )
    rows = []
    for depot, dlat, dlon in depots:
        print("==", depot)
        serving = SERVING.get(depot)
        for dist in ("i-DE", "UFD"):
            if serving is None:
                role = "distributor of this planned site not established; both networks listed"
            elif dist == serving:
                role = "SERVING distributor (depot's own CUPS codes)"
            else:
                role = (
                    "other distributor, does not supply the depot today; reference only"
                )
            sites = {}
            for n in nodes:
                if n["distributor"] != dist:
                    continue
                d = km(dlat, dlon, n["lat"], n["lon"])
                key = (n["site"], round(n["lat"], 4), round(n["lon"], 4))
                sites.setdefault(key, [d, []])[1].append(n)
            ranked = sorted(sites.items(), key=lambda kv: kv[1][0])
            near = [kv for kv in ranked[:N_NEAREST] if kv[1][0] <= MAX_KM]
            if not near:
                d0 = ranked[0][1][0] if ranked else float("nan")
                print(
                    "   %s: no substation within %.0f km (nearest %.1f km)"
                    % (dist, MAX_KM, d0)
                )
                rows.append(
                    [
                        depot,
                        dist,
                        "none within %.0f km" % MAX_KM,
                        "",
                        "",
                        "%.2f" % d0,
                        SRC[dist][1],
                        SRC[dist][0],
                        "%s; nearest %s substation is %.1f km away" % (role, dist, d0),
                        "D: no %s substation within %.0f km, computed from the %s capacity file of %s"
                        % (dist, MAX_KM, dist, SRC[dist][1]),
                    ]
                )
                continue
            for rank, (key, (d, bars)) in enumerate(near, start=1):
                for n in bars:
                    note = (
                        "%s; rank %d of %s substations by distance; municipio %s; occupied %s MW; admitted-not-evaluated %s MW"
                        % (
                            role,
                            rank,
                            dist,
                            n["municipio"],
                            fmt(n["occupied"]) or "n/a",
                            fmt(n["pending"]) or "n/a",
                        )
                    )
                    if n["nudo0"] not in ("", "0"):
                        note += "; flagged Nudo 0"
                    if n["rdt"]:
                        note += "; transmission node %s" % n["rdt"]
                    if n["comment"]:
                        note += "; comment: %s" % n["comment"]
                    note += "; indicative only, not the depot connection"
                    rows.append(
                        [
                            depot,
                            dist,
                            n["name"],
                            fmt(n["kv"]),
                            fmt(n["spare"]),
                            "%.2f" % d,
                            SRC[dist][1],
                            SRC[dist][0],
                            note,
                            "D: busbar and spare capacity as published in the %s capacity file of %s; distance to the depot computed"
                            % (dist, SRC[dist][1]),
                        ]
                    )
                    print(
                        "   %s | %.2f km | %-28s | %5s kV | spare %6s MW | occupied %7s | %s"
                        % (
                            dist,
                            d,
                            n["name"][:28],
                            n["kv"],
                            n["spare"],
                            n["occupied"],
                            n["municipio"],
                        )
                    )
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "depot_name",
                "distributor",
                "node_name",
                "voltage_kv",
                "spare_capacity_mw",
                "distance_km",
                "published_date",
                "source_url",
                "notes",
                "class",
            ]
        )
        w.writerows(rows)
    print("wrote", out_csv, "rows", len(rows))


if __name__ == "__main__":
    main()
