"""Tests of the slow proofs (decision D-028): a proof that runs rebuild_all is not run by default.

Each case plants a small plan in an empty project folder, with a stand-in for rebuild_all.
"""

import pytest

from pipeline.checks import run_proofs

VERIFICATION = """# Verification

## Proofs
| ID | Covers | Proof type | What it proves | Command | Automated |
|---|---|---|---|---|---|
| V-01 | F-01 | unit-test | Helpers work | `python pipeline/checks/a.py` | yes |
| V-02 | F-02 | smoke-run | The notebooks run | `python pipeline/run/rebuild_all.py --notebooks` | yes |
| V-03 | F-03 | smoke-run | Everything rebuilds | `python pipeline/run/rebuild_all.py` | yes |
"""


@pytest.fixture
def project(tmp_path, monkeypatch):
    """An empty project whose stand-in rebuild_all leaves a marker file when it runs."""
    monkeypatch.setattr(run_proofs, "ROOT", tmp_path)

    def write(rel, text):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    write("groundwork/verification.md", VERIFICATION)
    write("pipeline/checks/a.py", "print('a ran')\n")
    write(
        "pipeline/run/rebuild_all.py",
        "import sys\n"
        "from pathlib import Path\n"
        "Path(__file__).with_name('ran.txt').write_text('ran', encoding='utf-8')\n"
        "sys.exit(1 if '--notebooks' in sys.argv else 0)\n",
    )
    return tmp_path


def run(monkeypatch, capsys, *flags):
    monkeypatch.setattr("sys.argv", ["run_proofs.py", *flags])
    code = run_proofs.main()
    return code, capsys.readouterr().out


def test_only_a_command_that_runs_rebuild_all_is_slow():
    assert run_proofs.is_slow("python pipeline/run/rebuild_all.py")
    assert run_proofs.is_slow("python pipeline/run/rebuild_all.py --notebooks")
    assert not run_proofs.is_slow("python pipeline/checks/check_files.py")
    assert not run_proofs.is_slow("python pipeline/run/tool.py pytest pipeline/tests")


def test_by_default_a_slow_proof_is_listed_as_not_run_and_not_as_passed(
    project, monkeypatch, capsys
):
    code, out = run(monkeypatch, capsys)
    assert code == 0
    assert "PASS  V-01" in out
    assert "SLOW (not run)  V-02" in out and "SLOW (not run)  V-03" in out
    assert "PASS  V-02" not in out and "PASS  V-03" not in out
    assert "proofs run: 1 command(s)" in out
    assert "slow, not run: 2 (V-02, V-03)" in out
    assert not (project / "pipeline/run/ran.txt").exists()


def test_with_slow_the_slow_proofs_run_and_a_failing_one_fails_the_run(
    project, monkeypatch, capsys
):
    code, out = run(monkeypatch, capsys, "--slow")
    assert code == 1
    assert "FAIL  V-02" in out and "PASS  V-03" in out
    assert "SLOW (not run)" not in out
    assert "slow, not run: 0 (none)" in out
    assert (project / "pipeline/run/ran.txt").exists()


def test_require_all_implies_slow(project, monkeypatch, capsys):
    code, out = run(monkeypatch, capsys, "--require-all")
    assert code == 1
    assert "FAIL  V-02" in out and "PASS  V-03" in out
    assert "SLOW (not run)" not in out
