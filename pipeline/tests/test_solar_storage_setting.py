"""Tests of the solar storage efficiency as a named setting (task T-018, decision D-043, question Q-153).

They read the settings, NB2a_depots.ipynb as it is saved and the solar study tables it saves.
No case runs the notebook, downloads or writes project data.
"""

import json
import re

import pandas as pd

from pipeline.common.paths import project_root
from pipeline.settings import load_settings

ROOT = project_root()
NOTEBOOK = ROOT / "pipeline" / "analysis" / "notebooks" / "NB2a_depots.ipynb"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"
SOLAR_TABLES = ("solar_study.csv", "solar_study_monthly.csv")
# Lowest and highest battery efficiency that NB2a section 10.2 tests.
TESTED_LEVELS = (0.75, 0.95)
GAP = 1e-4


def code():
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    return "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")


def test_the_storage_efficiency_is_a_share_inside_its_tested_levels():
    eff = load_settings()["SOLAR_STORAGE_EFF"]
    assert isinstance(eff, float)
    assert TESTED_LEVELS[0] <= eff <= TESTED_LEVELS[1]


def test_nb2a_reads_the_storage_efficiency_from_the_settings():
    text = code()
    assert 'SOLAR_STORAGE_EFF = SETTINGS["SOLAR_STORAGE_EFF"]' in text
    assert not re.search(r"SOLAR_STORAGE_EFF\s*=\s*[0-9.]+", text)


def test_the_saved_tables_use_the_setting_and_keep_both_shares():
    eff = load_settings()["SOLAR_STORAGE_EFF"]
    for name in SOLAR_TABLES:
        t = pd.read_csv(HANDOFF / name)
        assert (t.storage_efficiency == eff).all(), name
        before = t.daytime_solar_energy_mwh / t.night_charging_need_mwh
        assert (t.share_covered_before_storage - before).abs().max() < GAP, name
        after = t.share_covered_before_storage * t.storage_efficiency
        assert (t.share_covered - after).abs().max() < GAP, name


def test_both_shares_have_an_evidence_tag_and_a_source():
    t = pd.read_csv(HANDOFF / "solar_study.csv")
    for value in ("share_covered", "share_covered_before_storage"):
        assert t[f"{value}_class"].isin(["V", "D", "P", "A"]).all(), value
        assert t[f"{value}_source"].astype(str).str.len().gt(0).all(), value
