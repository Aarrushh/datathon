"""Tests of fetch and project_root. No test goes to the internet: the web client and curl are replaced."""

import csv
import hashlib
import sys
from pathlib import Path

import pytest

import pipeline.common
from pipeline.common import fetch, project_root

fetch_module = sys.modules["pipeline.common.fetch"]
paths_module = sys.modules["pipeline.common.paths"]

BODY = b"line_id,daily_km\n001,10.5\n"


class Reply:
    def __init__(self, status_code, content=b"", url="https://example.org/final.csv"):
        self.status_code = status_code
        self.content = content
        self.url = url
        self.headers = {"Content-Type": "text/csv"}


@pytest.fixture
def project(tmp_path, monkeypatch):
    """An empty project folder that the fetch log is written into."""
    monkeypatch.setattr(fetch_module, "project_root", lambda: tmp_path)
    return tmp_path


@pytest.fixture
def web(monkeypatch):
    """Replace the web client and curl. Returns the list of calls made and the replies to give."""
    state = {"calls": [], "python": Reply(200, BODY), "curl": None}

    def get(url, **options):
        state["calls"].append("python")
        if isinstance(state["python"], Exception):
            raise state["python"]
        return state["python"]

    def run(command, **options):
        state["calls"].append("curl")
        if state["curl"] is None:
            raise FileNotFoundError("curl")
        code, content = state["curl"]
        Path(command[command.index("-o") + 1]).write_bytes(content)

        class Done:
            stdout = "%d|text/csv|https://example.org/final.csv" % code

        return Done()

    monkeypatch.setattr(fetch_module.requests, "get", get)
    monkeypatch.setattr(fetch_module.subprocess, "run", run)
    return state


def log_rows(project):
    with open(
        project / "pipeline" / "evidence" / "data_raw" / "fetch_log.csv",
        newline="",
        encoding="utf-8",
    ) as handle:
        return list(csv.DictReader(handle))


def test_fetch_saves_the_raw_copy_and_logs_one_line_with_its_checksum(project, web):
    dest = project / "pipeline" / "evidence" / "data_raw" / "source" / "table.csv"
    row = fetch("https://example.org/table.csv", dest)
    assert dest.read_bytes() == BODY
    assert row["downloaded"] is True
    rows = log_rows(project)
    assert len(rows) == 1
    assert list(rows[0]) == [
        "accessed_utc",
        "url",
        "final_url",
        "http_status",
        "content_type",
        "bytes",
        "saved_as",
        "sha256",
    ]
    assert rows[0]["url"] == "https://example.org/table.csv"
    assert rows[0]["final_url"] == "https://example.org/final.csv"
    assert rows[0]["http_status"] == "200"
    assert rows[0]["bytes"] == str(len(BODY))
    assert rows[0]["saved_as"] == "pipeline/evidence/data_raw/source/table.csv"
    assert rows[0]["sha256"] == hashlib.sha256(BODY).hexdigest()
    assert rows[0]["accessed_utc"].endswith("Z")


def test_fetch_keeps_an_existing_raw_copy(project, web):
    dest = project / "table.csv"
    dest.write_bytes(b"older copy")
    row = fetch("https://example.org/table.csv", dest)
    assert dest.read_bytes() == b"older copy"
    assert row["downloaded"] is False
    assert row["sha256"] == hashlib.sha256(b"older copy").hexdigest()
    assert web["calls"] == []
    assert not (
        project / "pipeline" / "evidence" / "data_raw" / "fetch_log.csv"
    ).exists()


def test_fetch_replaces_an_existing_raw_copy_when_asked(project, web):
    dest = project / "table.csv"
    dest.write_bytes(b"older copy")
    fetch("https://example.org/table.csv", dest, replace=True)
    assert dest.read_bytes() == BODY
    assert len(log_rows(project)) == 1


def test_fetch_falls_back_to_curl_when_the_python_client_is_refused(project, web):
    web["python"] = Reply(403)
    web["curl"] = (200, BODY)
    dest = project / "table.csv"
    fetch("https://example.org/table.csv", dest)
    assert web["calls"] == ["python", "curl"]
    assert dest.read_bytes() == BODY
    assert log_rows(project)[0]["http_status"] == "200"


def test_a_failed_fetch_is_logged_and_stops_with_an_error(project, web):
    web["python"] = ConnectionError("no network")
    web["curl"] = (404, b"not found")
    dest = project / "table.csv"
    with pytest.raises(RuntimeError, match="could not download"):
        fetch("https://example.org/table.csv", dest)
    assert not dest.exists()
    rows = log_rows(project)
    assert len(rows) == 1
    assert rows[0]["http_status"] == "404"
    assert rows[0]["saved_as"] == "" and rows[0]["sha256"] == ""


def test_two_fetches_write_one_header_and_two_lines(project, web):
    fetch("https://example.org/a.csv", project / "a.csv")
    fetch("https://example.org/b.csv", project / "b.csv")
    assert [row["saved_as"] for row in log_rows(project)] == ["a.csv", "b.csv"]


def test_project_root_on_a_computer_is_the_folder_that_holds_pipeline():
    root = project_root()
    assert root == Path(pipeline.common.__file__).resolve().parents[2]
    assert (root / "pipeline" / "common").is_dir()


@pytest.fixture
def colab(tmp_path, monkeypatch):
    """Pretend to be on Google Colab with Drive mounted at a folder under tmp_path."""
    mount = tmp_path / "drive"
    mount.mkdir()
    monkeypatch.setattr(paths_module, "_on_colab", lambda: True)
    monkeypatch.setattr(paths_module, "DRIVE_MOUNT", str(mount))
    monkeypatch.delenv(paths_module.ROOT_VARIABLE, raising=False)
    return mount


def make_project(folder):
    (folder / "pipeline" / "settings").mkdir(parents=True)
    return folder


def test_project_root_on_colab_uses_the_environment_variable_first(
    colab, tmp_path, monkeypatch
):
    make_project(colab / "MyDrive" / "on_drive")
    named = make_project(tmp_path / "named")
    monkeypatch.setenv(paths_module.ROOT_VARIABLE, str(named))
    assert project_root() == named


def test_project_root_on_colab_rejects_a_named_folder_that_is_not_the_project(
    colab, tmp_path, monkeypatch
):
    monkeypatch.setenv(paths_module.ROOT_VARIABLE, str(tmp_path))
    with pytest.raises(RuntimeError, match=paths_module.ROOT_VARIABLE):
        project_root()


def test_project_root_on_colab_searches_the_mounted_drive(colab):
    found = make_project(colab / "Shareddrives" / "team" / "any_name")
    assert project_root() == found


def test_project_root_on_colab_stops_when_nothing_or_too_much_is_found(colab):
    with pytest.raises(RuntimeError, match="no folder"):
        project_root()
    make_project(colab / "MyDrive" / "one")
    make_project(colab / "MyDrive" / "two")
    with pytest.raises(RuntimeError, match="More than one"):
        project_root()


def test_project_root_on_colab_stops_when_drive_is_not_mounted(colab, monkeypatch):
    monkeypatch.setattr(paths_module, "DRIVE_MOUNT", str(colab / "not_mounted"))
    with pytest.raises(RuntimeError, match="not mounted"):
        project_root()
