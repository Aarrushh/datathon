"""Tests for task T-022: the second-city run that NB3 saves, the recipe, and the script that reads the city's inputs."""

import importlib.util
import json
import re
from pathlib import Path

import pandas as pd

from pipeline.settings import load_settings

PIPELINE = Path(__file__).resolve().parents[1]
HANDOFF = PIPELINE / "analysis" / "handoff"
NOTEBOOKS = PIPELINE / "analysis" / "notebooks"
INPUTS_SCRIPT = PIPELINE / "evidence" / "peers" / "peers_second_city_inputs.py"
STEP_OF = {"NB2a_depots.ipynb": "depot", "NB2b_roadmap.ipynb": "cost"}
RECIPE_COLUMNS = [
    "input",
    "kind",
    "settings_key",
    "used_by_step",
    "city_must_supply",
    "what_it_is",
    "unit",
    "madrid_tag",
    "madrid_source",
]


def recipe():
    return pd.read_csv(HANDOFF / "recipe.csv", dtype=str, keep_default_na=False)


def code_of(notebook):
    cells = json.loads((NOTEBOOKS / notebook).read_text(encoding="utf-8"))["cells"]
    return "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")


def inputs_module():
    spec = importlib.util.spec_from_file_location(
        "peers_second_city_inputs", INPUTS_SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_recipe_has_its_columns_and_no_empty_cell():
    table = recipe()
    assert list(table.columns) == RECIPE_COLUMNS
    assert not table.input.duplicated().any()
    assert (table.drop(columns="settings_key") != "").all().all()
    assert set(table.city_must_supply) <= {"yes", "no"}
    assert set(table.madrid_tag) <= {"V", "D", "P", "A"}


def test_recipe_names_every_key_of_the_settings():
    table = recipe()
    listed = set(table.loc[table.kind == "setting", "settings_key"])
    assert listed == set(load_settings())


def test_recipe_names_every_setting_the_depot_and_cost_steps_read():
    table = recipe().set_index("settings_key")
    keys = set(load_settings())
    pattern = re.compile(
        r"""\b(?:P|SETTINGS|params)\[["'](\w+)["']\](?:\[["'](\w+)["']\])?"""
    )
    for notebook, step in STEP_OF.items():
        read = set()
        for first, second in pattern.findall(code_of(notebook)):
            read |= {first, second} & keys
        assert read, f"no settings key found in {notebook}"
        for key in sorted(read):
            assert step in table.loc[key, "used_by_step"].split(";"), (
                f"{notebook} reads the setting {key}, but the recipe does not give it to the {step} step"
            )


def test_recipe_names_every_evidence_table_the_depot_and_cost_steps_load():
    table = recipe().set_index("input")
    for notebook, step in STEP_OF.items():
        loaded = set(
            re.findall(r"""RESEARCH\s*/\s*["']([\w.\-]+)["']""", code_of(notebook))
        )
        assert loaded, f"no evidence table found in {notebook}"
        for name in sorted(loaded):
            row = "evidence/tables/" + name
            assert row in table.index, (
                f"{notebook} loads {name}, which the recipe does not name"
            )
            assert step in table.loc[row, "used_by_step"].split(";")
            assert table.loc[row, "city_must_supply"] == "yes"


def test_recipe_tables_exist_for_madrid():
    table = recipe()
    paths = table.loc[
        table.kind.isin(["evidence table", "table from the step before"]), "input"
    ]
    assert len(paths) > 0
    for path in paths:
        assert (PIPELINE / path).is_file(), path


def test_second_city_table_has_one_row_per_line_of_one_other_city():
    settings = load_settings()
    run = pd.read_csv(HANDOFF / "peer_run_night_charge.csv", dtype={"line": str})
    assert run.city.nunique() == 1
    city = run.city.iloc[0]
    assert city != settings["CITY"]
    lines = pd.read_csv(HANDOFF / "peer_run_lines.csv", dtype={"line": str})
    assert sorted(run.line) == sorted(lines.loc[lines.city == city, "line"])
    assert not run.line.duplicated().any()


def test_second_city_night_charge_test_follows_the_brief_rule():
    settings = load_settings()
    bus = {b["bus_type"]: b for b in settings["BUS_TYPES"].values()}
    run = pd.read_csv(HANDOFF / "peer_run_night_charge.csv", dtype={"line": str})
    assert set(run.bus_type) <= set(bus)
    range_km = run.bus_type.map(lambda t: bus[t]["range_km"])
    kwh = run.bus_type.map(lambda t: bus[t]["kwh_per_km"])
    assert (run.range_km == range_km).all()
    assert ((run.daily_km / run.peak_buses - run.km_per_bus_day).abs() < 0.001).all()
    assert ((run.km_per_bus_day * kwh - run.energy_kwh_bus_day).abs() < 0.01).all()
    assert (run.lasts_day_on_night_charge == (run.km_per_bus_day <= range_km)).all()
    assert ((run.charging_strategy == "Depot") == run.lasts_day_on_night_charge).all()
    assert set(run.charging_strategy) <= {"Depot", "Opportunity", "Not_feasible"}
    for name, values in bus.items():
        column = run["lasts_day_as_" + name.lower()]
        assert (column == (run.km_per_bus_day <= values["range_km"])).all()


def test_inputs_script_reads_the_first_column_of_the_bus_rows():
    module = inputs_module()
    text = "\n".join(
        [
            "Fleet of rolling stock in operation 2025 2024",
            "Tram",
            "Articulated trams with 4 bogies . . . 57 . . . 59",
            "Total . . . 409 . . . 410",
            "Bus",
            "Standard buses . . . 11 . . . 12",
            "Articulated buses . . . 3 . . . 9",
            "Articulated hybrid buses . . . 4 . . . 4",
            "Articulated electric buses . . . 5 . . . 2",
            "Total . . . 1,023 . . . 27",
            "Buildings",
        ]
    )
    block = module.bus_block(text)
    assert block[0] == "Bus" and block[-1].startswith("Total")
    assert [module.row_value(block, label) for label in module.ARTICULATED_ROWS] == [
        3,
        4,
        5,
    ]
    assert module.row_value(block, "Total") == 1023


def test_inputs_script_reads_the_lines_named_in_the_sentence():
    module = inputs_module()
    text = (
        "Tram news. Bus Six articulated electric buses have joined the STIB network. They are new. "
        "By the end of the year, they had run on lines 7, 8 and 19. Metro news."
    )
    quote, lines = module.articulated_lines(text)
    assert lines == ["7", "8", "19"]
    assert quote.endswith("on lines 7, 8 and 19.")


def test_inputs_table_matches_what_the_script_reads_from_the_saved_sources():
    module = inputs_module()
    table = pd.read_csv(module.OUT, dtype=str, keep_default_na=False)
    assert list(table.columns) == module.COLS
    assert set(table["class"]) <= {"V", "D", "P", "A"}
    block = module.bus_block(module.REPORT_TEXT.read_text(encoding="utf-8"))
    parts = [module.row_value(block, label) for label in module.ARTICULATED_ROWS]
    value = table.set_index("field").value
    assert int(value["articulated_fleet"]) == sum(parts)
    assert int(value["bus_fleet_total"]) == module.row_value(block, "Total")
    _quote, lines = module.articulated_lines(
        module.PAGE_TEXT.read_text(encoding="utf-8")
    )
    assert list(table.loc[table.field == "articulated_line", "value"]) == lines
