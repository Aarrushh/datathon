"""Tests of the sourced inputs of the depot works test (task T-017).

They read the saved raw copies and the saved evidence table. No case downloads or writes project data.
"""

import pandas as pd
import pytest

from pipeline.common.paths import project_root
from pipeline.evidence.depots import depots_works_inputs as inputs
from pipeline.settings import load_settings

TABLE = project_root() / inputs.OUT


def saved():
    return pd.read_csv(TABLE).set_index("item")


def test_a_spanish_figure_is_read_as_a_number():
    assert inputs.figure("776,8") == pytest.approx(776.8)
    assert inputs.figure("12.581.413,59") == pytest.approx(12581413.59)
    assert inputs.figure("118") == 118


def test_every_quote_is_in_its_saved_raw_copy_and_holds_its_figure():
    rows = inputs.press_rows(project_root())
    assert set(rows) == {item[0] for item in inputs.PRESS_VALUES}
    for row in rows.values():
        assert row["class"] == "V"
        assert row["value"] > 0
        assert (project_root() / row["raw_file"]).is_file()


def test_the_run_stops_when_a_quote_is_not_in_the_raw_copy(tmp_path, monkeypatch):
    folder = tmp_path / inputs.PRESS
    folder.mkdir(parents=True)
    for item in inputs.PRESS_VALUES:
        (folder / item[1]).write_text("another text", encoding="utf-8")
    with pytest.raises(SystemExit):
        inputs.press_rows(tmp_path)


def test_the_saved_table_has_a_tag_and_a_source_on_every_row():
    table = saved()
    assert list(pd.read_csv(TABLE).columns) == inputs.COLUMNS
    assert table.index.is_unique
    assert set(table["class"]) <= {"V", "D", "P", "A"}
    assert table.source_name.notna().all()


def test_the_derived_values_follow_from_the_sourced_rows():
    value = saved().value
    km = load_settings()["PUBLISHED"]["annual_km_2025"]
    assert value["bus_km_2025"] == pytest.approx(km)
    assert value["cost_per_bus_km_eur"] == pytest.approx(
        value["crtm_payment_2025_eur"] / km, abs=1e-4
    )
    shares = {
        depot: value[positions] / value[f"{depot}_buses_2021"]
        for depot, positions in (
            ("carabanchel", "carabanchel_phase3_positions"),
            ("sanchinarro", "sanchinarro_contract_positions"),
        )
    }
    for depot, share in shares.items():
        assert value[f"works_phase_share_{depot}"] == pytest.approx(share, abs=1e-4)
    assert value["works_places_lost_share"] == pytest.approx(
        max(shares.values()), abs=0.005
    )
