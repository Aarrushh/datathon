"""feeds: read a saved timetable feed (GTFS zip) for the check scripts, independently of the analysis.

    from pipeline.checks.feeds import day_trips

    trips = day_trips(zip_path, "20261118", route_ids)   one row per trip run on that date

The distance of a trip is the length of its shape, measured here point to point on the shape's
coordinates (haversine), so it does not depend on the unit or the presence of a feed's own
shape_dist_traveled column. Nothing in the feed is executed. This module only reads and prints.
"""

from __future__ import annotations

import datetime
import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.checks.check import check

EARTH_RADIUS_KM = 6371.0088
WEEKDAYS = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]
# Bus route types: 3 (basic GTFS) and 700 to 799 (extended route types).
BUS_TYPE_LOW, BUS_TYPE_HIGH = 700, 799


def _table(
    feed: zipfile.ZipFile, name: str, columns: list[str] | None = None
) -> pd.DataFrame:
    if name not in feed.namelist():
        return pd.DataFrame(columns=columns or [])
    with feed.open(name) as handle:
        frame = pd.read_csv(
            io.TextIOWrapper(handle, encoding="utf-8-sig"),
            dtype=str,
            usecols=lambda c: columns is None or c in columns,
        )
    return frame


def is_bus(route_type: str) -> bool:
    try:
        value = int(route_type)
    except (TypeError, ValueError):
        return False
    return value == 3 or BUS_TYPE_LOW <= value <= BUS_TYPE_HIGH


def active_services(feed: zipfile.ZipFile, date: str) -> set[str]:
    """service_id values that run on the date (YYYYMMDD): calendar.txt, then calendar_dates.txt."""
    day = WEEKDAYS[
        datetime.date(int(date[:4]), int(date[4:6]), int(date[6:])).weekday()
    ]
    calendar = _table(feed, "calendar.txt")
    active: set[str] = set()
    if not calendar.empty:
        on = (calendar["start_date"] <= date) & (calendar["end_date"] >= date)
        active = set(calendar.loc[on & (calendar[day] == "1"), "service_id"])
    dates = _table(feed, "calendar_dates.txt")
    if not dates.empty:
        today = dates[dates["date"] == date]
        active |= set(today.loc[today["exception_type"] == "1", "service_id"])
        active -= set(today.loc[today["exception_type"] == "2", "service_id"])
    return active


def shape_km(feed: zipfile.ZipFile, shape_ids: set[str]) -> dict[str, float]:
    """Length in km of each shape, point to point along its coordinates."""
    shapes = _table(
        feed,
        "shapes.txt",
        ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"],
    )
    shapes = shapes[shapes["shape_id"].isin(shape_ids)].copy()
    if shapes.empty:
        return {}
    shapes["seq"] = shapes["shape_pt_sequence"].astype(int)
    shapes["lat"] = np.radians(shapes["shape_pt_lat"].astype(float))
    shapes["lon"] = np.radians(shapes["shape_pt_lon"].astype(float))
    shapes = shapes.sort_values(["shape_id", "seq"])
    same = shapes["shape_id"].eq(shapes["shape_id"].shift())
    dlat = shapes["lat"].diff()
    dlon = shapes["lon"].diff()
    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(shapes["lat"]) * np.cos(shapes["lat"].shift()) * np.sin(dlon / 2) ** 2
    )
    step = 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a.clip(0, 1)))
    shapes["step"] = step.where(same, 0.0).fillna(0.0)
    return shapes.groupby("shape_id")["step"].sum().to_dict()


def day_trips(path: Path, date: str, route_ids: set[str] | None = None) -> pd.DataFrame:
    """Every bus trip run on the date (YYYYMMDD): trip_id, route_id, line (public code), km.

    route_ids limits the trips to a perimeter; None keeps every bus route of the feed.
    A trip whose shape has no geometry gets km = NaN, and a failed check says how many.
    """
    with zipfile.ZipFile(path) as feed:
        routes = _table(
            feed, "routes.txt", ["route_id", "route_short_name", "route_type"]
        )
        routes = routes[routes["route_type"].map(is_bus)]
        if route_ids is not None:
            routes = routes[routes["route_id"].isin(route_ids)]
        trips = _table(
            feed, "trips.txt", ["trip_id", "route_id", "service_id", "shape_id"]
        )
        trips = trips.drop_duplicates("trip_id")
        services = active_services(feed, date)
        trips = trips[
            trips["route_id"].isin(set(routes["route_id"]))
            & trips["service_id"].isin(services)
        ]
        lengths = shape_km(feed, set(trips["shape_id"].dropna()))
    code = dict(zip(routes["route_id"], routes["route_short_name"]))
    trips = trips.assign(
        line=trips["route_id"].map(code).fillna(trips["route_id"]),
        km=trips["shape_id"].map(lengths),
    )
    missing = int(trips["km"].isna().sum())
    check(
        f"{Path(path).name}: every trip run on {date} has a shape to measure",
        len(trips) > 0 and missing == 0,
        f"{len(trips) - missing} of {len(trips)} trips measured",
    )
    return trips[["trip_id", "route_id", "line", "km"]].reset_index(drop=True)
