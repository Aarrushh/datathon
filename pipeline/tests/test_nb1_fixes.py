"""Tests of the NB1 fixes and the lines assumptions (task T-016).

They read NB1_lines_fleet.ipynb as it is saved, the table of assumption tests it saves, and the two
assumptions files of the Lines topic. Nothing here runs the notebook or opens the internet.
"""

import ast
import csv
import json
import os
import re
from pathlib import Path

import pytest

from pipeline.settings import load_settings

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "pipeline" / "analysis" / "notebooks" / "NB1_lines_fleet.ipynb"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"
ASSUMPTIONS = ROOT / "pipeline" / "register" / "assumptions"
TOPIC_FILES = {"nb1-lines.csv": 10, "src-madrid.csv": 12}
OUTCOMES = {"holds", "fixed and retested", "bounded"}

# Rule R-01: the brief values and CO2 factors that may not be typed.
ALWAYS = re.compile(
    r"(?<![\w.])(1\.30|1\.85|615[_,]?000|800[_,]?000|2\.787|0\.1084)(?![\w.])"
)
RANGES = sorted({str(bus["range_km"]) for bus in load_settings()["BUS_TYPES"].values()})
RANGE = re.compile(r"(?<![\w.])(" + "|".join(RANGES) + r")(?![\w.])")
RANGE_CONTEXT = re.compile(r"range|km", re.I)
DOWNLOAD_MODULES = {"requests", "urllib", "httpx", "wget", "aiohttp", "gdown"}
SEARCH_NAMES = {"ROOT_VARIABLE", "DRIVE_MOUNT", "HOW_TO_NAME"}
SEARCH_FUNCTIONS = {"is_project", "search_drive"}


def cells():
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]


def sources(kind=None):
    return [
        "".join(cell["source"])
        for cell in cells()
        if kind is None or cell["cell_type"] == kind
    ]


def first_code_cell():
    return sources("code")[0]


def rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_no_brief_value_or_co2_factor_is_typed_in_the_notebook():
    typed = []
    for source in sources():  # the owner's to-do outline cell is gone (decision D-043)
        for line in source.splitlines():
            found = [m.group() for m in ALWAYS.finditer(line)]
            if RANGE_CONTEXT.search(line):
                found += [m.group() for m in RANGE.finditer(line)]
            if found:
                typed.append((found, line.strip()[:100]))
    assert typed == []


def test_the_notebook_imports_nothing_that_downloads():
    imported = set()
    for source in sources("code"):
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                imported |= {name.name.split(".")[0] for name in node.names}
            if isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
    assert imported & DOWNLOAD_MODULES == set()
    assert not any("download(" in source for source in sources("code"))


def test_a_missing_raw_copy_stops_the_run_instead_of_downloading(tmp_path):
    source = next(s for s in sources("code") if "def get_raw(" in s)
    function = next(
        node
        for node in ast.parse(source).body
        if isinstance(node, ast.FunctionDef) and node.name == "get_raw"
    )
    scope = {
        "RAW": tmp_path,
        "RAW_FILES": {"feed": ("feeds/feed.zip", "https://example.org/feed.zip")},
        "RAW_STATUS": {},
        "checksum_status": lambda rel: "not compared",
    }
    exec(compile(ast.Module(body=[function], type_ignores=[]), "NB1", "exec"), scope)
    with pytest.raises(FileNotFoundError) as stop:
        scope["get_raw"]("feed")
    assert "does not download" in str(stop.value)
    assert "feeds/feed.zip" in str(stop.value)
    (tmp_path / "feeds").mkdir()
    (tmp_path / "feeds" / "feed.zip").write_bytes(b"saved copy")
    assert scope["get_raw"]("feed") == tmp_path / "feeds" / "feed.zip"


def test_the_first_cell_names_no_personal_folder_and_imports_only_the_settings():
    source = first_code_cell()
    assert "MyDrive" not in source and "C:/Users" not in source
    assert "PIPELINE_PROJECT_ROOT" in source and "google.colab" in source
    imported = [
        node.module
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ImportFrom)
        and (node.module or "").startswith("pipeline")
    ]
    assert imported == ["pipeline.settings"]


def test_the_folder_search_finds_the_one_project_folder_on_a_drive(tmp_path):
    kept = []
    for node in ast.parse(first_code_cell()).body:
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
    exec(compile(ast.Module(body=kept, type_ignores=[]), "NB1", "exec"), scope)
    (tmp_path / "MyDrive" / "Photos").mkdir(parents=True)
    wanted = tmp_path / "MyDrive" / "Shared" / "bus project"
    (wanted / "pipeline" / "settings").mkdir(parents=True)
    assert scope["search_drive"](str(tmp_path)) == wanted
    (tmp_path / "MyDrive" / "copy" / "pipeline" / "settings").mkdir(parents=True)
    with pytest.raises(RuntimeError) as stop:
        scope["search_drive"](str(tmp_path))
    assert "More than one project folder" in str(stop.value)


def test_the_saved_settings_are_the_settings_of_load_settings():
    saved = json.loads((HANDOFF / "params.json").read_text(encoding="utf-8"))
    settings = json.loads(json.dumps(load_settings()))
    for name in (
        "BUS_TYPES",
        "CHARGER_KW",
        "CHARGE_HOURS",
        "CHARGE_WINDOW",
        "GRID_EFF",
        "SERVICE_DAYS_PER_YEAR",
        "ELEC_TCO2_PER_MWH",
        "CNG_KGCO2_PER_KG",
        "GTFS_DATE",
        "SUPPLY_DATE",
    ):
        assert saved[name] == settings[name], name
    assert saved["RESOLVED"]["ELEC_TCO2_PER_MWH"] == settings["ELEC_TCO2_PER_MWH"]
    assert saved["RESOLVED"]["CNG_KGCO2_PER_KG"] == settings["CNG_KGCO2_PER_KG"]


def test_every_listed_assumption_has_one_recorded_test_and_none_fails():
    tests = rows(HANDOFF / "nb1_assumption_tests.csv")
    names = [row["variable"] for row in tests]
    assert len(names) == len(set(names)) == sum(TOPIC_FILES.values())
    for file_name, count in TOPIC_FILES.items():
        in_file = {row["variable"] for row in rows(ASSUMPTIONS / file_name)}
        tested = [row for row in tests if row["assumptions_file"] == file_name]
        assert len(tested) == count
        assert {row["variable"] for row in tested} <= in_file
    for row in tests:
        assert row["outcome"] in OUTCOMES, row["variable"]
        assert row["test_kind"] in {"direct", "sensitivity"}
        assert (row["outcome"] == "bounded") == (row["test_kind"] == "sensitivity")
        assert row["test"] and row["result"] and row["data_used"]
        assert row["tested_in"].startswith("NB1 section")
        assert row["evidence_tag"] in {"V", "D", "P", "A"}


def test_the_assumptions_files_record_each_test_and_leave_nothing_open():
    tests = {row["variable"]: row for row in rows(HANDOFF / "nb1_assumption_tests.csv")}
    for file_name in TOPIC_FILES:
        for row in rows(ASSUMPTIONS / file_name):
            assert not row["status"].lower().startswith("open"), row["variable"]
            assert row["class"] in {"V", "D", "P", "A"}, row["variable"]
            if row["variable"] in tests:
                test = tests[row["variable"]]
                assert row["status"].startswith(f"tested: {test['outcome']}")
                assert test["tested_in"] in row["status"]
                assert test["result"] in row["sensitivity_check"]


def test_a_researched_line_is_tagged_verified_only_on_official_evidence():
    core = {row["line_id"]: row for row in rows(HANDOFF / "lines_core.csv")}
    assert core["34"]["bus_type_evidence"].startswith("V:")
    assert core["27"]["bus_type_evidence"].startswith("P:")
    assert core["70"]["bus_type_evidence"].startswith("P:")
    assert "bus_type_proxy" in core["27"]["flags"]
