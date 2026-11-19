"""Tests of the duty re-cut of one line (task T-015, feature F-08).

The method lives in one cell of NB1 (the notebooks are edited directly, rule R-15). Each case runs that
very cell on a small made-up line, so the tests cover the code the notebook runs. No case reads project
data or runs the notebook.
"""

import json
from pathlib import Path

import pytest

NOTEBOOK = (
    Path(__file__).resolve().parents[1]
    / "analysis"
    / "notebooks"
    / "NB1_lines_fleet.ipynb"
)
MARK = "# RECUT-CORE"
RANGE_KM = 100.0
WAIT_MAX_S = 3600
EMPTY_KMH = 20.0


@pytest.fixture(scope="module")
def recut_line():
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    sources = ["".join(cell["source"]) for cell in cells if cell["cell_type"] == "code"]
    found = [source for source in sources if source.startswith(MARK)]
    assert len(found) == 1, f"NB1 must hold exactly one cell that starts with {MARK}"
    names = {}
    exec(compile(found[0], "NB1 re-cut cell", "exec"), names)
    return names["recut_line"]


def trip(duty, hour, km=20.0, start="T", end="T", far=None, depot_km=1.0):
    """One trip that leaves on the hour and takes 50 minutes."""
    return {
        "duty": duty,
        "dep": hour * 3600,
        "arr": hour * 3600 + 3000,
        "km": km,
        "pout": depot_km,
        "pin": depot_km,
        "s": start,
        "e": end,
        "far": far or {},
    }


def run(recut_line, trips, allow_extra_bus=True):
    return recut_line(trips, RANGE_KM, WAIT_MAX_S, EMPTY_KMH, allow_extra_bus)


def assert_every_trip_on_exactly_one_bus(result, trips):
    placed = sorted(position for bus in result["buses"] for position in bus)
    assert placed == list(range(len(trips)))


def assert_no_bus_on_two_trips_at_once(result, trips):
    for bus in result["buses"]:
        for first, second in zip(bus, bus[1:]):
            assert trips[first]["arr"] <= trips[second]["dep"]


def test_a_line_whose_duties_all_fit_is_left_as_it_is(recut_line):
    trips = [trip("A", 6), trip("A", 7), trip("B", 6), trip("B", 8)]
    result = run(recut_line, trips)
    assert result["buses"] == [[0, 1], [2, 3]]
    assert result["moves"] == []
    assert result["n_timetable"] == 2
    assert result["km"] == [42.0, 42.0]


def test_a_free_bus_of_the_line_takes_trips_and_no_bus_is_added(recut_line):
    trips = [trip("A", hour) for hour in range(6, 12)] + [trip("B", 6), trip("B", 7)]
    result = run(recut_line, trips)
    assert len(result["buses"]) == 2
    assert max(result["km"]) <= RANGE_KM
    assert result["moves"] and not any(move["extra_bus"] for move in result["moves"])
    assert_every_trip_on_exactly_one_bus(result, trips)
    assert_no_bus_on_two_trips_at_once(result, trips)


def test_an_extra_bus_is_added_only_when_no_bus_on_the_road_can_help(recut_line):
    trips = [trip("A", hour) for hour in range(6, 12)] + [
        trip("B", hour) for hour in range(6, 10)
    ]
    result = run(recut_line, trips)
    assert len(result["buses"]) == 3
    assert result["n_timetable"] == 2
    assert max(result["km"]) <= RANGE_KM
    assert_every_trip_on_exactly_one_bus(result, trips)
    assert_no_bus_on_two_trips_at_once(result, trips)


def test_without_extra_buses_the_duty_stays_short_and_no_trip_is_lost(recut_line):
    trips = [trip("A", hour) for hour in range(6, 12)] + [
        trip("B", hour) for hour in range(6, 12)
    ]
    result = run(recut_line, trips, allow_extra_bus=False)
    assert len(result["buses"]) == 2
    assert sum(km > RANGE_KM for km in result["km"]) == 2
    assert_every_trip_on_exactly_one_bus(result, trips)


def test_a_duty_twice_the_range_is_split_over_several_extra_buses(recut_line):
    trips = [trip("A", hour) for hour in range(5, 17)]
    result = run(recut_line, trips)
    assert len(result["buses"]) == 3
    assert max(result["km"]) <= RANGE_KM
    assert_every_trip_on_exactly_one_bus(result, trips)
    assert_no_bus_on_two_trips_at_once(result, trips)


def test_bus_km_counts_depot_runs_and_the_empty_run_between_two_terminals(recut_line):
    # Bus B is busy until 07:50 at terminal T. The only trip of bus A it can take leaves terminal U at 08:00.
    trips = [
        trip("A", 6, km=45.0),
        trip("A", 7, km=45.0),
        trip("A", 8, km=45.0, start="U", end="U", far={"T": 2.0}),
        trip("B", 6, km=5.0),
        trip("B", 7, km=5.0, far={"U": 2.0}),
    ]
    result = run(recut_line, trips, allow_extra_bus=False)
    assert_every_trip_on_exactly_one_bus(result, trips)
    receiver = next(k for k, bus in enumerate(result["buses"]) if 3 in bus)
    assert result["buses"][receiver] == [3, 4, 2]
    assert result["links"][receiver] == [0.0, 0.0, 2.0]
    # depot run out 1 + trips 5 + 5 + empty run from T to U 2 + trip 45 + depot run back 1
    assert result["km"][receiver] == pytest.approx(59.0)
    assert max(result["km"]) <= RANGE_KM


def test_a_long_wait_is_spent_at_the_depot_and_both_runs_are_counted(recut_line):
    # Bus B is busy until 08:50. The only trip of bus A it can take leaves at 15:00, after a wait of six hours.
    trips = [trip("A", hour, km=30.0) for hour in (6, 7, 8)] + [
        trip("A", 15, km=30.0, depot_km=3.0),
        trip("B", 6, km=5.0, depot_km=3.0),
        trip("B", 7, km=5.0, depot_km=3.0),
        trip("B", 8, km=5.0, depot_km=3.0),
    ]
    result = run(recut_line, trips, allow_extra_bus=False)
    assert_every_trip_on_exactly_one_bus(result, trips)
    receiver = next(k for k, bus in enumerate(result["buses"]) if 4 in bus)
    assert result["buses"][receiver] == [4, 5, 6, 3]
    # the wait is longer than the longest wait at a terminal: back to the depot 3 km and out again 3 km
    assert result["links"][receiver] == [0.0, 0.0, 0.0, 6.0]
    assert result["km"][receiver] == pytest.approx(3.0 + 15.0 + 6.0 + 30.0 + 3.0)
    assert max(result["km"]) <= RANGE_KM
