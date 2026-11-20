"""Task T-025: the helpers of the proof scripts return the expected result on fixed inputs."""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pytest

from pipeline.checks import check as check_module
from pipeline.checks.check_numbers_shown import matches, shown_numbers
from pipeline.checks.check_report import names_pdf
from pipeline.checks.check_signoff import person_problem
from pipeline.checks.feeds import day_trips, shape_km


@pytest.fixture(autouse=True)
def fresh_results():
    check_module.reset()
    yield
    check_module.reset()


def small_feed(path: Path) -> Path:
    files = {
        "routes.txt": "route_id,route_short_name,route_type\nr1,27,3\nr2,M1,1\n",
        "trips.txt": "route_id,service_id,trip_id,shape_id\nr1,wk,t1,s1\nr1,we,t2,s1\nr2,wk,t3,s1\n",
        "calendar.txt": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
        "wk,1,1,1,1,1,0,0,20260101,20261231\nwe,0,0,0,0,0,1,1,20260101,20261231\n",
        "shapes.txt": "shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence\ns1,40.0,-3.0,1\ns1,40.0,-3.01,3\ns1,40.01,-3.01,2\n",
    }
    with zipfile.ZipFile(path, "w") as feed:
        for name, text in files.items():
            feed.writestr(name, text)
    return path


def test_shape_km_follows_point_order(tmp_path):
    with zipfile.ZipFile(small_feed(tmp_path / "feed.zip")) as feed:
        km = shape_km(feed, {"s1"})
    # points in sequence order: 0.01 degree north and west (1.401 km), then 0.01 degree south (1.112 km)
    assert km["s1"] == pytest.approx(1.401 + 1.112, abs=0.01)


def test_day_trips_keeps_bus_trips_of_the_day(tmp_path):
    trips = day_trips(small_feed(tmp_path / "feed.zip"), "20261118")
    assert list(trips["trip_id"]) == ["t1"]
    assert list(trips["line"]) == ["27"]
    assert all(passed for passed, _, _ in check_module.results())


def test_shown_numbers_leaves_out_names_years_and_small_counts():
    shown = [
        w
        for w, *_ in shown_numbers(
            "In 2030 H1 and V-04: 4 depots, 338,944.7 km, 20.9 % and 1.2 M euro"
        )
    ]
    assert shown == ["338,944.7", "20.9 %", "1.2 M"]


def test_matches_at_the_precision_shown():
    pool = np.array([0.209, 338944.68, 1_234_000.0])
    found = {
        w: matches(pool, v, h, u)
        for w, v, h, u in shown_numbers("338,944.7 and 20.9 % and 1.2 M and 339,000")
    }
    assert found == {"338,944.7": True, "20.9 %": True, "1.2 M": True, "339,000": False}


def test_person_problem_needs_one_named_person():
    assert person_problem("") != ""
    assert person_problem("Claude Agent") != ""
    assert person_problem("Ana Garcia, Luis Perez") != ""
    assert person_problem("TBD") != ""
    assert person_problem("Ana Garcia") == ""


def test_names_pdf_needs_a_pdf_output():
    pdf = Path("Analytical_Report.pdf")
    assert names_pdf('OUT = "Analytical_Report.pdf"', pdf)
    assert names_pdf('stem = "Analytical_Report"; out = stem + ".pdf"', pdf)
    assert not names_pdf('stem = "Analytical_Report"; out = stem + ".html"', pdf)
