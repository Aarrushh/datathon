"""The cost of the 2032 path (task T-043, decision D-057)."""

import pytest

from pipeline.analysis.plan import path_2032 as p


@pytest.fixture(scope="module")
def path():
    return p.path_by_year()


def test_the_ledger_gives_s0_before_anything_else():
    p.prove()  # stops the run when S0 is not reproduced


def test_the_path_never_adds_more_than_emts_best_year(path):
    assert path["ze_added"].max() <= p.BEST_RATE


def test_the_last_gas_bus_leaves_in_the_year_of_the_delivery_test(path):
    years = p.ast.literal_eval(p.delivery["value_tested"])
    assert int(path.loc[path["n_cng"] == 0, "year"].iloc[0]) == years[p.BEST_RATE]


def test_the_five_parts_add_up_to_the_capex_of_each_year(path):
    parts = path[
        ["bus_meur", "charger_meur", "works_meur", "grid_meur", "committed_meur"]
    ].sum(axis=1)  # the committed works are inside capex (D-072)
    assert (parts - path["capex_meur"]).abs().max() < 1e-9


def test_depot_costs_total_the_same_as_in_s1(path):
    for part, column in (
        ("charger_eur", "charger_meur"),
        ("works_eur", "works_meur"),
        ("grid_eur", "grid_meur"),
        ("committed_eur", "committed_meur"),
    ):
        s1 = sum(getattr(p.LEDGER[1, y], part) for y in p.YEARS) / 1e6
        assert path[column].sum() == pytest.approx(s1, abs=1e-6)


def test_the_path_ends_with_the_co2_of_a_fleet_with_no_gas_bus(path):
    assert path["co2_t"].iloc[-1] == pytest.approx(p.F4[1, p.YEARS[-1]].co2_t, abs=1)


def test_the_summary_puts_the_path_between_s0_and_s1(path):
    s0, ours, s1 = p.summary(path).to_dict("records")
    assert s0["co2_avoided_t"] < ours["co2_avoided_t"] < s1["co2_avoided_t"]
    assert (
        s1["first_year_100_pct"] < ours["first_year_100_pct"] < s0["first_year_100_pct"]
    )
    assert ours["highest_year_meur"] < s1["highest_year_meur"]
    assert s1["capex_meur"] == pytest.approx(
        sum(p.LEDGER[1, y].capex_meur for y in p.YEARS)
    )
