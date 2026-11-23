"""Tests of the NB2a fixes and of the depots assumptions (task T-019).

They read NB2a_depots.ipynb as it is saved, the table of assumption tests it saves, and the two
assumptions files of the depots topic. No case runs the notebook, downloads or writes project data.
"""

import ast
import json
import os
import re
from pathlib import Path

import pandas as pd
import pytest

from pipeline.common.paths import project_root
from pipeline.settings import load_settings

ROOT = project_root()
NOTEBOOK = ROOT / "pipeline" / "analysis" / "notebooks" / "NB2a_depots.ipynb"
TESTS_TABLE = ROOT / "pipeline" / "analysis" / "handoff" / "depots_assumption_tests.csv"
ASSUMPTIONS = ROOT / "pipeline" / "register" / "assumptions"
TOPIC_FILES = ("nb2-depots", "research-depots")
CLOSED_WORDS = ("tested-holds", "team-decided")
OUTLINE_START = "## OWNER TO-DO OUTLINE"
SEARCH_NAMES = {"ROOT_VARIABLE", "DRIVE_MOUNT", "HOW_TO_NAME"}
SEARCH_FUNCTIONS = {"is_project", "search_drive"}


def cells():
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]


def source(cell):
    return "".join(cell["source"])


def setup_cell():
    return source(next(cell for cell in cells() if cell["cell_type"] == "code"))


def own_cells():
    """Every cell but the owner's to-do outline, which quotes the plan and is removed before submission."""
    return [cell for cell in cells() if not source(cell).startswith(OUTLINE_START)]


def typed_brief_values(text):
    """The brief values and CO2 factors of the settings that appear in the text as typed numbers (rule R-01)."""
    settings = load_settings()
    buses = settings["BUS_TYPES"].values()
    always = [f"{bus['kwh_per_km']:.2f}" for bus in buses]
    always += [
        f"{settings['CNG_KGCO2_PER_KG']}",
        f"{settings['ELEC_TCO2_PER_MWH']:.4f}",
    ]
    prices = [bus["price_eur"] for bus in buses]
    always += [
        form for price in prices for form in (str(price), f"{price:,}", f"{price:_}")
    ]
    ranges = [str(bus["range_km"]) for bus in buses]
    hits = []
    for line in text.splitlines():
        for value in always:
            if re.search(rf"(?<![\w.]){re.escape(value)}(?![\w.])", line):
                hits.append((value, line.strip()))
        if re.search(r"range|km", line, re.I):
            for value in ranges:
                if re.search(rf"(?<![\w.]){value}(?![\w.])", line):
                    hits.append((value, line.strip()))
    return hits


def assumptions(name):
    return pd.read_csv(ASSUMPTIONS / f"{name}.csv").fillna("")


@pytest.fixture
def search():
    kept = []
    for node in ast.parse(setup_cell()).body:
        is_name = isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id in SEARCH_NAMES
            for target in node.targets
        )
        is_function = (
            isinstance(node, ast.FunctionDef) and node.name in SEARCH_FUNCTIONS
        )
        if is_name or is_function:
            kept.append(node)
    scope = {"os": os, "Path": Path}
    exec(
        compile(ast.Module(body=kept, type_ignores=[]), "NB2a set-up cell", "exec"),
        scope,
    )
    assert SEARCH_NAMES | SEARCH_FUNCTIONS <= set(scope)
    return scope


def test_the_typed_value_search_finds_a_typed_brief_value():
    settings = load_settings()
    bus = next(iter(settings["BUS_TYPES"].values()))
    assert typed_brief_values(f"energy = km * {bus['kwh_per_km']:.2f}")
    assert typed_brief_values(f"the range is {bus['range_km']} km")
    assert not typed_brief_values('energy = km * KWH_PER_KM["Standard"]')


def test_no_cell_of_the_notebook_types_a_brief_value():
    hits = [hit for cell in own_cells() for hit in typed_brief_values(source(cell))]
    assert hits == []


def test_the_brief_values_are_read_from_the_settings():
    code = "\n".join(
        source(cell) for cell in own_cells() if cell["cell_type"] == "code"
    )
    assert "SETTINGS = load_settings()" in code
    for name in (
        "BUS_TYPES",
        "CHARGER_KW",
        "CHARGE_HOURS",
        "GRID_EFF",
        "CHARGE_WINDOW",
        "SERVICE_DAYS_PER_YEAR",
        "DEPOT_RUN_DETOUR",
    ):
        assert f'SETTINGS["{name}"]' in code, name


def test_the_set_up_cell_finds_the_one_project_folder_on_the_drive(search, tmp_path):
    (tmp_path / "MyDrive" / "Photos").mkdir(parents=True)
    wanted = tmp_path / "MyDrive" / "Shared" / "bus project"
    (wanted / "pipeline" / "settings").mkdir(parents=True)
    assert search["search_drive"](str(tmp_path)) == wanted


def test_the_set_up_cell_stops_with_a_clear_message_without_a_project(search, tmp_path):
    (tmp_path / "MyDrive" / "pipeline").mkdir(parents=True)
    with pytest.raises(RuntimeError) as stop:
        search["search_drive"](str(tmp_path))
    assert "pipeline/settings/" in str(stop.value)
    assert search["ROOT_VARIABLE"] in str(stop.value)


def test_the_set_up_cell_types_no_personal_folder_and_imports_only_the_settings():
    text = setup_cell()
    assert "MyDrive" not in text and "google.colab" in text
    imported = [
        node.module
        for node in ast.walk(ast.parse(text))
        if isinstance(node, ast.ImportFrom)
        and (node.module or "").startswith("pipeline")
    ]
    assert imported == ["pipeline.settings"]


def test_the_owner_outline_cell_is_gone():
    """Decision D-043: the owner to-do outline cell is removed from the five notebooks."""
    assert not any(source(cell).startswith(OUTLINE_START) for cell in cells())


def test_the_notebook_ran_to_the_end_with_no_error():
    code_cells = [c for c in cells() if c["cell_type"] == "code" and source(c).strip()]
    assert all(cell["execution_count"] is not None for cell in code_cells)
    assert not any(
        output.get("output_type") == "error"
        for cell in code_cells
        for output in cell["outputs"]
    )


@pytest.mark.parametrize("name", TOPIC_FILES)
def test_no_depots_assumption_is_open_or_failing(name):
    table = assumptions(name)
    word = table.status.str.split(":").str[0]
    assert set(word) <= set(CLOSED_WORDS), table.variable[
        ~word.isin(CLOSED_WORDS)
    ].tolist()
    assert table.variable.is_unique


@pytest.mark.parametrize("name", TOPIC_FILES)
def test_every_tested_assumption_names_what_tested_it(name):
    table = assumptions(name)
    tested = table[table.status.str.startswith("tested-holds")]
    named = tested.status.str.contains(
        r"NB2a section \d|stage check|pipeline/tests/test_\w+\.py"
    )
    assert named.all(), tested.variable[~named].tolist()


def test_every_test_of_the_notebook_is_in_its_assumptions_file():
    tests = pd.read_csv(TESTS_TABLE).fillna("")
    assert set(tests.assumptions_file) <= set(TOPIC_FILES)
    assert not tests.duplicated(["assumptions_file", "variable"]).any()
    for row in tests[tests.verdict == "tested-holds"].itertuples():
        table = assumptions(row.assumptions_file).set_index("variable")
        assert row.variable in table.index, row.variable
        status = table.status[row.variable]
        assert status.startswith("tested-holds")
        assert f"NB2a section {row.notebook_section}" in status
        assert row.result in status


def test_a_failed_assumption_is_replaced_by_one_that_holds():
    tests = pd.read_csv(TESTS_TABLE).fillna("")
    holding = set(tests.variable[tests.verdict == "tested-holds"])
    failed = tests[tests.verdict != "tested-holds"]
    assert set(failed.verdict) <= {"tested-fails"}
    for row in failed.itertuples():
        assert row.replaced_by in holding, row.variable
        table = assumptions(row.assumptions_file)
        assert row.variable not in set(table.variable)
        assert row.replaced_by in set(table.variable)
