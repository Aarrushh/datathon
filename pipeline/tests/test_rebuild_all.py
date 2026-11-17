"""Tests of the step choice of rebuild_all (decision D-030, rule R-15).

A notebook builder regenerates its notebook, so it runs only with --from-builders. The notebook
execute steps always run. No case runs a step: every case uses --list.
"""

from pipeline.run import rebuild_all

BUILDERS = [s for s in rebuild_all.STEPS if s[0] == "notebooks" and s[1] == "script"]
EXECUTES = [s for s in rebuild_all.STEPS if s[1] == "notebook"]
EVIDENCE = [s for s in rebuild_all.STEPS if s[0] == "evidence"]


def listing(monkeypatch, capsys, *flags):
    monkeypatch.setattr("sys.argv", ["rebuild_all.py", "--list", *flags])
    code = rebuild_all.main()
    lines = capsys.readouterr().out.splitlines()
    return code, lines


def line_of(lines, step):
    found = [line for line in lines if rebuild_all.describe(step[1], step[2]) in line]
    assert len(found) == 1, f"{step[2]} is listed {len(found)} times"
    return found[0]


def test_there_are_five_builders_and_five_notebooks():
    assert len(BUILDERS) == 5
    assert len(EXECUTES) == 5
    assert [s[2] for s in EXECUTES] == [
        "NB1_lines_fleet.ipynb",
        "NB2a_depots.ipynb",
        "NB2b_roadmap.ipynb",
        "NB3_benchmark.ipynb",
        "NB4_integration_sim.ipynb",
    ]


def test_nb2a_is_executed_before_nb2b_and_each_builder_before_its_notebook(
    monkeypatch, capsys
):
    _, lines = listing(monkeypatch, capsys, "--from-builders")
    order = [
        ("notebooks", "script", "pipeline/analysis/depots/nb2_depots_build.py"),
        ("notebooks", "notebook", "NB2a_depots.ipynb"),
        ("notebooks", "script", "pipeline/analysis/plan/nb2_roadmap_build.py"),
        ("notebooks", "notebook", "NB2b_roadmap.ipynb"),
    ]
    at = [lines.index(line_of(lines, step)) for step in order]
    assert at == sorted(at)
    assert at[-1] - at[0] == 3


def test_builders_are_skipped_by_default(monkeypatch, capsys):
    code, lines = listing(monkeypatch, capsys)
    assert code == 0
    for step in BUILDERS:
        line = line_of(lines, step)
        assert line.startswith("skipped")
        assert "runs only with --from-builders" in line
    for step in EVIDENCE:
        line = line_of(lines, step)
        assert line.startswith("skipped")
        assert "runs only with --with-evidence" in line
    assert lines[-1].endswith(
        f"{len(BUILDERS) + len(EVIDENCE)} skipped by default, none run"
    )


def test_notebook_execute_steps_stay_by_default(monkeypatch, capsys):
    _, lines = listing(monkeypatch, capsys)
    for step in EXECUTES:
        assert not line_of(lines, step).startswith("skipped")


def test_from_builders_runs_the_builders(monkeypatch, capsys):
    _, lines = listing(monkeypatch, capsys, "--from-builders")
    for step in BUILDERS + EXECUTES:
        assert not line_of(lines, step).startswith("skipped")
    for step in EVIDENCE:
        assert line_of(lines, step).startswith("skipped")


def test_builder_runs_before_its_notebook_with_from_builders(monkeypatch, capsys):
    _, lines = listing(monkeypatch, capsys, "--from-builders")
    at = {s: lines.index(line_of(lines, s)) for s in BUILDERS + EXECUTES}
    assert at[BUILDERS[0]] < at[EXECUTES[0]]
    assert at[BUILDERS[-1]] < at[EXECUTES[-1]]


def test_with_evidence_does_not_run_the_builders(monkeypatch, capsys):
    _, lines = listing(monkeypatch, capsys, "--with-evidence")
    for step in BUILDERS:
        assert line_of(lines, step).startswith("skipped")
    for step in EVIDENCE:
        assert not line_of(lines, step).startswith("skipped")


def test_notebooks_only_executes_unless_from_builders(monkeypatch, capsys):
    _, lines = listing(monkeypatch, capsys, "--notebooks")
    listed = [line for line in lines[:-1] if not line.startswith("skipped")]
    assert len(listed) == len(EXECUTES)
    for step in BUILDERS:
        assert line_of(lines, step).startswith("skipped")
    _, lines = listing(monkeypatch, capsys, "--notebooks", "--from-builders")
    listed = [line for line in lines[:-1] if not line.startswith("skipped")]
    assert len(listed) == len(BUILDERS) + len(EXECUTES)
