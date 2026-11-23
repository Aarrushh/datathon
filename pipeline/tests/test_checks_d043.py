"""Task T-025, decision D-043: the proofs start with the project's Python, and V-09 reads the re-cut
trips when that table exists."""

from __future__ import annotations

import sys

import pytest

from pipeline.checks import check as check_module
from pipeline.checks import run_proofs
from pipeline.checks.check import need_match
from pipeline.checks.check_duty_recut import TRIPS


@pytest.fixture(autouse=True)
def fresh_results():
    check_module.reset()
    yield
    check_module.reset()


def test_project_python_is_the_venv_when_there_is_one(tmp_path, monkeypatch):
    python = tmp_path / "pipeline" / ".venv" / "Scripts" / "python.exe"
    python.parent.mkdir(parents=True)
    python.write_bytes(b"x")
    monkeypatch.setattr(run_proofs, "ROOT", tmp_path)
    assert run_proofs.project_python() == str(python)


def test_project_python_falls_back_without_a_venv(tmp_path, monkeypatch):
    monkeypatch.setattr(run_proofs, "ROOT", tmp_path)
    assert run_proofs.project_python() == sys.executable


def test_duty_check_reads_the_recut_trips_first(tmp_path):
    for name in ("duty_trips.csv", "duty_trips_recut.csv"):
        (tmp_path / name).write_text(
            "duty_id,trip_id,km\nd1,t1,1.0\n", encoding="utf-8"
        )
    assert need_match(tmp_path, TRIPS, "trips").name == "duty_trips_recut.csv"


def test_duty_check_reads_the_timetable_duties_without_a_recut(tmp_path):
    (tmp_path / "duty_trips.csv").write_text(
        "duty_id,trip_id,km\nd1,t1,1.0\n", encoding="utf-8"
    )
    assert need_match(tmp_path, TRIPS, "trips").name == "duty_trips.csv"
