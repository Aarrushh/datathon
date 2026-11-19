"""Tests of the sourced inputs of the solar exploration (task T-018).

They read the saved raw copies and the saved evidence tables. No case downloads or writes project data.
"""

import pandas as pd
import pytest

from pipeline.common.paths import project_root
from pipeline.evidence.depots import depots_solar_fetch as solar_fetch
from pipeline.evidence.depots import depots_solar_inputs as inputs
from pipeline.settings import load_settings

INPUTS = project_root() / inputs.OUT_INPUTS
YIELD = project_root() / inputs.OUT_YIELD


def saved():
    return pd.read_csv(INPUTS).set_index("item")


def test_a_spanish_figure_is_read_as_a_number():
    assert inputs.figure("924,6") == pytest.approx(924.6)
    assert inputs.figure("468.535,65") == pytest.approx(468535.65)
    assert inputs.figure("1.055") == 1055


def test_every_quote_is_in_its_saved_raw_copy_and_holds_its_figure():
    rows = inputs.press_rows(project_root())
    assert set(rows) == {item[0] for item in inputs.PRESS_VALUES}
    for row in rows.values():
        assert row["class"] == "V"
        assert row["value"] > 0
        assert (project_root() / row["raw_file"]).is_file()


def test_the_run_stops_when_a_quote_is_not_in_the_raw_copy(tmp_path):
    for item in inputs.PRESS_VALUES:
        path = tmp_path / inputs.DATA_RAW / item[1][0]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("another text", encoding="utf-8")
    with pytest.raises(SystemExit):
        inputs.press_rows(tmp_path)


def test_the_charging_window_hours_include_both_ends_and_cross_midnight():
    window = load_settings()["CHARGE_WINDOW"]
    hours = inputs.window_hours(window)
    start, end = (int(text.split(":")[0]) for text in window)
    assert {start, end, 0} <= hours
    assert 12 not in hours
    assert inputs.window_hours(["22:00", "01:00"]) == {22, 23, 0, 1}


def test_a_summer_month_and_a_winter_month_have_different_utc_offsets():
    assert inputs.utc_offsets(1) == {1}
    assert inputs.utc_offsets(7) == {2}
    assert inputs.utc_offsets(3) == {1, 2}


def test_sunlight_inside_the_window_is_found_when_there_is_some():
    profile = [
        {"month": 7, "time": f"{hour:02d}:00", "G(i)": 100.0 if hour == 4 else 0.0}
        for hour in range(24)
    ]
    profile[12]["G(i)"] = 300.0
    highest, share = inputs.window_irradiance(profile, 7, {23, 0, 1, 2, 3, 4, 5, 6})
    assert highest == 100.0
    assert share == pytest.approx(0.25)
    highest, share = inputs.window_irradiance(profile, 7, {23, 0, 1, 2})
    assert (highest, share) == (0.0, 0.0)


def test_a_raw_copy_is_saved_for_every_depot_and_question():
    depots = pd.read_csv(project_root() / "pipeline/evidence/tables/depots.csv")
    assert set(solar_fetch.DEPOTS) <= set(depots.depot_name)
    for depot in solar_fetch.DEPOTS:
        for name in solar_fetch.urls(40.0, -3.0):
            path = (
                project_root()
                / solar_fetch.RAW
                / f"{name}_{solar_fetch.slug(depot)}.json"
            )
            assert path.is_file(), path


def test_the_saved_inputs_have_a_tag_and_a_source_on_every_row():
    table = saved()
    assert list(pd.read_csv(INPUTS).columns) == inputs.COLUMNS
    assert table.index.is_unique
    assert set(table["class"]) <= {"V", "D", "P", "A"}
    assert table.source_name.notna().all()


def test_the_derived_values_follow_from_the_sourced_rows():
    value = saved().value
    kwp = value["carabanchel_pv_panels"] * value["carabanchel_pv_panel_wp"] / 1000
    assert value["carabanchel_pv_kwp"] == pytest.approx(kwp, abs=0.01)
    assert value["carabanchel_pv_yield_kwh_per_kwp"] == pytest.approx(
        value["carabanchel_pv_energy_mwh_year"] * 1000 / kwp, abs=0.1
    )
    assert value["canopy_kwp_per_place"] == pytest.approx(
        kwp / value["carabanchel_pv_station_positions"], abs=1e-3
    )
    assert value["canopy_kwp_per_place_la_elipa"] == pytest.approx(
        value["la_elipa_pv_kwp"] / value["la_elipa_capacity_buses"], abs=1e-3
    )
    assert value["canopy_m2_per_kwp"] == pytest.approx(
        value["malaga_pv_area_m2"] / value["malaga_pv_kwp"], abs=1e-3
    )


def test_the_saved_yield_table_has_every_depot_and_month_with_its_source():
    table = pd.read_csv(YIELD)
    assert list(table.columns) == inputs.YIELD_COLUMNS
    assert len(table) == len(solar_fetch.DEPOTS) * 12
    assert not table.duplicated(["depot_name", "month"]).any()
    assert set(table.depot_name) == set(solar_fetch.DEPOTS)
    assert set(table["class"]) <= {"V", "D", "P", "A"}
    assert table.source_url.str.startswith(solar_fetch.API).all()
    assert (table.flat_kwh_per_kwp_day > 0).all()
    assert table.irradiance_share_in_charging_window.between(0, 1).all()
    for _, rows in table.groupby("depot_name"):
        assert rows.flat_kwh_per_kwp_month.sum() == pytest.approx(
            rows.flat_kwh_per_kwp_year.iloc[0], rel=0.001
        )
