"""Tests of quick mode (decisions D-010 and D-023): which proofs run for which changed files.

Each case plants a small plan and a small git repository in an empty project folder.
"""

import subprocess

import pytest

from pipeline.checks import run_proofs

VERIFICATION = """# Verification

## Proofs
| ID | Covers | Proof type | What it proves | Command | Automated |
|---|---|---|---|---|---|
| V-01 | F-01 | unit-test | Helpers work | `python pipeline/checks/a.py` | yes |
| V-02 | F-02, SC-01 | smoke-run | Analysis runs | `python pipeline/checks/b.py` | yes |
| V-03 | F-03 | data-contract | The page shows the files | `python pipeline/checks/c.py` | yes |
| V-04 | F-03 | manual | A person reads the page | - | no |

## Verify command
| Step | Stage | Command |
|---|---|---|
| 1 | format | skip: not used here |
"""

ARCHITECTURE = """# Architecture

## Layers
| ID | Layer | Folder | Owns | Must never |
|---|---|---|---|---|
| L-01 | Settings | `pipeline/settings/` | The settings | Calculate |
| L-02 | Shared helpers | `pipeline/common/` | The helpers | Hold analysis |
| L-04 | Analysis | `pipeline/analysis/` | The notebooks | Download |
| L-07 | Deliverables | `pipeline/deliverables/` | The page | Calculate |

## Feature homes
| Feature | Layers |
|---|---|
| F-01 | L-02 |
| F-02 | L-01, L-02, L-04 |
| F-03 | L-07 |
"""


def git(root, *args):
    command = [
        "git",
        "-c",
        "user.name=Tester",
        "-c",
        "user.email=tester@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "core.hooksPath=no-hooks",
        *args,
    ]
    subprocess.run(command, cwd=root, check=True, capture_output=True)


@pytest.fixture
def project(tmp_path, monkeypatch):
    """An empty project with the small plan, committed on the planning branch, and a lane branch."""
    monkeypatch.setattr(run_proofs, "ROOT", tmp_path)

    def write(rel, text="x = 1\n"):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(message):
        git(tmp_path, "add", "-A")
        git(tmp_path, "commit", "-m", message)

    write("groundwork/verification.md", VERIFICATION)
    write("groundwork/architecture.md", ARCHITECTURE)
    write("groundwork/env.json", '{"planning_branch": "main"}\n')
    write("pipeline/common/text.py")
    write("pipeline/analysis/lines.py")
    write("pipeline/deliverables/page.py")
    write("pipeline/scripts/old.py")
    git(tmp_path, "init", "-b", "main")
    commit("the plan")
    git(tmp_path, "checkout", "-b", "gw/LN-1")
    write.commit = commit
    return write


def test_a_changed_layer_selects_only_the_proofs_whose_features_pass_through_it(
    project,
):
    assert run_proofs.select(["pipeline/deliverables/page.py"])[0] == {"V-03"}
    assert run_proofs.select(["pipeline/analysis/lines.py"])[0] == {"V-02"}


def test_a_shared_layer_selects_every_proof_that_passes_through_it(project):
    selected, layers, unknown = run_proofs.select(["pipeline/common/text.py"])
    assert (selected, layers, unknown) == ({"V-01", "V-02"}, ["L-02"], [])


def test_a_changed_file_in_no_layer_folder_selects_every_proof(project):
    selected, _, unknown = run_proofs.select(
        ["pipeline/deliverables/page.py", "pipeline/scripts/old.py"]
    )
    assert selected == {"V-01", "V-02", "V-03"}
    assert unknown == ["pipeline/scripts/old.py"]


def test_no_change_selects_no_proof_and_a_manual_proof_is_never_selected(project):
    assert run_proofs.select([])[0] == set()
    assert "V-04" not in run_proofs.select(["pipeline/deliverables/page.py"])[0]


def test_without_an_evidence_commit_changed_is_measured_against_the_planning_branch(
    project,
):
    project("pipeline/analysis/lines.py", "x = 2\n")
    project.commit("T-001: change the lines")
    project("pipeline/deliverables/new_page.py")
    commit, what = run_proofs.changed_since()
    assert "planning branch 'main'" in what
    assert run_proofs.changed_files(commit) == [
        "pipeline/analysis/lines.py",
        "pipeline/deliverables/new_page.py",
    ]


def test_changed_is_measured_from_the_newest_evidence_commit_committed_or_not(
    project,
):
    project("pipeline/analysis/lines.py", "x = 2\n")
    project.commit("T-001: change the lines")
    project("groundwork/evidence/T-001.md", "pass\n")
    project.commit("evidence: T-001")
    project("pipeline/deliverables/page.py", "x = 3\n")
    project.commit("T-002: change the page")
    project("pipeline/common/text.py", "x = 4\n")
    commit, what = run_proofs.changed_since()
    assert "evidence: T-001" in what
    assert run_proofs.changed_files(commit) == [
        "pipeline/common/text.py",
        "pipeline/deliverables/page.py",
    ]


def test_quick_mode_runs_only_the_selected_proofs(project, monkeypatch, capsys):
    project("pipeline/checks/a.py", "print('a ran')\n")
    project("pipeline/checks/b.py", "print('b ran')\n")
    project("pipeline/checks/c.py", "raise SystemExit(1)\n")
    project("groundwork/evidence/T-001.md", "pass\n")
    project.commit("evidence: T-001")
    project("pipeline/common/text.py", "x = 4\n")
    monkeypatch.setattr("sys.argv", ["run_proofs.py", "--quick"])
    assert run_proofs.main() == 0
    out = capsys.readouterr().out
    assert "PASS  V-01" in out and "PASS  V-02" in out and "V-03" not in out


def test_the_full_run_still_runs_every_proof(project, monkeypatch, capsys):
    project("pipeline/checks/a.py", "print('a ran')\n")
    project("pipeline/checks/b.py", "print('b ran')\n")
    project("pipeline/checks/c.py", "raise SystemExit(1)\n")
    monkeypatch.setattr("sys.argv", ["run_proofs.py"])
    assert run_proofs.main() == 1
    assert "FAIL  V-03" in capsys.readouterr().out


def test_when_git_cannot_say_what_changed_every_proof_runs(project, monkeypatch):
    monkeypatch.setattr(run_proofs, "git", lambda *args: None)
    assert run_proofs.quick_selection() is None
