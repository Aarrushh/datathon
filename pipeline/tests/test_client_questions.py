"""What a client asks beyond capex (task T-044, decision D-063)."""

import pytest

from pipeline.analysis.plan import client_questions as c
from pipeline.common.paths import project_root
from pipeline.evidence.fleet import client_questions_inputs as inputs


@pytest.fixture(scope="module")
def table():
    return c.answers()


def value(table, item, path):
    rows = table[(table["item"] == item) & (table["path"] == path)]
    assert len(rows) == 1, (item, path)
    return float(rows["value"].iloc[0])


def test_every_input_is_read_from_a_saved_quote_and_carries_a_source():
    built = inputs.build(project_root())
    quoted = built[built["raw_file"] != ""]
    assert len(quoted) == len(inputs.VALUES)
    assert quoted["source_url"].str.startswith("http").all()
    assert set(built["class"]) <= {"V", "D", "P", "A"}


def test_no_answer_is_there_twice(table):
    assert not table.duplicated(["item", "path"]).any()


def test_the_2032_path_ends_like_the_scenarios_with_no_gas_bus():
    last = c.YEARS[-1]
    for column in c.COLUMNS:
        assert c.TABLES[c.P32].loc[last, column] == pytest.approx(
            c.TABLES[c.S1].loc[last, column]
        )


def test_the_2032_path_lies_between_todays_pace_and_2030(table):
    for item in ("running_saving_meur", "nox_avoided_t", "gas_chain_extra_avoided_kt"):
        low, mid, high = (value(table, item, p) for p in (c.S0, c.P32, c.S1))
        assert low < mid < high


def test_energy_and_maintenance_add_up_to_the_running_cost(table):
    for path in (c.S0, c.P32, c.S1, c.NOW):
        unit = "_year" if path == c.NOW else ""
        parts = value(table, f"energy_meur{unit}", path) + value(
            table, f"maintenance_meur{unit}", path
        )
        assert parts == pytest.approx(value(table, f"running_meur{unit}", path))


def test_capex_is_not_changed_by_the_saving(table):
    for path in (c.S0, c.P32, c.S1):
        capex = float(c.SUMMARY[path].capex_meur)
        assert value(table, "capex_less_saving_meur", path) + value(
            table, "running_saving_meur", path
        ) == pytest.approx(capex)


def test_the_modelled_gas_bill_is_near_what_emt_paid(table):
    modelled = value(table, "gas_bill_meur_year", c.NOW)
    paid = value(table, "emt_gas_bill_2024_meur", c.ALL)
    assert abs(modelled - paid) / paid < 0.25


def test_a_cleaner_grid_only_raises_the_co2_avoided(table):
    assert c.grid_factor(c.BASE_YEAR) == pytest.approx(c.ELEC_FACTOR)
    assert c.grid_factor(2035) == pytest.approx(c.grid_factor(2030))
    for path in (c.S0, c.P32, c.S1):
        assert value(table, "avoided_gain_pct", path) > 0
