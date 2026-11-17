"""Tests of the project-folder search in NB2b's set-up cell (task T-038, decision D-036).

The search is taken from the first code cell of NB2b_roadmap.ipynb as it is saved, and run against a
temporary folder that stands in for the mounted Drive. Nothing here runs on Google Colab.
"""

import ast
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "pipeline" / "analysis" / "notebooks" / "NB2b_roadmap.ipynb"
BUILDER = ROOT / "pipeline" / "analysis" / "plan" / "nb2_roadmap_build.py"
SEARCH_NAMES = {"ROOT_VARIABLE", "DRIVE_MOUNT", "HOW_TO_NAME"}
SEARCH_FUNCTIONS = {"is_project", "search_drive"}


def setup_cell():
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    first = next(cell for cell in cells if cell["cell_type"] == "code")
    return "".join(first["source"])


def search_part(source):
    """The names and the two functions of the folder search, without the rest of the cell."""
    kept = []
    for node in ast.parse(source).body:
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
        compile(ast.Module(body=kept, type_ignores=[]), "NB2b set-up cell", "exec"),
        scope,
    )
    return scope


@pytest.fixture
def search():
    scope = search_part(setup_cell())
    assert SEARCH_NAMES | SEARCH_FUNCTIONS <= set(scope)
    return scope


def project(folder):
    (folder / "pipeline" / "settings").mkdir(parents=True)
    return folder


def test_finds_the_one_project_folder_on_the_drive(search, tmp_path):
    (tmp_path / "MyDrive" / "Photos").mkdir(parents=True)
    wanted = project(tmp_path / "MyDrive" / "Shared" / "bus project")
    assert search["search_drive"](str(tmp_path)) == wanted


def test_stops_with_a_clear_message_when_the_drive_holds_no_project(search, tmp_path):
    (tmp_path / "MyDrive" / "pipeline").mkdir(parents=True)
    with pytest.raises(RuntimeError) as stop:
        search["search_drive"](str(tmp_path))
    message = str(stop.value)
    assert "no folder under" in message and "pipeline/settings/" in message
    assert search["ROOT_VARIABLE"] in message


def test_stops_and_names_each_folder_when_the_drive_holds_more_than_one(
    search, tmp_path
):
    first = project(tmp_path / "MyDrive" / "copy A")
    second = project(tmp_path / "MyDrive" / "copy B")
    with pytest.raises(RuntimeError) as stop:
        search["search_drive"](str(tmp_path))
    message = str(stop.value)
    assert "More than one project folder" in message
    assert str(first) in message and str(second) in message
    assert search["ROOT_VARIABLE"] in message


def test_does_not_look_inside_a_project_or_a_hidden_folder(search, tmp_path):
    wanted = project(tmp_path / "MyDrive" / "bus project")
    project(wanted / "old copy")
    project(tmp_path / ".Trash" / "deleted copy")
    assert search["search_drive"](str(tmp_path)) == wanted


def test_the_cell_names_the_environment_variable_and_no_personal_drive_folder(search):
    assert search["ROOT_VARIABLE"] == "PIPELINE_PROJECT_ROOT"
    assert "MyDrive" not in setup_cell()


def test_the_cell_has_a_colab_branch_and_imports_only_the_settings():
    source = setup_cell()
    assert "google.colab" in source
    assert "pipeline.common" not in source
    imported = [
        node.module
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ImportFrom)
        and (node.module or "").startswith("pipeline")
    ]
    assert imported == ["pipeline.settings"]


def test_the_builder_holds_the_same_set_up_cell():
    assert setup_cell() in BUILDER.read_text(encoding="utf-8")
