"""Tests of the NB4 day replay as it is saved in the notebook (task T-024).

The functions are taken from the code cells of NB4_integration_sim.ipynb, so the tests follow the
notebook. Each speed-up is compared with the loop it replaced, which is kept here as the reference:
the results must be equal to the last digit, because the replay must measure what it measured before.
"""

import ast
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.settings import load_settings

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "pipeline" / "analysis" / "notebooks" / "NB4_integration_sim.ipynb"
SETTINGS = load_settings()
BUS_TYPES = {v["bus_type"]: v for v in SETTINGS["BUS_TYPES"].values()}
DISTANCE_WORDS = re.compile("range|km", re.I)


def cells():
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]


def source(cell):
    return "".join(cell["source"])


def cell_defining(name):
    """The source of the one code cell that defines the function `name`."""
    found = [
        source(cell)
        for cell in cells()
        if cell["cell_type"] == "code" and f"def {name}(" in source(cell)
    ]
    assert len(found) == 1, f"{name} is defined in {len(found)} cells"
    return found[0]


def function_from(text, name, scope):
    """Define only the function `name` of a cell in `scope`, without running the rest of the cell."""
    wanted = [
        node
        for node in ast.parse(text).body
        if isinstance(node, ast.FunctionDef) and node.name == name
    ]
    exec(
        compile(ast.Module(body=wanted, type_ignores=[]), f"NB4 {name}", "exec"), scope
    )
    return scope[name]


@pytest.fixture(scope="module")
def replay_scope():
    """The names the charging functions use, made by running the two notebook cells that define them."""
    window_start, window_end = SETTINGS["CHARGE_WINDOW"]
    scope = {
        "np": np,
        "pd": pd,
        "BT": BUS_TYPES,
        "KWH_KM": {k: v["kwh_per_km"] for k, v in BUS_TYPES.items()},
        "RANGE_KM": {k: v["range_km"] for k, v in BUS_TYPES.items()},
        "CHARGER_KW": SETTINGS["CHARGER_KW"],
        "CHARGE_HOURS": SETTINGS["CHARGE_HOURS"],
        "EFF": SETTINGS["GRID_EFF"],
        "WINDOW_START": window_start,
        "WINDOW_END": window_end,
    }
    exec(compile(cell_defining("clock_sec"), "NB4 parameters cell", "exec"), scope)
    exec(compile(cell_defining("charge_depot"), "NB4 charging cell", "exec"), scope)
    return scope


def charge_depot_before(scope, arrive, need_grid, leave=None, dt=None):
    """charge_depot as it was before the speed-up: the flat rate is tried at every later step."""
    t0, tend, grid_end, charger_kw = (
        scope["T0"],
        scope["TEND"],
        scope["GRID_END"],
        scope["CHARGER_KW"],
    )
    dt = scope["DT"] if dt is None else dt
    nstep, nwin = (grid_end - t0) // dt, (tend - t0) // dt
    edges = t0 + dt * np.arange(nstep + 1)
    arrive = np.asarray(arrive, float)
    need = np.asarray(need_grid, float).copy()
    nb = len(need)
    un = np.zeros(nstep)
    man = np.zeros(nstep)
    if nb == 0:
        return un, man, need
    s = np.maximum(arrive, t0)
    e = s + need / charger_kw * 3600
    ov = np.clip(
        np.minimum(e[:, None], edges[None, 1:])
        - np.maximum(s[:, None], edges[None, :-1]),
        0,
        None,
    )
    un = charger_kw * ov.sum(axis=0) / dt
    avail = np.ceil((np.maximum(arrive, t0) - t0) / dt).astype(int)
    if leave is None:
        dl = np.full(nb, nwin)
    else:
        dl = np.clip(
            np.floor((np.asarray(leave, float) + 86400 - t0) / dt).astype(int), 0, nwin
        )
    h = dt / 3600
    for k in range(nwin):
        present = (avail <= k) & (dl > k) & (need > 1e-9)
        if not present.any():
            continue
        live = (dl > k) & (need > 1e-9)
        rate = max(
            (need[live].sum() if j == k else need[live & (avail >= j)].sum())
            / ((nwin - j) * h)
            for j in range(k, nwin)
        )
        if leave is not None:
            rate = max(
                [rate]
                + [
                    need[live & (dl <= j)].sum() / ((j - k) * h)
                    for j in range(k + 1, nwin)
                ]
            )
        cap = np.where(present, np.minimum(charger_kw, need / h), 0.0)
        must = np.where(
            present, np.clip((need - charger_kw * (dl - k - 1) * h) / h, 0, None), 0.0
        )
        must = np.minimum(must, cap)
        power = min(max(rate, must.sum()), cap.sum())
        x = must.copy()
        rest = power - x.sum()
        for _ in range(20):
            room = cap - x
            act = room > 1e-9
            if rest <= 1e-9 or not act.any():
                break
            w = np.where(act, need / np.maximum(dl - k, 1), 0.0)
            add = np.minimum(room, rest * w / w.sum())
            x += add
            rest -= add.sum()
        man[k] = x.sum()
        need = need - x * h
    return un, man, np.clip(need, 0, None)


def depot_night(scope, seed, buses):
    """Random buses of one depot: return time, grid energy needed, next pull-out."""
    rng = np.random.default_rng(seed)
    t0, tend = scope["T0"], scope["TEND"]
    arrive = rng.uniform(t0 - 3 * 3600, tend - 1, buses)
    need = rng.uniform(5, 520, buses)
    leave = rng.uniform(tend - 86400 - 3 * 3600, tend - 86400 + 2 * 3600, buses)
    return arrive, need, leave


@pytest.mark.parametrize("buses", [0, 1, 2, 9, 60, 250])
@pytest.mark.parametrize("step_minutes", [5, 15, 30])
@pytest.mark.parametrize("own_pullout", [False, True])
def test_charge_depot_gives_the_same_curves_as_before_the_speed_up(
    replay_scope, buses, step_minutes, own_pullout
):
    charge_depot = replay_scope["charge_depot"]
    for seed in range(4):
        arrive, need, leave = depot_night(replay_scope, seed, buses)
        kw = {"leave": leave if own_pullout else None, "dt": step_minutes * 60}
        now = charge_depot(arrive, need, **kw)
        before = charge_depot_before(replay_scope, arrive, need, **kw)
        for new, old in zip(now, before):
            assert np.array_equal(new, old)


def test_charge_depot_uses_the_main_step_when_none_is_given(replay_scope):
    arrive, need, _ = depot_night(replay_scope, 7, 40)
    plain = replay_scope["charge_depot"](arrive, need)
    named = replay_scope["charge_depot"](arrive, need, dt=replay_scope["DT"])
    for a, b in zip(plain, named):
        assert np.array_equal(a, b)


def test_charge_depot_delivers_all_the_energy_that_fits_the_window(replay_scope):
    t0, hours, kw = (
        replay_scope["T0"],
        replay_scope["CHARGE_HOURS"],
        replay_scope["CHARGER_KW"],
    )
    need = np.array([0.5, 0.25, 0.75]) * kw * hours
    un, man, left = replay_scope["charge_depot"]([t0 - 60, t0 - 30, t0 - 10], need)
    step_h = replay_scope["DT"] / 3600
    assert left.sum() == pytest.approx(0)
    assert man.sum() * step_h == pytest.approx(need.sum())
    assert un.sum() * step_h == pytest.approx(need.sum())
    assert man.max() == pytest.approx(need.sum() / hours)


def timeline_before(D, trips, sidx, dep_list):
    """The duty records as they were built before the speed-up: one search of the duty table per duty."""
    T = trips.sort_values(["duty_id", "dep_sec"]).copy()
    T = T.merge(D[["duty_id", "kwh_km", "usable_kwh", "pullout_km"]], on="duty_id")
    T["used"] = (T.groupby("duty_id").km.cumsum() + T.pullout_km) * T.kwh_km
    T["soc_end"] = (T.usable_kwh - T.used).round(1)
    recs = []
    for did, g in T.groupby("duty_id", sort=True):
        r = D.loc[D.duty_id == did].iloc[0]
        recs.append(
            {
                "id": did,
                "l": r.line_id,
                "d": dep_list.index(r.depot_name),
                "b": "A" if r.bus_type == "Articulated" else "S",
                "po": [int(r.leave_sec), int(r.start_sec)],
                "pi": [int(r.end_sec), int(r.arrive_sec)],
                "soc_end": round(float(r.min_soc_kwh), 1),
                "tr": [
                    [sidx.get(s, -1), int(a), int(b), float(c)]
                    for s, a, b, c in zip(g.shape_id, g.dep_sec, g.arr_sec, g.soc_end)
                ],
            }
        )
    return recs


def small_day():
    """Three duties on two depots, given out of order, with one trip whose shape is unknown."""
    D = pd.DataFrame(
        {
            "duty_id": ["B_2", "A_1", "B_1"],
            "line_id": ["7", "N3", "7"],
            "depot_name": ["North", "South", "North"],
            "bus_type": ["Standard", "Articulated", "Standard"],
            "kwh_km": [1.5, 2.0, 1.5],
            "usable_kwh": [400.0, 450.0, 400.0],
            "pullout_km": [4.0, 6.5, 4.0],
            "leave_sec": [21000.7, 84000.2, 20000.0],
            "start_sec": [21600, 84600, 20700],
            "end_sec": [60000, 108900, 59000],
            "arrive_sec": [60600.9, 109500.4, 59700.0],
            "min_soc_kwh": [101.26, -12.34, 250.0],
        }
    )
    trips = pd.DataFrame(
        {
            "duty_id": ["B_2", "A_1", "B_2", "B_1", "A_1", "B_1"],
            "shape_id": ["s1", "s2", "s2", "s1", "missing", "s2"],
            "dep_sec": [30000, 84600, 21600, 20700, 90000, 40000],
            "arr_sec": [33000, 88000, 25000, 24000, 108900, 59000],
            "km": [11.2, 20.4, 9.9, 10.1, 150.3, 30.7],
        }
    )
    return D, trips, {"s1": 0, "s2": 1}, ["South", "North"]


def test_timeline_records_are_the_same_as_before_the_speed_up():
    timeline_records = function_from(
        cell_defining("timeline_records"),
        "timeline_records",
        {"np": np, "pd": pd},
    )
    D, trips, sidx, dep_list = small_day()
    now = timeline_records(D, trips, sidx, dep_list)
    before = timeline_before(D, trips, sidx, dep_list)
    assert json.dumps(now) == json.dumps(before)
    assert [r["id"] for r in now] == ["A_1", "B_1", "B_2"]


def typed_value_patterns():
    """The brief values and CO2 factors as they would be typed, built from the settings (rule R-01)."""
    always = []
    distance = []
    for bus in BUS_TYPES.values():
        always.append(f"{bus['kwh_per_km']:.2f}")
        price = bus["price_eur"]
        always += [str(price), f"{price:,}", f"{price:_}"]
        distance.append(str(bus["range_km"]))
    always.append(str(SETTINGS["CNG_KGCO2_PER_KG"]))
    always.append(f"{SETTINGS['ELEC_TCO2_PER_MWH']:.4f}")

    def pattern(values):
        return re.compile(
            r"(?<![\w.])(" + "|".join(re.escape(v) for v in values) + r")(?![\w.])"
        )

    return pattern(always), pattern(distance)


def test_no_cell_of_the_notebook_types_a_brief_value_or_a_co2_factor():
    always, distance = typed_value_patterns()
    typed = []
    for number, cell in enumerate(cells(), 1):
        for line in source(cell).splitlines():
            hits = always.findall(line)
            if DISTANCE_WORDS.search(line):
                hits += distance.findall(line)
            if hits:
                typed.append((number, hits, line.strip()[:80]))
    assert typed == []


def test_the_set_up_cell_reads_the_settings_and_names_no_personal_drive_folder():
    first = next(source(cell) for cell in cells() if cell["cell_type"] == "code")
    imported = [
        node.module
        for node in ast.walk(ast.parse(first))
        if isinstance(node, ast.ImportFrom)
        and (node.module or "").startswith("pipeline")
    ]
    assert imported == ["pipeline.settings"]
    assert "load_settings()" in first
    assert "google.colab" in first
    assert "MyDrive" not in first
    assert "PIPELINE_PROJECT_ROOT" in first


def test_the_replay_takes_the_duty_table_as_an_argument():
    """Other topics replay a different duty table: the replay must not read the duties from a global name."""
    text = cell_defining("replay")
    replay = next(
        node
        for node in ast.parse(text).body
        if isinstance(node, ast.FunctionDef) and node.name == "replay"
    )
    assert [a.arg for a in replay.args.args][:2] == ["D", "lys"]
    duty_rows = next(
        node
        for node in ast.parse(cell_defining("duty_rows")).body
        if isinstance(node, ast.FunctionDef) and node.name == "duty_rows"
    )
    assert [a.arg for a in duty_rows.args.args][:2] == ["duties", "dead"]
