"""Download the solar yield at each depot from PVGIS (feature F-10, task T-018).

Usage:
    python pipeline/evidence/depots/depots_solar_fetch.py

PVGIS is the Photovoltaic Geographical Information System of the European Commission's Joint
Research Centre. Its web service is public and needs no account. For each of the five depots of
depots.csv three answers are saved as raw copies in pipeline/evidence/data_raw/depots_solar/:

    pvgis_pvcalc_flat_<depot>.json     yearly and monthly energy of 1 kWp of panels lying flat
    pvgis_pvcalc_optimal_<depot>.json  the same with the tilt and direction PVGIS finds best
    pvgis_drcalc_flat_<depot>.json     the average day of every month, hour by hour (UTC)

Every download goes through pipeline/common/fetch.py, which keeps a raw copy that already exists
and writes one line to the fetch log. The table is built from the raw copies by
depots_solar_inputs.py, which downloads nothing.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from pipeline.common.fetch import fetch
from pipeline.common.paths import project_root
from pipeline.common.tables import read_table

API = "https://re.jrc.ec.europa.eu/api/v5_3"
RAW = "pipeline/evidence/data_raw/depots_solar"
DEPOTS = ["Carabanchel", "Fuencarral", "La Elipa", "Entrevías", "Sanchinarro"]
SYSTEM_LOSS_PCT = 14  # the default system loss PVGIS proposes
HEADERS = {"User-Agent": "depot-solar-research/1.0", "Accept": "application/json"}


def slug(depot):
    """The depot name as used in file names: plain letters, no spaces."""
    plain = depot.replace("í", "i").replace("á", "a").replace("é", "e")
    return plain.replace(" ", "_")


def urls(lat, lon):
    """The three PVGIS questions for one point, by the name of the raw copy."""
    point = f"lat={lat:.4f}&lon={lon:.4f}"
    system = f"peakpower=1&loss={SYSTEM_LOSS_PCT}&outputformat=json"
    return {
        "pvgis_pvcalc_flat": f"{API}/PVcalc?{point}&{system}&angle=0&aspect=0",
        "pvgis_pvcalc_optimal": f"{API}/PVcalc?{point}&{system}&optimalangles=1",
        "pvgis_drcalc_flat": f"{API}/DRcalc?{point}&month=0&global=1&angle=0&aspect=0"
        "&localtime=0&outputformat=json",
    }


def main():
    root = project_root()
    depots = read_table(root / "pipeline/evidence/tables/depots.csv").set_index(
        "depot_name"
    )
    for depot in DEPOTS:
        lat, lon = (
            float(depots.loc[depot, "latitude"]),
            float(depots.loc[depot, "longitude"]),
        )
        for name, url in urls(lat, lon).items():
            fetch(url, root / RAW / f"{name}_{slug(depot)}.json", headers=HEADERS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
