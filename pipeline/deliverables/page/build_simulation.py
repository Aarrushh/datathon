"""Build the story page (F-15): one self-contained HTML file with every value embedded.

The page opens on the outline of the city and the title, introduces the four topics (lines, depots,
the plan, benchmark) with "how we got it" (the notebook) and "what we found" (the file), shows how
the topics connect, then runs the city from 2026 to 2035, day and night, and ends on the brief's
four required views (i) to (iv) and the four files as tables.

Every number on the page is read here from a table and only formatted (R-05):
  pipeline/analysis/files/File_1.csv .. File_4.csv      the four files
  pipeline/analysis/handoff/frozen_results.csv          the headline results of the data freeze
  pipeline/analysis/handoff/*.csv, sim/*                the analysis tables named below
  pipeline/settings                                     the brief's fixed values (R-01)
Nothing is summed, counted or divided for display. The only arithmetic is the map projection and
the simplification of the route shapes, which are layout, not results.

The text of the page is in template.html. A placeholder {{name}} in it is filled with the value
named `name` in TEXT below, formatted; the build stops if a placeholder has no value.

Run:  pipeline/.venv/Scripts/python.exe pipeline/deliverables/page/build_simulation.py
"""

import ast
import datetime
import html
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.common import read_table
from pipeline.settings import load_settings

PIPE = ROOT / "pipeline"
FILES = PIPE / "analysis" / "files"
HAND = PIPE / "analysis" / "handoff"
SIMDIR = HAND / "sim"
TEMPLATE = Path(__file__).with_name("template.html")
OUT = PIPE / "output" / "Madrid_Simulation.html"
# the BI page (D-068): the same filled template, opened straight on the four views
OUT_BI = PIPE / "output" / "EMT_BI_Visualisation.html"
BI_TITLE = "EMT Madrid bus fleet transition: the four views (The Datathoners)"

SETTINGS = load_settings()
STD, ART = SETTINGS["BUS_TYPES"]["std12"], SETTINGS["BUS_TYPES"]["art18"]

# Map projection: metres east and north of a point in the centre of the city.
LAT0, LON0 = 40.42, -3.70
KX, KY = math.cos(math.radians(LAT0)) * 111_320, 110_540
SIMPLIFY_M = 12
TECH_CODE = {"CNG": "C", "BEV": "E", "H2": "H"}


def proj(lat, lon):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)


def simplify(pts, tol):
    """Douglas-Peucker on projected metres (layout only)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]
        bx, by = pts[b]
        dx, dy = bx - ax, by - ay
        d2 = dx * dx + dy * dy
        imax, dmax = -1, 0.0
        for i in range(a + 1, b):
            px, py = pts[i]
            if d2 == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / d2))
                d = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
            if d > dmax:
                imax, dmax = i, d
        if dmax > tol and imax > 0:
            keep[imax] = True
            stack.append((a, imax))
            stack.append((imax, b))
    return [p for p, k in zip(pts, keep) if k]


def records(frame):
    """Rows as plain dictionaries; a missing value becomes None."""
    frame = frame.astype(object).where(frame.notna(), None)
    return frame.to_dict("records")


def table(path, **options):
    return records(read_table(path, **options))


def fmt(value, decimals=0):
    """A value as shown: thousands separators, the given decimals."""
    return f"{float(value):,.{decimals}f}"


def pct(share):
    """A share stored as a fraction (0.15), shown in percent (15)."""
    return fmt(float(share) * 100, 0)


def hours(text):
    h, m = str(text).split(":")[:2]
    return int(h) + int(m) / 60


# ------------------------------------------------------------------ the four files, as delivered
file1 = table(FILES / "File_1.csv")
file2 = table(FILES / "File_2.csv", dtype={"line_id": str})
file3 = table(FILES / "File_3.csv")
file4 = table(FILES / "File_4.csv")
madrid = next(r for r in file1 if r["city"] == SETTINGS["CITY"])
peers = [r for r in file1 if r["city"] != SETTINGS["CITY"]]
# the other cities' modelled transitions (NB3 section 14b, D-074 (2), D-087): each modelled city's share and
# lines converted by year, and the year each of its lines converts; tagged A, modelled with Madrid's method,
# not the city's plan. A city with no target year in File 1 has one row, its 2025 share, and no line years.
peer_transition = table(HAND / "peer_transition.csv")
peer_line_years = table(HAND / "peer_line_years.csv", dtype={"line": str})


def f4(scenario, year):
    return next(r for r in file4 if r["scenario"] == scenario and r["year"] == year)


YEARS = sorted({r["year"] for r in file4})

# ------------------------------------------------------------------ the frozen headline results (T-027)
frozen_rows = table(HAND / "frozen_results.csv")
frozen = {r["name"]: r["value"] for r in frozen_rows}


def fz(name):
    return frozen[name]


# the year of 100 % at each delivery rate tested (NB2b); the top rate is EMT's best year (D-049)
delivery = next(
    r
    for r in table(HAND / "roadmap_assumption_tests.csv")
    if r["variable"] == "delivery capacity for the earliest credible year"
)
year_at_rate = ast.literal_eval(delivery["value_tested"])
best_rate = max(year_at_rate)
credible_year = year_at_rate[best_rate]
roadmap_tests = table(HAND / "roadmap_assumption_tests.csv")
s1_max_buy = max(
    r["ze_added"] for r in table(HAND / "fleet_ledger_capex.csv") if r["scenario"] == 1
)
# every assumption test of the four topic notebooks, by its outcome (D-050)
test_outcomes = (
    [str(r["outcome"]) for r in table(HAND / "nb1_assumption_tests.csv")]
    + [str(r["verdict"]) for r in table(HAND / "depots_assumption_tests.csv")]
    + [str(r["verdict"]) for r in table(HAND / "nb3_assumption_tests.csv")]
    + ["holds" if r["holds"] else "fails" for r in roadmap_tests]
)
tests_hold = sum(o in ("holds", "tested-holds") for o in test_outcomes)
tests_bounded = sum(o == "bounded" for o in test_outcomes)
replacement_test = next(
    r for r in roadmap_tests if str(r["variable"]).startswith("electric buses replaced")
)
if not replacement_test["holds"]:
    sys.exit(
        "the replacement test no longer holds: the page's last chapter says it does"
    )
recipe = table(HAND / "recipe.csv")
# the three paths side by side (T-043), the depots' power, and the counts the new steps show (D-056)
paths_2032 = {
    str(r["path"]).split(" ")[0]: r for r in table(HAND / "path_2032_summary.csv")
}
path_s0, path_ours, path_s1 = paths_2032["S0"], paths_2032["2032"], paths_2032["S1"]
# what a client asks beyond capex (D-063): the answers of client_questions.py, by item and path
ASKED = {
    (r["item"], r["path"]): r["value"] for r in table(HAND / "client_questions.csv")
}


def asked(item, path="all"):
    return float(ASKED[item, path])


# the slower delivery pace named among the risks: the next one below EMT's best year in the test
SLOW_RATE = max(
    int(k.split("_")[4])
    for k, p in ASKED
    if k.startswith("last_cng_year_at_")
    and asked(k) > asked("emt_own_target_year") - 1
    and asked(k) < asked("emt_own_target_year") + 1
)


# the depots in the order of the plan, with the year the 2032 path has the electric buses for each,
# and the year by which the three short of power must ask for their connection (D-064)
DEPOT_YEARS = [
    (p, int(v))
    for (k, p), v in sorted(ASKED.items(), key=lambda kv: float(kv[1]))
    if k == "all_electric_year"
]
GRID_APPLY = [
    (p, int(v))
    for (k, p), v in sorted(ASKED.items(), key=lambda kv: float(kv[1]))
    if k == "apply_by_year"
]
# the year shown for a night without grid while gas buses still run: the path's highest-cost year
MID_YEAR = int(path_ours["highest_year"])


def width(part, whole):
    """A bar's length as a share of the longest bar, for the style of the bar only."""
    return f"{100 * float(part) / float(whole):.0f}%"


recut_full = next(
    r
    for r in table(HAND / "duty_recut_by_year.csv")
    if r["scenario"] == 1
    and r["year"] == int(frozen["S1 first year at 100 % zero-emission"])
)
contracted_mw = sum(
    d["connection_mw_estimate"]
    for d in file3
    if d["connection_evidence"] == "Evidenced"
)
unmanaged_mw = sum(d["peak_mw_unmanaged"] for d in file3)
managed_mw = sum(d["peak_mw_managed"] for d in file3)
grid_mw = sum(
    r["grid_mw"] for r in table(HAND / "fleet_ledger_capex.csv") if r["scenario"] == 1
)
register_n = len(table(PIPE / "register" / "assumptions_register.csv"))
brussels = [
    r for r in table(HAND / "peer_run_night_charge.csv") if r["city"] == "Brussels"
]
peer_runs = [
    r["city"]
    for r in table(HAND / "peer_run_summary.csv")
    if r["city"] != SETTINGS["CITY"] and "_" not in str(r["city"])
]


# ------------------------------------------------------------------ analysis tables read for the story
proxy_fields = defaultdict(list)
for r in table(HAND / "file1_field_evidence.csv"):
    if str(r["class"]).strip().startswith("P"):
        for one in str(r["field"]).split("/"):
            proxy_fields[r["city"]].append(one.strip())

depots_model = {r["depot_name"]: r for r in table(HAND / "depots_model.csv")}
# the connection readings of NB2a (the main one and the six alternatives) and the depots Critical in every one (D-073)
READINGS = ["readiness_status"] + [
    c
    for c in next(iter(depots_model.values()))
    if c.startswith("readiness_")
    and c
    not in (
        "readiness_status",
        "readiness_nearest",
        "readiness_four_sites",
        "readiness_opp_adjusted",
    )
]
always_critical = [
    name
    for name, r in depots_model.items()
    if all(r[c] == "Critical" for c in READINGS)
]
# where the delivery rate comes from (D-073): EMT's best year for all buses, in the register's own words,
# and its largest yearly net gain in zero-emission buses
delivery_row = next(
    r
    for r in table(PIPE / "register" / "assumptions_register.csv")
    if r["variable"] == "delivery capacity for the earliest credible year"
)
best_rate_year = re.search(
    r"best year in the register, ((?:19|20)\d\d)", delivery_row["value_or_range"]
).group(1)
ze_gain_row = max(
    (
        r
        for r in table(HAND / "fleet_history.csv")
        if r["ze_net_added"] is not None and r["ze_net_added"] == r["ze_net_added"]
    ),
    key=lambda r: r["ze_net_added"],
)
# depot power on the File 3 basis (D-079): the connection of every depot in File 3, the part that is
# planned (La Elipa's substation, Estimated), and the shortfall of each Critical depot against its own
# File 3 connection (solar_study.csv, extra_power_mw); the ledger's grid MW counts Sanchinarro's
# announced connection (AS-121), the value of the answers table
connection_mw = sum(d["connection_mw_estimate"] for d in file3)
planned_mw = sum(
    d["connection_mw_estimate"]
    for d in file3
    if d["connection_evidence"] == "Estimated"
)
shortfall_mw = sum(
    r["extra_power_mw"]
    for r in table(HAND / "solar_study.csv")
    if r["readiness_status"] == "Critical"
)
planned_sanchinarro = float(ASKED["planned_mw", "Sanchinarro"])
# the years the page names beside a price or a source, read from the answers table's own notes
# (T-061): the year of EMT's award for a gas bus and the year of the one maintenance study
NOTES = {r["item"]: str(r["note"]) for r in table(HAND / "client_questions.csv")}
cng_price_year = re.search(
    r"award of ((?:19|20)\d\d)", NOTES["cng_bus_price_eur"]
).group(1)
maint_study_year = re.search(
    r"study, ((?:19|20)\d\d) prices", NOTES["maintenance_bev_eur_km"]
).group(1)
# the years of the plan's steps, as the tables hold them (T-061): the year La Elipa is usable (the
# register, AS-122) and the first year the 2032 path buys EMT's best year of buses. The Critical depots'
# grid works are read in stages from depot_grid_timeline.csv below (D-086), not from AS-120
REG_BY_VARIABLE = {
    r["variable"]: str(r["value_or_range"])
    for r in table(PIPE / "register" / "assumptions_register.csv")
}
elipa_year = re.match(
    r"((?:19|20)\d\d)", REG_BY_VARIABLE["La Elipa usable from"]
).group(1)
full_rate_year = min(
    int(r["year"])
    for r in table(HAND / "path_2032_by_year.csv")
    if r["ze_added"] == best_rate
)


def mw(value):
    """Depot power as the report and the pitch write it: one decimal, none when it is whole."""
    text = fmt(value, 1)
    return text[:-2] if text.endswith(".0") else text


# S0 named for what it is (D-079): today's pace with the renewal floor, beside the unadjusted pace
# (the pace used, in the words of the roadmap test table) and the two factors that adjust it
pace_test = next(r for r in roadmap_tests if r["variable"] == "ze_stock_2020-12-31")
s0_pace_unadj = re.search(r"pace used (\d+(?:\.\d+)?)", pace_test["measure"]).group(1)
s0_budgeted = [
    r["ze_added"]
    for r in table(HAND / "fleet_ledger_capex.csv")
    if r["scenario"] == 0 and r["year"] in (2026, 2027)
]
# the ranges the tables hold (D-079): S1 capex in the 1,000 random draws, and S1 capex with no grid
# cost and at twice the central cost per MW (the sweep of the roadmap tests)
mc_capex = next(
    r
    for r in table(HAND / "roadmap_mc_bands.csv")
    if next(iter(r.values())) == "s1_capex_meur"
)
grid_sweep = sorted(
    r["s1_capex_meur"]
    for r in roadmap_tests
    if r["variable"] == "grid_connection_cost_per_mw"
)
# what the register's assumptions are about (D-079 item 11): its rows by topic, counted
REGISTER_TOPICS = {
    "depots and grid": ("research-depots.csv", "nb2-depots.csv"),
    "lines and timetable": ("nb1-lines.csv", "src-madrid.csv"),
    "other cities": ("research-peers.csv", "nb3-benchmark.csv"),
    "roadmap and costs": ("nb2-roadmap.csv",),
    "the fleet": ("research-fleet.csv",),
    "the simulation": ("nb4-simulation.csv",),
}
register_rows = table(PIPE / "register" / "assumptions_register.csv")
topic_counts = {
    topic: sum(r["source_file"] in files for r in register_rows)
    for topic, files in REGISTER_TOPICS.items()
}
if sum(topic_counts.values()) != len(register_rows):
    raise SystemExit("a register row has a source file outside REGISTER_TOPICS")
register_tested = sum(str(r["status"]).startswith("tested") for r in register_rows)
ranking = {r["ranking"]: r for r in table(HAND / "ranking_comparison.csv")}
recut = {
    f"{r['scenario']}-{r['year']}": {
        k: r[k]
        for k in (
            "electric_duties_timetable",
            "duties_short_timetable",
            "electric_duties_recut",
            "duties_short_recut",
            "extra_buses",
        )
    }
    for r in table(HAND / "duty_recut_by_year.csv")
}
works_cols = (
    "depots_under_works",
    "buses_displaced",
    "buses_placed",
    "buses_usable_pct",
    "trips_covered_pct",
    "lines_moved",
    "duties_moved",
)
works_all = table(HAND / "depot_works_levels.csv")
works_plan = [
    r for r in works_all if r["is_plan"] is True or str(r["is_plan"]) == "True"
]
works = {
    f"{r['scenario']}-{r['year']}": {k: r[k] for k in works_cols} for r in works_plan
}
unphased = [
    r
    for r in works_all
    if r["scenario"] == 1
    and str(r["level_role"]).startswith("not phased")
    and str(r["all_targets_met"]) != "True"
]
# each depot's grid connection by scenario and year (NB2b, D-074, T-055): the state the table gives, the
# years its grid works are under construction and the first year the table shows it live; read, not calculated
grid_rows = table(HAND / "depot_grid_timeline.csv")
grid = {
    "state": defaultdict(dict),
    "works": defaultdict(lambda: defaultdict(list)),
    "live": defaultdict(dict),
}
for r in grid_rows:
    s, d, y = int(r["scenario"]), r["depot"], int(r["year"])
    grid["state"][f"{s}-{y}"][d] = r["grid_state"]
    if r["grid_state"] == "under_construction":
        grid["works"][s][d].append(y)
    if r["grid_state"] == "live" and d not in grid["live"][s]:
        grid["live"][s][d] = y
# the Critical depots' grid works in stages (D-086): requested in the plan's first year, the first live in
# the earliest live year of S1's timeline and the last in its latest, as the table holds them
grid_first_live = min(grid["live"][1].values())
grid_last_live = max(grid["live"][1].values())
sim_summary = defaultdict(dict)
for r in table(SIMDIR / "sim_summary.csv"):
    sim_summary[f"{r['scenario']}-{r['year']}"][r["depot_name"]] = {
        "duties": r["electric_duties"],
        "short": r["duties_short"],
        "peak_m": r["peak_mw_managed_sim"],
        "peak_u": r["peak_mw_unmanaged_sim"],
        "over_m": str(r["over_connection_managed"]) == "True",
    }
opportunity = sorted(
    (r["line_id"] for r in file2 if r["charging_strategy"] == "Opportunity"),
    key=lambda v: (len(v), v),
)

# ------------------------------------------------------------------ lines: names, times, technology by year
core = {
    str(r["line_id"]): r for r in table(HAND / "lines_core.csv", dtype={"line_id": str})
}
names = {
    str(r["route_short_name"]): r["route_long_name"]
    for r in table(HAND / "nb1_lines_full.csv", dtype={"route_short_name": str})
}
state = defaultdict(dict)
for r in table(HAND / "line_year_state.csv", dtype={"line_id": str}):
    state[str(r["scenario"])].setdefault(r["line_id"], {})[r["year"]] = TECH_CODE[
        r["tech"]
    ]
tech = {
    scen: {lid: "".join(ys.get(y, "C") for y in YEARS) for lid, ys in by_line.items()}
    for scen, by_line in state.items()
}
# the 2032 path on the map (D-067, a display rule, no new number): a depot's lines turn electric in the
# year the answers table gives for that depot; a line that is not gas in the first year stays as it is
PATH_YEAR = dict(DEPOT_YEARS)
line_depot = {str(r["line_id"]): r["depot_name"] for r in file2}
missing_depots = sorted(set(line_depot.values()) - set(PATH_YEAR))
if missing_depots:
    raise SystemExit(
        f"no all-electric year in client_questions.csv for {missing_depots}"
    )
tech["2"] = {
    lid: "".join(
        first[0]
        if first[0] != TECH_CODE["CNG"]
        else TECH_CODE["BEV" if year >= PATH_YEAR[line_depot[lid]] else "CNG"]
        for year in YEARS
    )
    for lid, first in tech["0"].items()
    if lid in line_depot
}

# ------------------------------------------------------------------ shapes and duties (NB4 day replay on the re-cut duties)
timeline = json.loads((SIMDIR / "duty_timeline.json").read_text(encoding="utf-8"))
geo = json.loads((HAND / "route_shapes.geojson").read_text(encoding="utf-8"))
by_shape = {f["properties"]["shape_id"]: f for f in geo["features"]}
shapes, line_shapes = [], defaultdict(list)
for i, sid in enumerate(timeline["meta"]["shapes"]):
    f = by_shape[sid]
    pts = simplify(
        [proj(lat, lon) for lon, lat in f["geometry"]["coordinates"]], SIMPLIFY_M
    )
    shapes.append([int(round(v)) for p in pts for v in p])
    line_shapes[str(f["properties"]["line_id"])].append(i)

depot_names = [d["name"] for d in timeline["meta"]["depots"]]
usable = timeline["meta"]["usable_kwh"]
duty_index = {}
duties = []
for d in timeline["duties"]:
    duty_index[d["id"]] = len(duties)
    duties.append(
        {
            "l": str(d["l"]),
            "d": d["d"],
            "u": usable["Articulated" if d["b"] == "A" else "Standard"],
            "po": d["po"],
            "pi": d["pi"],
            "e": d["soc_end"],
            "tr": [v for t in d["tr"] for v in (t[0], t[1], t[2], round(t[3]))],
        }
    )

# which duties run short in each scenario and year, and which lines start from another depot during works
short, moved = defaultdict(list), defaultdict(dict)
battery = read_table(
    SIMDIR / "duty_battery.csv",
    usecols=["scenario", "year", "duty_id", "flag"],
)
for r in battery[battery["flag"] == "short"].itertuples():
    short[f"{r.scenario}-{r.year}"].append(duty_index[r.duty_id])
for r in table(HAND / "depot_works_moves.csv", dtype={"line_id": str}):
    moved[f"{r['scenario']}-{r['year']}"][r["line_id"]] = depot_names.index(
        r["temporary_depot"]
    )


# ------------------------------------------------------------------ one real bus that runs out, and its re-cut (D-062)
def short_case():
    """The duty the page follows: over its range as timetabled, within it after the re-cut.

    Rule: on the lines File 2 labels Opportunity (over range on the line average), among the duties
    over their range with the depot runs whose first trips of the day all went to one extra bus,
    and which are still on the road after the re-cut at the moment they ran out as timetabled, the
    one least over its range: the mildest case, not the worst. The battery along the day falls with
    the km driven against the range of the bus; it is drawn as a bar, the km shown are the tables' own.
    """
    before = {
        r["duty_id"]: r
        for r in table(HAND / "duties_deadhead.csv", dtype={"line_id": str})
    }
    after = {
        r["duty_id"]: r
        for r in table(HAND / "duties_recut.csv", dtype={"line_id": str})
    }
    trips = read_table(HAND / "duty_trips.csv", dtype={"line_id": str})
    now_in = read_table(
        HAND / "duty_trips_recut.csv",
        usecols=["trip_id", "duty_id", "duty_id_timetable", "dep_sec"],
    )
    shape_at = {sid: i for i, sid in enumerate(timeline["meta"]["shapes"])}
    kmh = float(timeline["meta"]["deadhead_kmh"])
    best = None
    for did, b in before.items():
        a = after.get(did)
        if (
            not b["over_range_with_depot_runs"]
            or a is None
            or did not in duty_index
            or not a["trips_given"]
            or str(a["line_id"]) not in opportunity
        ):
            continue
        mine = now_in[now_in["duty_id_timetable"] == did]
        given, kept = mine[mine["duty_id"] != did], mine[mine["duty_id"] == did]
        went_to = set(given["duty_id"])
        if (
            len(went_to) != 1
            or kept.empty
            or given["dep_sec"].max() >= kept["dep_sec"].min()
        ):
            continue
        helper = after[next(iter(went_to))]
        if helper["recut_status"] != "extra_bus" or helper["duty_id"] not in duty_index:
            continue
        rows = trips[trips["duty_id"] == did].sort_values("dep_sec")
        if not all(s in shape_at for s in rows["shape_id"]):
            continue
        full = usable["Articulated" if a["bus_type"] == "Articulated" else "Standard"]
        reach, done, out, tr = float(b["range_km"]), float(b["pullout_km"]), None, []
        for t in rows.itertuples():
            start, done = done, done + float(t.km)
            if out is None and done >= reach:
                out = t.dep_sec + (t.arr_sec - t.dep_sec) * (reach - start) / float(
                    t.km
                )
            tr += [
                shape_at[t.shape_id],
                int(t.dep_sec),
                int(t.arr_sec),
                round(max(0.0, full * (1 - done / reach))),
            ]
        if out is None or not a["start_sec"] <= out <= a["end_sec"]:
            continue
        over = float(b["km_with_depot_runs"]) - reach
        if best is None or over < best["over"]:
            first = int(rows["dep_sec"].iloc[0])
            best = {
                "over": over,
                "duty": duty_index[did],
                "helper": duty_index[helper["duty_id"]],
                "line": str(a["line_id"]),
                "range": reach,
                "km_before": float(b["km_with_depot_runs"]),
                "km_after": float(a["km_with_depot_runs"]),
                "given": int(a["trips_given"]),
                "helper_km": float(helper["km_with_depot_runs"]),
                "po": [first - round(float(b["pullout_km"]) / kmh * 3600), first],
                "tr": tr,
                "out": round(out),
            }
    if best is None:
        sys.exit(
            "no duty fits the bus chapter's case: a bus that runs out, then is re-cut"
        )
    del best["over"]
    return best


CASE = short_case()
over_range = table(HAND / "duties_deadhead.csv")
bus_life = {r["life_years"]: r for r in table(HAND / "roadmap_bus_life_retest.csv")}
life_used = next(y for y, r in bus_life.items() if r["used"])
life_long = max(y for y, r in bus_life.items() if r["in_register_range"])

sim_lines = {}
for r in file2:
    lid = r["line_id"]
    c = core[lid]
    sim_lines[lid] = {
        "n": names.get(lid, ""),
        "t": c["line_type"],
        "f": round(hours(c["first_departure"]), 3),
        "l": round(hours(c["last_arrival"]), 3),
        "sh": line_shapes.get(lid, []),
    }

# ------------------------------------------------------------------ depot night load, in the table's 15-minute steps
load_rows = read_table(SIMDIR / "depot_hourly_load.csv", dtype=str)
steps = list(dict.fromkeys(load_rows["time_step"]))
step_at = {s: i for i, s in enumerate(steps)}
depot_load = defaultdict(
    lambda: defaultdict(
        lambda: defaultdict(lambda: {"u": [0.0] * len(steps), "m": [0.0] * len(steps)})
    )
)
for r in load_rows.itertuples():
    depot_load[r.scenario][r.year][r.depot_name]["u" if r.mode == "unmanaged" else "m"][
        step_at[r.time_step]
    ] = round(float(r.mw), 2)

# ------------------------------------------------------------------ the text of the page: every value read above, formatted
s1_2030, s0_2030 = f4(1, 2030), f4(0, 2030)
ref = str(SETTINGS["GTFS_DATE"])
ref_date = datetime.date(int(ref[:4]), int(ref[4:6]), int(ref[6:])).strftime("%d %B %Y")
supply_date = datetime.date.fromisoformat(SETTINGS["SUPPLY_DATE"]).strftime("%d %B %Y")
critical = [d["depot_name"] for d in file3 if d["readiness_status"] == "Critical"]
# File_3 conversion_year is the year a depot finishes; a depot starts in the first year after the
# baseline in which File_2 electrifies one of its lines (lines electric at the baseline are not a start)
baseline_year = int(str(SETTINGS["BASELINE_DATE"])[:4])
depot_start = {}
for r in file2:
    year = int(r["electrification_year"])
    if year > baseline_year:
        depot_start[r["depot_name"]] = min(year, depot_start.get(r["depot_name"], year))
first_depot = min(
    file3, key=lambda d: (depot_start[d["depot_name"]], d["conversion_year"])
)
unphased_years = ", ".join(
    f"{r['year']} ({fmt(r['buses_usable_pct'], 1)} % of buses usable, {fmt(r['trips_covered_pct'], 1)} % of trips covered)"
    for r in unphased
)
target_list = "; ".join(
    f"{r['city']} {int(r['ze_target_year'])}"
    if r["ze_target_year"] is not None
    else f"{r['city']} no dated target"
    for r in file1
)
peer_share_list = ", ".join(f"{r['city']} {fmt(r['ze_share_pct'], 1)} %" for r in peers)
# the answer as a target with a stop-loss (D-076), written once here for the story page and the BI
# page: the orders, the grid commitments and the date by which both must be signed are its trigger.
# The years come from the tables (D-085): the orders are the years the 2032 path buys EMT's best year of
# buses (path_2032_by_year.csv); the grid commitments are the depots whose grid works the timeline shows under
# construction in the first of those years, on the S1 rows, which book the same grid as the 2032 path (checked
# here against the ledger); the date by which both are signed is the D-076 answer's one constant.
SIGN_BY_YEAR = 2027  # D-076: "Yes, end-2027", the user's decision, held by no table
path_rows = table(HAND / "path_2032_by_year.csv")
order_years = [int(r["year"]) for r in path_rows if r["ze_added"] == best_rate]
s1_grid_eur = {
    int(r["year"]): r["grid_eur"]
    for r in table(HAND / "fleet_ledger_capex.csv")
    if r["scenario"] == 1
}
if any(abs(r["grid_meur"] * 1e6 - s1_grid_eur[int(r["year"])]) > 1 for r in path_rows):
    raise SystemExit(
        "the 2032 path's grid capex is not the S1 grid of the ledger: the S1 grid timeline is not its own"
    )
grid_commit = [
    d["depot_name"]
    for d in file3
    if grid["state"][f"1-{order_years[0]}"].get(d["depot_name"]) == "under_construction"
]
STOP_LOSS = {
    "orders": f"{order_years[0]}-{order_years[-1]}",
    "grid": f"the {order_years[0]} grid commitments for {' and '.join(grid_commit)}",
    "by": f"the end of {SIGN_BY_YEAR}",
}
SLOW_YEAR = int(asked(f"last_cng_year_at_{SLOW_RATE}_a_year"))
ANSWER = (
    f"Our answer: 100 % zero-emission by {int(credible_year)}; if the {STOP_LOSS['orders']} electric-bus orders"
    f" (about {fmt(best_rate)} a year) or {STOP_LOSS['grid']} are not signed by {STOP_LOSS['by']},"
    f" EMT moves to {SLOW_YEAR} at {fmt(SLOW_RATE)} buses a year."
)

TEXT = {
    "ref_date": ref_date,
    "supply_date": supply_date,
    "kwh_std": fmt(STD["kwh_per_km"], 2),
    "kwh_art": fmt(ART["kwh_per_km"], 2),
    "range_std": fmt(STD["range_km"]),
    "range_art": fmt(ART["range_km"]),
    "price_std": fmt(STD["price_eur"]),
    "price_art": fmt(ART["price_eur"]),
    "charger_kw": fmt(SETTINGS["CHARGER_KW"]),
    "window": f"{SETTINGS['CHARGE_WINDOW'][0]} to {SETTINGS['CHARGE_WINDOW'][1]}",
    "eff_pct": pct(SETTINGS["GRID_EFF"]),
    # lines
    "n_lines": fmt(madrid["n_bus_lines"]),
    "daily_km": fmt(madrid["daily_bus_km"], 2),
    "fleet_total": fmt(madrid["fleet_total"]),
    "ze_fleet": fmt(madrid["ze_fleet"]),
    "ze_share": fmt(madrid["ze_share_pct"], 1),
    "energy_day": fmt(madrid["energy_full_bev_mwh_day"], 1),
    "short_before": fmt(fz("S1 2030 duties short before the re-cut")),
    "short_after": fmt(fz("S1 2030 duties short after the re-cut (home depot)")),
    "duties_2030": fmt(fz("replay: duties in S1 2030")),
    "extra_buses": fmt(fz("extra buses for the re-cut (D-038)")),
    "extra_price": fmt(fz("price of the extra buses")),
    "opportunity": ", ".join(opportunity),
    # depots
    "n_depots": fmt(fz("depots")),
    "night_energy": fmt(fz("night energy, all depots"), 1),
    "managed_peak": fmt(fz("managed peak, all depots"), 1),
    "n_critical": fmt(fz("depots rated Critical")),
    "critical_list": ", ".join(critical),
    "works_level": pct(fz("depot works plan level (D-042)")),
    "works_max": fmt(fz("depot works: most depots under works in one year")),
    "works_usable": fmt(fz("depot works: lowest share of buses usable")),
    "works_placed": fmt(fz("depot works: lowest share of displaced buses placed")),
    "works_trips": fmt(fz("depot works: lowest share of trips covered")),
    "works_cost": fmt(fz("depot works: cost of the extra empty km 2026-2035")),
    "unphased_level": pct(unphased[0]["places_lost_share"]) if unphased else "",
    "unphased_years": unphased_years,
    # the plan
    "order": ", ".join(
        next((n for n in depot_names if n.startswith(part.strip())), part.strip())
        for part in str(ranking["depot"]["order"]).split(">")
    ),
    "first_depot": first_depot["depot_name"],
    "first_depot_start": str(depot_start[first_depot["depot_name"]]),
    "first_depot_year": str(first_depot["conversion_year"]),
    "s1_2030_share": fmt(s1_2030["ze_share_pct"], 1),
    "s0_2030_share": fmt(s0_2030["ze_share_pct"], 1),
    "s1_full_year": str(int(fz("S1 first year at 100 % zero-emission"))),
    "credible_year": str(int(credible_year)),
    "best_rate": fmt(best_rate),
    "s1_max_buy": fmt(s1_max_buy),
    "duties_tt": fmt(recut_full["electric_duties_timetable"]),
    "contracted_mw": mw(contracted_mw),
    "unmanaged_mw": fmt(unmanaged_mw),
    "managed_mw": fmt(managed_mw),
    "saved_mw": fmt(unmanaged_mw - managed_mw),
    "grid_mw": mw(grid_mw),
    "grid_meur": fmt(path_ours["grid_meur"], 1),
    "connection_mw": mw(connection_mw),
    "planned_mw": mw(planned_mw),
    "shortfall_mw": mw(shortfall_mw),
    "sanchinarro_mw": mw(planned_sanchinarro),
    "cng_price_year": cng_price_year,
    "maint_study_year": maint_study_year,
    "grid_first_live": grid_first_live,
    "grid_last_live": grid_last_live,
    "elipa_year": elipa_year,
    "full_rate_year": str(full_rate_year),
    "grid_capex_none": fmt(grid_sweep[0], 1),
    "grid_capex_twice": fmt(grid_sweep[-1], 1),
    "mc_capex_low": fmt(mc_capex["low (p5)"], 1),
    "mc_capex_high": fmt(mc_capex["high (p95)"], 1),
    "s0_pace_unadj": s0_pace_unadj,
    "s0_2026": fmt(s0_budgeted[0]),
    "s0_2027": fmt(s0_budgeted[1]),
    "reg_topics": ", ".join(f"{fmt(n)} on {t}" for t, n in topic_counts.items()),
    "reg_tested": fmt(register_tested),
    "electric_extra": fmt(asked("electric_extra_meur")),
    "p32_extra_t": fmt(asked("electric_extra_eur_per_t", "2032 path")),
    "s1_extra_t": fmt(asked("electric_extra_eur_per_t", "S1")),
    "s0_extra_t": fmt(asked("electric_extra_eur_per_t", "S0")),
    "madrid_target": str(int(madrid["ze_target_year"])),
    "answer": ANSWER,
    # the cost's five parts, at the headline's precision so they add up to it on the page (D-091)
    "bus_meur": fmt(path_ours["bus_meur"], 1),
    "works_meur": fmt(path_ours["works_meur"], 1),
    "charger_meur": fmt(path_ours["charger_meur"], 1),
    "committed_meur": fmt(path_ours["committed_meur"], 1),
    "p32_capex": fmt(path_ours["capex_meur"], 1),
    "p32_peak": fmt(path_ours["highest_year_meur"]),
    "s1_peak": fmt(path_s1["highest_year_meur"]),
    "peak_saving": fmt(path_s1["highest_year_meur"] - path_ours["highest_year_meur"]),
    "early_saving": fmt(path_s1["early_value_meur"] - path_ours["early_value_meur"]),
    "p32_kt": fmt(path_ours["co2_avoided_t"] / 1000),
    "s1_kt": fmt(path_s1["co2_avoided_t"] / 1000),
    "s0_kt": fmt(path_s0["co2_avoided_t"] / 1000),
    "p32_eur_t": fmt(path_ours["eur_per_t"]),
    "s1_eur_t": fmt(path_s1["eur_per_t"]),
    "s0_eur_t": fmt(path_s0["eur_per_t"]),
    # the bus that runs out and its re-cut, the three paths in the opening, bus life (D-062)
    "case_line": CASE["line"],
    "case_km_before": fmt(CASE["km_before"]),
    "case_km_after": fmt(CASE["km_after"]),
    "case_range": fmt(CASE["range"]),
    "case_given": fmt(CASE["given"]),
    "case_helper_km": fmt(CASE["helper_km"]),
    "tt_over_service": fmt(sum(bool(r["over_range_service_only"]) for r in over_range)),
    "tt_over_runs": fmt(sum(bool(r["over_range_with_depot_runs"]) for r in over_range)),
    "p32_early": fmt(path_ours["early_value_meur"]),
    "s1_early": fmt(path_s1["early_value_meur"]),
    "s0_peak": fmt(path_s0["highest_year_meur"]),
    "life_used": fmt(life_used),
    "life_long": fmt(life_long),
    "s0_capex_long": fmt(bus_life[life_long]["s0_capex_meur"]),
    "s1_capex_long": fmt(bus_life[life_long]["s1_capex_meur"]),
    "recipe_fixed": fmt(sum(r["city_must_supply"] == "no" for r in recipe)),
    # what a client asks beyond capex (D-063)
    "emt_target_year": str(int(asked("emt_own_target_year"))),
    "base_year": str(YEARS[0] - 1),
    "run_now": fmt(asked("running_meur_year", "2025 fleet kept")),
    "run_el": fmt(asked("running_meur_year", "all electric")),
    "p32_run_saving": fmt(asked("running_saving_meur", "2032 path")),
    "premium_keur": fmt(asked("electric_premium_keur")),
    "life_saving_keur": fmt(asked("running_saving_bus_life_keur")),
    "premium_pct": fmt(asked("premium_covered_pct")),
    "inv_2025": fmt(asked("emt_investment_2025_meur"), 1),
    "peak_times": fmt(asked("highest_year_times_2025", "2032 path"), 1),
    "eu_known": fmt(asked("eu_funding_known_meur"), 1),
    "gas_chain_pct": fmt(asked("gas_chain_pct")),
    "both_low": fmt(asked("avoided_with_both_low_kt", "2032 path")),
    "both_high": fmt(asked("avoided_with_both_high_kt", "2032 path")),
    "no2_high": fmt(asked("madrid_no2_highest_2025")),
    "no2_limit": fmt(asked("madrid_no2_limit")),
    "no2_2030": fmt(asked("eu_no2_limit_2030")),
    "w_no2_2030": width(asked("eu_no2_limit_2030"), asked("madrid_no2_limit")),
    "warranty": fmt(asked("warranty_years")),
    "pack_keur": fmt(asked("pack_keur")),
    "price10": fmt(asked("bus_price_10pct_meur", "2032 path")),
    "fin_anyway": fmt(asked("renewal_anyway_meur", "2032 path")),
    "fin_extra": fmt(asked("borrowed_extra_meur", "2032 path")),
    "fin_peak": fmt(asked("debt_peak_meur", "2032 path")),
    "fin_peak_year": str(int(asked("debt_peak_year", "2032 path"))),
    "fin_end": str(int(asked("loan_end_year", "2032 path"))),
    "fin_saving": fmt(asked("saving_meur_a_year", "2032 path")),
    "fin_city_year": fmt(asked("city_meur_a_year", "2032 path")),
    "fin_cent": fmt(asked("city_cent_per_trip", "2032 path"), 1),
    "fin_years": fmt(asked("loan_years")),
    "fin_rate": fmt(asked("loan_rate_pct")),
    "w_fin_a": width(
        asked("renewal_anyway_meur", "2032 path"), path_ours["capex_meur"]
    ),
    "w_fin_city": width(
        asked("city_meur_a_year", "2032 path"), asked("saving_meur_a_year", "2032 path")
    ),
    "w_life": width(
        bus_life[life_long]["s0_capex_meur"], bus_life[life_long]["s1_capex_meur"]
    ),
    "first_year": str(baseline_year + 1),
    "w_scf": width(
        asked("social_climate_fleets_meur"), asked("borrowed_extra_meur", "2032 path")
    ),
    "hot_loss": fmt(asked("hot_day_range_loss_pct")),
    "hot_short": fmt(asked("duties_short", "hot day")),
    "hot_old_short": fmt(asked("duties_short", "hot day, aged battery")),
    "duties_n": fmt(asked("duties")),
    "topup_min": fmt(asked("topup_minutes_average", "hot day")),
    "soh": fmt(asked("battery_soh_warranty_pct")),
    "spares": fmt(asked("spare_buses")),
    "w_hot": width(
        asked("duties_short", "hot day"), asked("duties_short", "hot day, aged battery")
    ),
    "w_hot_ok": "1%",
    "night_run": fmt(asked("trips_run_pct", "all electric")),
    "mid_year": str(MID_YEAR),
    "night_2028": fmt(asked("trips_run_pct", str(MID_YEAR))),
    "w_night": width(asked("trips_run_pct", "all electric"), 100),
    "w_night_2028": width(asked("trips_run_pct", str(MID_YEAR)), 100),
    "grid_years": fmt(asked("grid_connection_years")),
    "grid_first": GRID_APPLY[0][0],
    **{
        f"grid_{i}": f"{name}: "
        + (
            "no time to spare"
            if year <= baseline_year + 1
            else f"{year - baseline_year - 1} years to spare"
        )
        for i, (name, year) in enumerate(GRID_APPLY, 1)
    },
    **{
        f"depot_{i}": f"{year} · {name}"
        for i, (name, year) in enumerate(DEPOT_YEARS, 1)
    },
    "path_first_year": str(DEPOT_YEARS[0][1]),
    "last_depot": DEPOT_YEARS[-1][0],
    "air_low": fmt(asked("air_value_low_meur", "2032 path")),
    "air_high": fmt(asked("air_value_high_meur", "2032 path")),
    "emt_meur": fmt(asked("emt_own_cost_estimate_meur")),
    "km_pct": fmt(asked("km_published_pct_of_modelled")),
    "t_net_low": fmt(asked("eur_per_t_net_low", "2032 path")),
    "t_net_high": fmt(asked("eur_per_t_net_high", "2032 path")),
    "t_gross": fmt(asked("eur_per_t", "2032 path")),
    "cost_spread": fmt(asked("cost_spread_4pct_pct"), 1),
    "el_breakeven": fmt(asked("electricity_breakeven_pct")),
    "el_now": fmt(asked("electricity_eur_mwh")),
    "el_even": fmt(asked("electricity_breakeven_eur_mwh")),
    "w_el_now": width(
        asked("electricity_eur_mwh"), asked("electricity_breakeven_eur_mwh")
    ),
    "scf_meur": fmt(asked("social_climate_fleets_meur")),
    "blackout_trips": fmt(asked("emt_passengers_blackout_day_m")),
    "slow_rate": fmt(SLOW_RATE),
    "best_rate_year": best_rate_year,
    "ze_gain": fmt(ze_gain_row["ze_net_added"]),
    "ze_gain_year": str(int(ze_gain_row["year"])),
    "n_readings": fmt(len(READINGS)),
    "always_critical": ", ".join(always_critical),
    "slow_year": str(int(asked(f"last_cng_year_at_{SLOW_RATE}_a_year"))),
    "w_s0_kt": width(path_s0["co2_avoided_t"], path_s1["co2_avoided_t"]),
    "w_p32_kt": width(path_ours["co2_avoided_t"], path_s1["co2_avoided_t"]),
    "w_best": width(best_rate, s1_max_buy),
    "w_contracted": width(contracted_mw, managed_mw),
    "w_planned": width(planned_mw, managed_mw),
    "w_short_after": width(
        fz("S1 2030 duties short after the re-cut (home depot)"),
        fz("S1 2030 duties short before the re-cut"),
    ),
    "w_run_el": width(
        asked("running_meur_year", "all electric"),
        asked("running_meur_year", "2025 fleet kept"),
    ),
    "w_premium": width(asked("premium_covered_pct"), 100),
    "w_inv": width(asked("emt_investment_2025_meur"), path_ours["highest_year_meur"]),
    "w_reported": width(
        path_ours["co2_avoided_t"] / 1000,
        asked("avoided_with_both_high_kt", "2032 path"),
    ),
    "w_no2": width(asked("madrid_no2_highest_2025"), asked("madrid_no2_limit")),
    "w_warranty": width(asked("warranty_years"), life_used),
    "register_n": fmt(register_n),
    "brux_lines": fmt(len(brussels)),
    "brux_lines_ok": fmt(sum(bool(r["lasts_day_on_night_charge"]) for r in brussels)),
    "tests_n": fmt(len(test_outcomes)),
    "tests_hold": fmt(tests_hold),
    "tests_bounded": fmt(tests_bounded),
    "tests_changed": fmt(len(test_outcomes) - tests_hold - tests_bounded),
    "repl_test": str(replacement_test["variable"]),
    "recipe_n": fmt(len(recipe)),
    "recipe_city": fmt(sum(r["city_must_supply"] == "yes" for r in recipe)),
    "peer_run_cities": ", ".join(peer_runs),
    "years_n": fmt(len(YEARS)),
    "first_year": str(YEARS[0]),
    "last_year": str(YEARS[-1]),
    "s1_co2_first": fmt(f4(1, YEARS[0])["co2_t"]),
    "s1_co2_last": fmt(f4(1, YEARS[-1])["co2_t"]),
    "s0_full_year": str(int(fz("S0 first year at 100 % zero-emission"))),
    "s1_capex": fmt(fz("S1 capex 2026-2035"), 1),
    "s0_capex": fmt(fz("S0 capex 2026-2035"), 1),
    "s1_avoided": fmt(fz("S1 CO2 avoided 2026-2035")),
    "s0_avoided": fmt(fz("S0 CO2 avoided 2026-2035")),
    "s1_co2_2030": fmt(fz("S1 CO2 2030")),
    "s0_co2_2030": fmt(fz("S0 CO2 2030")),
    # benchmark
    "peer_shares": peer_share_list,
    # the cities NB3 models with Madrid's method (a target year in File 1) and those it does not (section 14b)
    "peer_modelled_cities": " and ".join(
        sorted(
            {r["city"] for r in peer_transition if r["tag"] == "A"},
            key=[p["city"] for p in peers].index,
        )
    ),
    "peer_unmodelled_cities": " and ".join(
        sorted(
            {r["city"] for r in peer_transition if r["tag"] != "A"},
            key=[p["city"] for p in peers].index,
        )
    ),
    "targets": target_list,
    "grid_co2": fmt(madrid["grid_co2_g_kwh"], 1),
    # the replay
    "replay_years_ok": fmt(
        fz("replay: S1 years with 0 duties short (re-cut, depot works)")
    ),
    "replay_short_max": fmt(fz("replay: S1 duties short, most in one year")),
    "replay_shortfall": fmt(fz("replay: S1 shortfall, all years"), 1),
    "replay_over_2030": fmt(
        fz("replay: S1 2030 depots over their connection, managed charging")
    ),
    "replay_peak_2030": fmt(fz("replay: S1 2030 managed peak, all depots"), 1),
    "m19_pass": fmt(fz("NB4 cross-checks that pass")),
    "built": datetime.datetime.now().strftime("%d %B %Y, %H:%M"),
}
TEXT = {k: html.escape(str(v)) for k, v in TEXT.items()}

BASEMAP = PIPE / "evidence" / "tables" / "madrid_basemap.json"


def map_layer():
    """The OpenStreetMap shapes under the stage (D-052), in the stage's metres; layout only."""
    if not BASEMAP.is_file():
        print("no basemap file: the stage is drawn without the street map")
        return None
    base = json.loads(BASEMAP.read_text(encoding="utf-8"))

    def metres(lonlat, tol, least):
        pts = [proj(lonlat[i + 1], lonlat[i]) for i in range(0, len(lonlat), 2)]
        pts = simplify(pts, tol)
        return [round(v) for p in pts for v in p] if len(pts) >= least else None

    def each(shapes, tol, least):
        return [m for m in (metres(s, tol, least) for s in shapes) if m]

    streets = [(s["k"], metres(s["p"], 6, 2)) for s in base["streets"]]
    buildings = [(b["l"], metres(b["p"], 1.5, 4)) for b in base["buildings"]]
    layer = {
        "credit": base["credit"],
        "st": [[k] + m for k, m in streets if m],
        "gr": each(base["green"], 12, 4),
        "wa": each(base["water"], 8, 4),
        "rv": each(base["rivers"], 8, 2),
        "bd": [],
    }
    print(
        "street map: "
        + ", ".join(
            f"{len(layer[k])} {n}"
            for k, n in [
                ("st", "streets"),
                ("gr", "green areas"),
                ("wa", "waters"),
                ("rv", "river lines"),
                ("bd", "buildings"),
            ]
        )
    )
    return layer


BUS_MODEL = PIPE / "evidence" / "data_raw" / "bus_model" / "emt_pegaso_6035A.glb"
BUS_MODEL_CREDIT = (
    'Bus model: "Emt_pegaso_6035A" by umbrelabuses, Creative Commons Attribution 4.0'
)
BUS_MODEL_CELLS = 46  # the model is thinned to this many cells along its length


def bus_model():
    """The 3D model of the bus (D-052), thinned to coloured triangles; layout only.

    Forward is x, up is z, and the length is 1, so the page gives it the size of a bus.
    """
    if not BUS_MODEL.is_file():
        print("no bus model file: the bus is drawn as a box")
        return None
    import io
    import struct

    import numpy as np
    from PIL import Image

    raw = BUS_MODEL.read_bytes()
    head = struct.unpack("<I", raw[12:16])[0]
    doc = json.loads(raw[20 : 20 + head])
    data = raw[20 + head + 8 :]

    def chunk(view_index):
        view = doc["bufferViews"][view_index]
        start = view.get("byteOffset", 0)
        return data[start : start + view["byteLength"]]

    def values(accessor_index, kind, width):
        acc = doc["accessors"][accessor_index]
        view = doc["bufferViews"][acc["bufferView"]]
        start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        return np.frombuffer(data, kind, acc["count"] * width, start).reshape(-1, width)

    part = doc["meshes"][0]["primitives"][0]
    pos = values(part["attributes"]["POSITION"], "<f4", 3).astype(float)
    uv = values(part["attributes"]["TEXCOORD_0"], "<f4", 2).astype(float)
    index_kind = {5121: "u1", 5123: "<u2", 5125: "<u4"}[
        doc["accessors"][part["indices"]]["componentType"]
    ]
    tri = values(part["indices"], index_kind, 1).reshape(-1, 3).astype(int)
    texture = doc["materials"][part["material"]]["pbrMetallicRoughness"][
        "baseColorTexture"
    ]
    image = doc["images"][doc["textures"][texture["index"]]["source"]]
    paint = np.asarray(
        Image.open(io.BytesIO(chunk(image["bufferView"]))).convert("RGB")
    )

    size = pos.max(0) - pos.min(0)
    along, across = (
        (2, 0) if size[2] >= size[0] else (0, 2)
    )  # y is up in the model file
    middle = (pos.max(0) + pos.min(0)) / 2
    shape = (
        np.stack(
            [
                middle[along] - pos[:, along],  # the model file faces the other way:
                middle[across] - pos[:, across],  # turned half round, not mirrored
                pos[:, 1] - pos[:, 1].min(),
            ],
            axis=1,
        )
        / size[along]
    )

    cells = np.floor(shape * BUS_MODEL_CELLS).astype(int)
    _, group = np.unique(cells, axis=0, return_inverse=True)
    group = group.reshape(-1)
    count = np.bincount(group)
    corners = np.stack(
        [np.bincount(group, shape[:, k]) / count for k in range(3)], axis=1
    )

    centre_uv = uv[tri].mean(axis=1) % 1.0
    px = np.minimum((centre_uv[:, 0] * paint.shape[1]).astype(int), paint.shape[1] - 1)
    py = np.minimum((centre_uv[:, 1] * paint.shape[0]).astype(int), paint.shape[0] - 1)
    colour = paint[py, px].astype(float)

    faces, seen = [], set()
    for (a, b, c), rgb in zip(group[tri], colour):
        if a == b or b == c or a == c:
            continue
        name = tuple(sorted((int(a), int(b), int(c))))
        if name in seen:
            continue
        seen.add(name)
        normal = np.cross(corners[b] - corners[a], corners[c] - corners[a])
        length = np.linalg.norm(normal)
        light = 0.62 + 0.38 * (
            abs(normal[2]) / length if length else 0
        )  # lit from above
        r, g, bl = (int(min(255, v * light)) for v in rgb)
        faces += [int(a), int(b), int(c), (r << 16) | (g << 8) | bl]
    print(f"bus model: {len(tri)} triangles in the file, {len(faces) // 4} drawn")
    return {
        "credit": BUS_MODEL_CREDIT,
        "v": [int(round(v * 1000)) for v in corners.reshape(-1)],
        "t": faces,
    }


PEER_LINES = PIPE / "evidence" / "tables" / "peer_city_lines.json"


def peer_layer():
    """The bus lines of the four peer cities, in metres from the middle of each network, each shape with the
    public code of the line it draws (Q-188); layout only."""
    if not PEER_LINES.is_file():
        print("no peer city lines file: the other cities are shown by name only")
        return None
    cities = json.loads(PEER_LINES.read_text(encoding="utf-8"))
    out = {}
    for city in [r["city"] for r in peers]:
        if city not in cities:
            continue
        lon0, lat0 = cities[city]["centre"]
        kx = math.cos(math.radians(lat0)) * 111_320
        out[city] = {
            "lines": [
                [
                    round(v)
                    for i in range(0, len(line), 2)
                    for v in ((line[i] - lon0) * kx, (line[i + 1] - lat0) * 110_540)
                ]
                for line in cities[city]["lines"]
            ],
            "codes": cities[city]["line_codes"],
        }
    return out


def peer_years():
    out = {}
    for r in peer_line_years:
        out.setdefault(r["city"], {})[r["line"]] = int(r["conversion_year"])
    return out


pack = {
    "peers": peer_layer(),
    "peer_path": [
        {
            "city": r["city"],
            "year": int(r["year"]),
            "ze_share_pct": r["ze_share_pct"],
            "lines_converted": None
            if r["lines_converted"] is None
            else int(r["lines_converted"]),
            "tag": r["tag"],
            "note": r["note"],
        }
        for r in peer_transition
    ],
    "peer_years": peer_years(),
    # Madrid's zero-emission share at each year-end up to the base year (EMT's fleet records), for the
    # transition chart of the BI page beside File 4 and File 1 (D-070)
    "hist": [
        {
            "year": int(r["year"]),
            "ze_share_pct": r["ze_share_pct"],
            "ze_net_added": r["ze_net_added"]
            if r["ze_net_added"] == r["ze_net_added"]
            else None,
        }
        for r in table(HAND / "fleet_history.csv")
    ],
    # the BI page's message on the pace (D-077): electric buses added each year in place of gas buses,
    # under S0 and S1 (the NB2b ledger) and on the 2032 path (path_2032.py), against EMT's best year
    "pace": {
        "ledger": [
            {
                "year": int(r["year"]),
                "scenario": int(r["scenario"]),
                "ze_added": r["ze_added"],
            }
            for r in table(HAND / "fleet_ledger_capex.csv")
        ],
        "best_rate": best_rate,
        "best_rate_year": best_rate_year,
    },
    # the 2032 path year by year (path_2032.py): the third line on the BI page's share and investment
    # charts, labelled as roadmap analysis, not File 4 (D-077)
    "path32": [
        {
            "year": int(r["year"]),
            "ze_added": r["ze_added"],
            "ze_share_pct": r["ze_share_pct"],
            "capex_meur": r["capex_meur"],
        }
        for r in table(HAND / "path_2032_by_year.csv")
    ],
    "busm": bus_model(),
    "map": map_layer(),
    "file1": file1,
    "file2": file2,
    "file3": file3,
    "file4": file4,
    "proxy": dict(proxy_fields),
    "conn": {k: v["connection_basis"] for k, v in depots_model.items()},
    "years": YEARS,
    "brief": {
        "charger_kw": SETTINGS["CHARGER_KW"],
        "window": list(SETTINGS["CHARGE_WINDOW"]),
    },
    "sim": {
        "shapes": shapes,
        "lines": sim_lines,
        "tech": tech,
        "depots": {
            d["depot_name"]: [
                int(round(v)) for v in proj(d["latitude"], d["longitude"])
            ]
            for d in file3
        },
        "depot_names": depot_names,
        "duties": duties,
        "case": CASE,
        "short": short,
        "moved": moved,
        "load_steps": steps,
        "depot_load": depot_load,
        "recut": recut,
        "works": works,
        "grid": grid,
        "summary": sim_summary,
    },
}


def write_pages():
    """Fill the template and write the story page and the BI page. build_pptx.py runs this file without
    calling it, to read TEXT and the pack (T-062): the pitch deck says the same values as the page."""
    page = TEMPLATE.read_text(encoding="utf-8")
    missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", page)) - set(TEXT))
    if missing:
        raise SystemExit(f"template placeholders with no value: {missing}")
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: TEXT[m.group(1)], page)
    page = page.replace(
        "__PACK__",
        json.dumps(pack, ensure_ascii=False, separators=(",", ":")).replace(
            "</", "<\\/"
        ),
    )
    # the story page carries no appendix (D-078): the four views, where the numbers come from, the topics, how
    # they connect and the four files are on the BI page (Deliverable 3), so they leave the story page, with
    # the parts only the BI page shows, the section bar and the appendix link; each chapter keeps its source line
    STORY_CUT = (
        "answer",
        "appendix-top",
        "topic-lines",
        "topic-depots",
        "topic-plan",
        "topic-benchmark",
        "connections",
        "view-i",
        "view-ii",
        "view-iii",
        "msg-pace",
        "view-iv",
        "files",
    )
    story_page = page
    for part in STORY_CUT:
        story_page, n_cut = re.subn(
            rf'\n<section class="[^"]*" id="{part}".*?\n</section>\n',
            "\n",
            story_page,
            count=1,
            flags=re.S,
        )
        if n_cut != 1:
            raise SystemExit(
                f"the template has no section {part} to leave off the story page"
            )
    story_page, n_nav = re.subn(
        r'\n<nav class="nav".*?</nav>\n', "\n", story_page, count=1, flags=re.S
    )
    story_page, n_link = re.subn(
        r'\s*<a class="down story-only" href="#appendix-top" id="appendix">.*?</a>',
        "",
        story_page,
        count=1,
    )
    # the link to the four files belongs to the BI page, where the files are (T-061)
    story_page, n_files_link = re.subn(
        r'\s*<a class="down bi-only" href="#files">.*?</a>', "", story_page, count=1
    )
    if (n_nav, n_link, n_files_link) != (1, 1, 1):
        raise SystemExit(
            "the template has no section bar, appendix link or files link to leave off the story page"
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(story_page, encoding="utf-8")
    bi_page, n_title = re.subn(
        r"<title>.*?</title>", f"<title>{BI_TITLE}</title>", page, count=1
    )
    bi_page, n_body = re.subn(r"<body>", '<body class="appendix bi">', bi_page, count=1)
    # the BI page reads top to bottom (D-077): the answer and the five messages first, then the simulation
    # as "Explore it yourself", then the four files, closed until opened
    stage_part = re.search(r'<section id="stage".*?\n</section>\n', bi_page, flags=re.S)
    n_files = bi_page.count('<section class="sec" id="files">')
    if (n_title, n_body, n_files) != (1, 1, 1) or not stage_part:
        raise SystemExit(
            "the template has no <title>, <body>, stage or files part for the BI page"
        )
    bi_page = bi_page.replace(stage_part.group(0), "", 1).replace(
        '<section class="sec" id="files">',
        stage_part.group(0) + '\n<section class="sec" id="files">',
        1,
    )
    bi_page = bi_page.replace("<details open><summary>File_", "<details><summary>File_")
    # message 5, the method travels (view (iii)), comes after message 4 (view (iv)) on the BI page
    view_three = re.search(
        r'<section class="sec view" id="view-iii">.*?\n</section>\n',
        bi_page,
        flags=re.S,
    )
    view_four = re.search(
        r'<section class="sec view" id="view-iv">.*?\n</section>\n', bi_page, flags=re.S
    )
    if not (view_three and view_four):
        raise SystemExit("the template has no view (iii) or view (iv) for the BI page")
    bi_page = bi_page.replace(view_three.group(0), "", 1).replace(
        view_four.group(0), view_four.group(0) + "\n" + view_three.group(0), 1
    )
    OUT_BI.write_text(bi_page, encoding="utf-8")

    print(
        f"lines {len(file2)} | shapes {len(shapes)} | duties {len(duties)} | load steps {len(steps)}"
    )
    print(f"short duties by scenario-year: { {k: len(v) for k, v in short.items()} }")
    print(
        f"lines at a temporary depot by scenario-year: { {k: len(v) for k, v in moved.items()} }"
    )
    print(
        f"lines without a shape: {[lid for lid, s in sim_lines.items() if not s['sh']]}"
    )
    print(
        f"wrote {OUT.relative_to(ROOT).as_posix()} ({OUT.stat().st_size / 1e6:.2f} MB)"
    )
    print(
        f"wrote {OUT_BI.relative_to(ROOT).as_posix()} ({OUT_BI.stat().st_size / 1e6:.2f} MB)"
    )


if __name__ == "__main__":
    write_pages()
