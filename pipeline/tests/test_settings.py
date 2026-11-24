"""Tests of load_settings: the one set of settings, the same for every caller."""

from pipeline.settings import load_settings

NAMES = {
    "CITY",
    "OPERATOR",
    "GTFS_DATE",
    "SUPPLY_DATE",
    "SUPPLY_DATE_RULE",
    "BASELINE_DATE",
    "HISTORY_YEARS",
    "RAW_FILES",
    "RESEARCH_FILES",
    "BUS_TYPES",
    "CHARGER_KW",
    "CHARGE_HOURS",
    "CHARGE_WINDOW",
    "GRID_EFF",
    "SERVICE_DAYS_PER_YEAR",
    "DEPOT_RUN_DETOUR",
    "SOLAR_STORAGE_EFF",
    "ELEC_TCO2_PER_MWH",
    "CNG_KGCO2_PER_KG",
    "CNG_FACTOR_ROW",
    "PUBLISHED",
    "MADRID_BBOX",
    "DIST_MISMATCH_PCT",
    "PEAK_GAP_PCT",
    "TEMPORARY_LINE_GROUPS",
    "EXCLUDE_NO_OFFICIAL_PEAK",
    "NO_SUPPLY_PEAK_PROXY",
    "ARTICULATED_RULE",
    "OPPORTUNITY_RULE",
}
BUS_VALUES = {
    "bus_type",
    "name",
    "kwh_per_km",
    "range_km",
    "price_eur",
    "cng_kg_per_km",
}


def test_settings_hold_exactly_the_agreed_names():
    assert set(load_settings()) == NAMES


def test_calculated_totals_are_not_settings():
    settings = load_settings()
    assert "RESOLVED" not in settings
    for total in ("n_lines", "daily_km_total", "fleet_baseline_total", "ze_baseline"):
        assert total not in settings


def test_both_bus_types_have_every_brief_value():
    bus_types = load_settings()["BUS_TYPES"]
    assert {bus["bus_type"] for bus in bus_types.values()} == {
        "Standard",
        "Articulated",
    }
    for bus in bus_types.values():
        assert set(bus) == BUS_VALUES
        assert all(bus[name] > 0 for name in BUS_VALUES - {"bus_type", "name"})


def test_the_depot_run_detour_is_a_number_inside_its_tested_range():
    detour = load_settings()["DEPOT_RUN_DETOUR"]
    assert isinstance(detour, float)
    assert 1.2 <= detour <= 1.4


def test_both_co2_factors_are_numbers():
    settings = load_settings()
    assert (
        isinstance(settings["ELEC_TCO2_PER_MWH"], float)
        and settings["ELEC_TCO2_PER_MWH"] > 0
    )
    assert (
        isinstance(settings["CNG_KGCO2_PER_KG"], float)
        and settings["CNG_KGCO2_PER_KG"] > 0
    )


def test_every_raw_file_has_a_saved_copy_and_a_public_address():
    for saved_copy, address in load_settings()["RAW_FILES"].values():
        assert saved_copy and address.startswith("https://")


def test_a_caller_cannot_change_the_settings_for_others():
    first = load_settings()
    first["CITY"] = "Elsewhere"
    first["BUS_TYPES"]["std12"]["price_eur"] = 0
    second = load_settings()
    assert second["CITY"] != "Elsewhere"
    assert second["BUS_TYPES"]["std12"]["price_eur"] > 0
