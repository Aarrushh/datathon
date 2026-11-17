"""Tests of check_notebook_outline (task T-033, decisions D-029 and D-031).

Each case plants five small notebooks in an empty folder and runs the check on them.
"""

import json

import pytest

from pipeline.checks import check_notebook_outline as outline

MARK = "## OWNER TO-DO OUTLINE (remove before submission)"
BODY = {
    "NB1_lines_fleet.ipynb": "Person 1",
    "NB2a_depots.ipynb": "### Depot part\nPerson 2",
    "NB2b_roadmap.ipynb": "### Roadmap part\nPerson 3",
    "NB3_benchmark.ipynb": "Person 4",
    "NB4_integration_sim.ipynb": "Not decided yet",
}


def markdown(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(True)}


def code(text):
    return {
        "cell_type": "code",
        "metadata": {},
        "source": text,
        "outputs": [],
        "execution_count": 1,
    }


@pytest.fixture
def notebooks(tmp_path, monkeypatch):
    """Five notebooks, each with the outline cell on top; returns a function that rewrites one."""
    monkeypatch.setattr(outline, "NOTEBOOKS", tmp_path)

    def write(name, cells):
        doc = {"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
        (tmp_path / name).write_text(json.dumps(doc), encoding="utf-8")

    for name, body in BODY.items():
        write(name, [markdown(f"{MARK}\n\n{body}"), markdown("# Title"), code("1 + 1")])
    write.folder = tmp_path
    return write


def run(monkeypatch, capsys, *flags):
    monkeypatch.setattr("sys.argv", ["check_notebook_outline.py", *flags])
    return outline.main(), capsys.readouterr().out


def test_passes_when_every_notebook_starts_with_the_outline(
    notebooks, monkeypatch, capsys
):
    code_, out = run(monkeypatch, capsys)
    assert code_ == 0
    assert "FAIL" not in out


@pytest.mark.parametrize("name", list(BODY))
def test_fails_when_one_notebook_lacks_the_outline(
    notebooks, monkeypatch, capsys, name
):
    notebooks(name, [markdown("# Title"), code("1 + 1")])
    code_, out = run(monkeypatch, capsys)
    assert code_ == 1
    assert f"FAIL  {name} starts with the outline cell" in out


def test_fails_when_the_outline_is_not_the_first_cell(notebooks, monkeypatch, capsys):
    notebooks(
        "NB1_lines_fleet.ipynb", [markdown("# Title"), markdown(f"{MARK}\n\nPerson 1")]
    )
    code_, out = run(monkeypatch, capsys)
    assert code_ == 1
    assert "FAIL  NB1_lines_fleet.ipynb starts with the outline cell" in out


def test_fails_when_the_outline_line_is_in_a_code_cell(notebooks, monkeypatch, capsys):
    notebooks("NB3_benchmark.ipynb", [code(f"{MARK}\n"), markdown("# Title")])
    code_, _ = run(monkeypatch, capsys)
    assert code_ == 1


def test_fails_when_the_outline_is_there_twice(notebooks, monkeypatch, capsys):
    cell = markdown(f"{MARK}\n\nPerson 1")
    notebooks("NB1_lines_fleet.ipynb", [cell, cell, markdown("# Title")])
    code_, out = run(monkeypatch, capsys)
    assert code_ == 1
    assert "FAIL  NB1_lines_fleet.ipynb has the outline once" in out


def test_fails_when_nb2b_lacks_the_roadmap_part(notebooks, monkeypatch, capsys):
    notebooks("NB2b_roadmap.ipynb", [markdown(f"{MARK}\n\n### Depot part\nPerson 2")])
    code_, out = run(monkeypatch, capsys)
    assert code_ == 1
    assert "FAIL  NB2b_roadmap.ipynb outline holds '### Roadmap part'" in out


def test_fails_when_nb2a_lacks_the_depot_part(notebooks, monkeypatch, capsys):
    notebooks("NB2a_depots.ipynb", [markdown(f"{MARK}\n\n### Roadmap part\nPerson 3")])
    code_, out = run(monkeypatch, capsys)
    assert code_ == 1
    assert "FAIL  NB2a_depots.ipynb outline holds '### Depot part'" in out


def test_the_old_single_nb2_is_not_checked(notebooks, monkeypatch, capsys):
    _, out = run(monkeypatch, capsys)
    assert "NB2_depots_roadmap.ipynb" not in out
    assert len(outline.EXPECTED) == 5


def test_fails_when_nb4_names_an_owner(notebooks, monkeypatch, capsys):
    notebooks("NB4_integration_sim.ipynb", [markdown(f"{MARK}\n\nPerson 5")])
    code_, _ = run(monkeypatch, capsys)
    assert code_ == 1


@pytest.mark.parametrize("flags", [(), ("--absent",)])
def test_a_missing_notebook_fails_in_both_modes(notebooks, monkeypatch, capsys, flags):
    (notebooks.folder / "NB4_integration_sim.ipynb").unlink()
    code_, out = run(monkeypatch, capsys, *flags)
    assert code_ == 1
    assert "FAIL  NB4_integration_sim.ipynb can be read" in out


def test_absent_mode_fails_while_the_outline_is_still_there(
    notebooks, monkeypatch, capsys
):
    code_, out = run(monkeypatch, capsys, "--absent")
    assert code_ == 1
    assert out.count("FAIL") == 5


def test_absent_mode_fails_when_one_notebook_keeps_the_outline_lower_down(
    notebooks, monkeypatch, capsys
):
    for name in BODY:
        notebooks(name, [markdown("# Title"), code("1 + 1")])
    notebooks(
        "NB3_benchmark.ipynb", [markdown("# Title"), markdown(f"{MARK}\n\nPerson 4")]
    )
    code_, out = run(monkeypatch, capsys, "--absent")
    assert code_ == 1
    assert "FAIL  NB3_benchmark.ipynb has no outline cell" in out


def test_absent_mode_passes_when_no_notebook_has_the_outline(
    notebooks, monkeypatch, capsys
):
    for name in BODY:
        notebooks(name, [markdown("# Title"), code("1 + 1")])
    code_, out = run(monkeypatch, capsys, "--absent")
    assert code_ == 0
    assert "FAIL" not in out


def test_the_check_changes_nothing(notebooks, monkeypatch, capsys):
    before = {p.name: p.read_bytes() for p in notebooks.folder.iterdir()}
    run(monkeypatch, capsys)
    run(monkeypatch, capsys, "--absent")
    assert {p.name: p.read_bytes() for p in notebooks.folder.iterdir()} == before
