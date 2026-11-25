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


# ---- the edge cases (task T-045, decision D-064)


@pytest.fixture(scope="module")
def edge(table):
    return c.edge_cases(table)


def test_what_gas_buses_cost_and_the_extra_add_up_to_the_capex(edge):
    parts = value(edge, "renewal_anyway_meur", c.P32) + value(
        edge, "borrowed_extra_meur", c.P32
    )
    assert parts == pytest.approx(float(c.SUMMARY[c.P32].capex_meur))
    extra = edge[edge["item"] == "extra_meur"]["value"].sum()
    assert extra == pytest.approx(value(edge, "borrowed_extra_meur", c.P32))


def test_the_debt_stays_within_what_the_eib_lends_and_falls_after_its_peak(edge):
    peak = value(edge, "debt_peak_meur", c.P32)
    assert 0 < peak < value(edge, "eib_max_meur", c.P32)
    debts = edge[edge["item"] == "debt_meur"]
    assert debts["value"].max() == pytest.approx(peak)
    last = str(c.YEARS[-1])
    assert value(edge, "debt_meur", last) < peak
    assert value(edge, "city_meur_a_year", c.P32) > 0


def test_a_shorter_range_leaves_more_duties_short(edge):
    short = {
        path: value(edge, "duties_short", path)
        for path in ("hot day", "aged battery", "hot day, aged battery")
    }
    assert 0 < short["hot day"] <= short["hot day, aged battery"]
    assert short["aged battery"] <= short["hot day, aged battery"]
    assert short["hot day, aged battery"] < value(edge, "duties", c.ALL)


def test_spare_buses_help_after_a_night_without_grid():
    duties = c.read_table(c.HAND / "duties_recut.csv")
    none, _ = c.covered_without_charging(duties, 0)
    some, trips = c.covered_without_charging(duties, 50)
    assert none < some <= len(duties)
    assert trips <= int(duties["n_trips"].sum())


def test_gas_buses_soften_a_night_without_grid(edge):
    electric = value(edge, "trips_run_pct", "all electric")
    assert 0 < electric < 100
    first, last = str(c.YEARS[0]), str(c.YEARS[-1])
    assert value(edge, "trips_run_pct", first) > electric
    assert value(edge, "trips_run_pct", last) == pytest.approx(electric)


def test_the_last_depot_is_all_electric_when_the_last_gas_bus_leaves(edge):
    years = edge[edge["item"] == "all_electric_year"]["value"]
    assert len(years) == 5
    assert int(years.max()) == int(c.SUMMARY[c.P32].first_year_100_pct)
    assert list(years) == sorted(years)


def test_the_resale_is_small_and_never_raises_what_the_city_pays(edge):
    city = value(edge, "city_meur_a_year", c.P32)
    floor = value(edge, "city_meur_a_year_with_resale", "floor")
    ten = value(edge, "city_meur_a_year_with_resale", "ten times the floor")
    assert ten < floor < city
    assert value(edge, "resale_pct_of_capex", "ten times the floor") < 1
    income = value(edge, "gas_buses_leaving", c.P32) * value(
        edge, "resale_eur_per_bus", c.ALL
    )
    assert value(edge, "resale_meur", "floor") * 1e6 == pytest.approx(income)


@pytest.fixture(scope="module")
def fuller(table, edge):
    import pandas as pd

    return c.fuller_case(pd.concat([table, edge], ignore_index=True))


def test_the_co2_ledger_closes_on_the_reported_figure(fuller):
    for path in (c.S0, c.S1):
        gas = value(fuller, "gas_not_burnt_kt", path)
        power = value(fuller, "electricity_used_kt", path)
        assert gas - power == pytest.approx(
            value(fuller, "reported_avoided_kt", path), rel=0.01
        )
        assert 0 < power < gas


def test_the_net_figure_is_higher_so_a_tonne_costs_less(fuller):
    for path in (c.S0, c.P32, c.S1):
        reported = value(fuller, "reported_avoided_kt", path)
        low = value(fuller, "net_avoided_low_kt", path)
        high = value(fuller, "net_avoided_high_kt", path)
        assert reported < low < high
        assert (
            value(fuller, "eur_per_t_net_low", path)
            < value(fuller, "eur_per_t_net_high", path)
            < value(fuller, "eur_per_t_reported", path)
        )


def test_cleaner_air_is_worth_little_next_to_capex(fuller):
    for path in (c.S0, c.P32, c.S1):
        low = value(fuller, "air_value_low_meur", path)
        high = value(fuller, "air_value_high_meur", path)
        assert 0 < low < high
        assert value(fuller, "air_value_high_pct_of_capex", path) < 5
    assert value(fuller, "air_value_high_meur", c.S0) < value(
        fuller, "air_value_high_meur", c.S1
    )


def test_a_higher_rate_lowers_every_cost_and_favours_the_slow_path(fuller):
    keys = [f"cost_discounted_{round(100 * r)}pct_meur" for r in c.RATES]
    for path in (c.S0, c.P32, c.S1):
        costs = [value(fuller, k, path) for k in keys]
        assert costs == sorted(costs, reverse=True)
        assert costs[0] < value(fuller, "cost_decade_meur", path)
    gaps = [
        value(fuller, f"cost_above_s0_{round(100 * r)}pct_meur", c.S1) for r in c.RATES
    ]
    assert gaps == sorted(gaps)
