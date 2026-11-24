"""Tests of the Colab hand-over package builder (task T-037, decisions D-032 to D-034).

They read the instruction files and the register only. No case builds the package or runs a
notebook.
"""

import re

from pipeline.run.colab_package import build_colab_package as pkg


def all_instructions():
    return {name: pkg.instructions(md) for name, md in pkg.NOTEBOOKS.items()}


def test_every_notebook_has_marked_instructions_with_no_placeholder_left():
    for name, text in all_instructions().items():
        assert pkg.first_line(text) == pkg.MARK, name
        assert "{{" not in text, name
        assert "### Rules everyone follows" in text, name


def test_every_wave_4_task_is_in_exactly_one_notebook():
    texts = all_instructions()
    for task in pkg.WAVE4_TASKS:
        homes = [
            n
            for n, t in texts.items()
            if re.search(rf"^### \d+\. Task {task}:", t, flags=re.M)
        ]
        assert len(homes) == 1, f"{task} is in {homes}"


def test_open_assumptions_table_lists_only_open_or_failing_rows_of_the_owner(
    tmp_path, monkeypatch
):
    register = tmp_path / "register"
    register.mkdir()
    (register / "assumptions_register.csv").write_text(
        "id,owner,source_file,variable,value_or_range,status\n"
        "AS-901,nb4-simulation,nb4-simulation.csv,an open value,1,open\n"
        "AS-902,nb4-simulation,nb4-simulation.csv,a failing value,2,tested-fails\n"
        "AS-903,nb4-simulation,nb4-simulation.csv,a closed value,3,tested-holds\n"
        "AS-904,nb1-lines,nb1-lines.csv,another owner's open value,4,open\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(pkg, "PIPELINE", tmp_path)
    table = pkg.open_assumptions_table(["nb4-simulation"])
    rows = [line for line in table.splitlines()[2:] if line.strip()]
    assert rows, "no open rows found for nb4-simulation"
    assert [r.split("|")[1].strip() for r in rows] == ["AS-901", "AS-902"]
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        assert len(cells) == 5, row
        assert cells[1] == "`nb4-simulation.csv`", row
        assert cells[4] in pkg.OPEN_STATUSES, row


def test_source_lines_round_trip():
    text = "first\nsecond\n\nlast"
    assert "".join(pkg.source_lines(text)) == text


def test_unresolved_inputs_reports_a_file_that_is_not_in_the_package(tmp_path):
    (tmp_path / "analysis" / "handoff").mkdir(parents=True)
    (tmp_path / "analysis" / "handoff" / "there.csv").write_text(
        "a\n", encoding="utf-8"
    )
    cells = [
        {
            "cell_type": "code",
            "source": ['a = load("there.csv")\n', 'b = load("gone.csv")\n'],
        },
        {"cell_type": "markdown", "source": ['"also_gone.csv"']},
    ]
    assert pkg.unresolved_inputs(cells, tmp_path) == ["gone.csv"]
