"""Tests for task T-022: the second-city run that NB3 saves, the recipe, and the script that reads the city's inputs."""

import ast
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


def code_cells_of(notebook):
    cells = json.loads((NOTEBOOKS / notebook).read_text(encoding="utf-8"))["cells"]
    return ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]


def typed_names():
    """Each name the recipe gives for a value typed in the notebooks, with the steps of its row."""
    table = recipe()
    rows = table[table.kind == "value typed in the notebook"]
    return {
        name.strip(): set(row.used_by_step.split(";"))
        for row in rows.itertuples()
        for name in row.input.split(",")
    }


def typed_in_full(node):
    """True when a value is written out in full: a literal, or list(range(...)) of numbers."""
    try:
        ast.literal_eval(node)
        return True
    except (ValueError, SyntaxError, TypeError):
        pass
    if (
        isinstance(node, ast.Call)
        and getattr(node.func, "id", "") == "list"
        and len(node.args) == 1
    ):
        node = node.args[0]
    return (
        isinstance(node, ast.Call)
        and getattr(node.func, "id", "") == "range"
        and all(isinstance(arg, ast.Constant) for arg in node.args)
    )


def names_of(target):
    """The names an assignment gives its value: x = ..., (x, y) = ..., table["x"] = ..."""
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, (ast.Tuple, ast.List)):
        return [name for element in target.elts for name in names_of(element)]
    if (
        isinstance(target, ast.Subscript)
        and isinstance(target.slice, ast.Constant)
        and isinstance(target.slice.value, str)
    ):
        return [target.slice.value]
    return []


def is_number(node):
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    )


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


def test_recipe_names_every_upper_case_value_typed_in_the_depot_and_cost_steps():
    named = typed_names()
    for notebook, step in STEP_OF.items():
        found = []
        for source in code_cells_of(notebook):
            for node in ast.parse(source).body:
                if isinstance(node, ast.Assign) and typed_in_full(node.value):
                    found += [
                        name
                        for target in node.targets
                        for name in names_of(target)
                        if name.isupper() and len(name) > 1
                    ]
        assert found, f"no upper-case typed value found in {notebook}"
        for name in sorted(set(found)):
            assert step in named.get(name, set()), (
                f"{notebook} types a value for {name}, which the recipe does not give to the {step} step"
            )


def test_recipe_names_every_number_typed_next_to_a_depot_name():
    named = typed_names()
    depots = list(
        pd.read_csv(PIPELINE / "evidence" / "tables" / "depots.csv")
        .depot_name.dropna()
        .unique()
    )
    assert depots
    hits = 0
    for notebook, step in STEP_OF.items():
        for source in code_cells_of(notebook):
            for node in ast.walk(ast.parse(source)):
                if not isinstance(node, ast.Assign):
                    continue
                inside = list(ast.walk(node.value))
                has_depot = any(
                    isinstance(n, ast.Constant)
                    and isinstance(n.value, str)
                    and any(depot in n.value for depot in depots)
                    for n in inside
                )
                if not (has_depot and any(is_number(n) for n in inside)):
                    continue
                hits += 1
                names = [name for target in node.targets for name in names_of(target)]
                assert names, f"{notebook}: {ast.unparse(node)[:80]}"
                for name in names:
                    assert step in named.get(name, set()), (
                        f"{notebook} types numbers by depot in {name}, which the recipe does not give to the {step} step"
                    )
    assert hits > 0


def test_recipe_typed_names_are_in_the_code_of_their_steps():
    named = typed_names()
    assert named
    notebook_of = {step: notebook for notebook, step in STEP_OF.items()}
    code = {step: code_of(notebook) for step, notebook in notebook_of.items()}
    for name, steps in named.items():
        assert steps <= set(code), f"{name}: steps {steps}"
        for step in steps:
            assert re.search(rf"\b{re.escape(name)}\b", code[step]), (
                f"the recipe names {name} for the {step} step, but {notebook_of[step]} has no such name"
            )


def test_recipe_names_the_values_the_review_found_missing():
    named = typed_names()
    expected = {
        "chargers": "depot",
        "connection_mw_low": "depot",
        "connection_mw_high": "depot",
        "connection_mw_announced_2030": "depot",
        "CAP_TOL": "depot",
        "committed": "cost",
        "need_after_2027": "cost",
        "rate_per_year_from_2028": "cost",
    }
    for name, step in expected.items():
        assert step in named.get(name, set()), name
    assert "cost" in named["CAP_TOL"]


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
