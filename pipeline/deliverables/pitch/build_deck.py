"""Build the five-minute pitch deck as one self-contained HTML file, and its speaking outline.

Every number on a slide, in the speaker notes and in the outline is read from Files 1-4, the
analysis tables in pipeline/analysis/handoff/ or frozen_results.csv. The deck only formats
values (rounding, thousands separators, M EUR); it does not add, count or divide them.

Writes:
    pipeline/deliverables/pitch/pitch_deck.html     the slides (arrow keys move, N shows the notes)
    pipeline/deliverables/pitch/pitch_outline.md    the same slides as a speaking outline
    pipeline/deliverables/pitch/presentation_guidelines.md   how to run the page and the deck

Run: pipeline/.venv/Scripts/python.exe -I pipeline/deliverables/pitch/build_deck.py
"""

import ast
import base64
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.common.tables import read_table

FILES = ROOT / "pipeline" / "analysis" / "files"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"

f1 = read_table(FILES / "File_1.csv", keep_default_na=False)
f2 = read_table(FILES / "File_2.csv")
f3 = read_table(FILES / "File_3.csv")
frozen = read_table(HANDOFF / "frozen_results.csv")
ledger = read_table(HANDOFF / "fleet_ledger_capex.csv")
recut = read_table(HANDOFF / "duty_recut_by_year.csv")
works_plan = read_table(HANDOFF / "depot_works_summary.csv")
works_levels = read_table(HANDOFF / "depot_works_levels.csv")
mc = read_table(HANDOFF / "roadmap_mc_bands.csv", index_col=0)
sweeps = read_table(HANDOFF / "roadmap_sweeps.csv")
life = read_table(HANDOFF / "roadmap_bus_life_retest.csv")
tests = read_table(HANDOFF / "roadmap_assumption_tests.csv")
sim = read_table(HANDOFF / "sim" / "sim_summary.csv")
first_over = read_table(HANDOFF / "sim" / "first_year_over_connection.csv")
battery = read_table(HANDOFF / "sim" / "duty_battery.csv")
peers_run = read_table(HANDOFF / "peer_run_summary.csv")


# ---------- reading one value ----------
def one(frame, what):
    """The single row of `frame`; stop if there is not exactly one."""
    if len(frame) != 1:
        raise SystemExit(f"Expected one row for {what}, found {len(frame)}")
    return frame.iloc[0]


def fz(name):
    """A value of frozen_results.csv, by its name."""
    return one(frozen[frozen["name"] == name], f"frozen result '{name}'")["value"]


def num(name):
    return float(fz(name))


# ---------- formatting only ----------
def n0(v):
    return f"{float(v):,.0f}"


def n1(v):
    return f"{float(v):,.1f}"


def n2(v):
    return f"{float(v):,.2f}"


def meur(eur, digits=1):
    """A euro amount written in M EUR (the V-16 check reads the M scale)."""
    return f"{float(eur) / 1e6:,.{digits}f} M€"


def thousand(v):
    """A value written in thousands (the V-16 check reads the thousand scale)."""
    return f"{float(v) / 1e3:,.0f} thousand"


def share(v):
    """A share between 0 and 1 written as a percentage."""
    return f"{float(v) * 100:.0f}%"


def signed(v):
    """A whole number with a true minus sign, so the number is still read and checked."""
    v = float(v)
    return f"−{abs(v):,.0f}" if v < 0 else f"{v:,.0f}"


# ---------- the values the slides show ----------
madrid = one(f1[f1["city"] == "Madrid"], "Madrid in File_1")
peers = f1[f1["city"] != "Madrid"]
opp_lines = f2[f2["charging_strategy"] == "Opportunity"]

s1 = ledger[ledger["scenario"] == 1].set_index("year")
plan_years = [y for y in s1.index if s1.loc[y, "ze_added"] > 0]

delivery = one(
    tests[tests["variable"] == "delivery capacity for the earliest credible year"],
    "the delivery capacity test",
)
year_at_rate = ast.literal_eval(
    delivery["value_tested"]
)  # {buses a year: year of 100 %}
best_rate = max(year_at_rate)  # the top rate tested: EMT's best delivery year
credible_year = year_at_rate[best_rate]

recut_2030 = {
    k: int(v)  # counts and a year, read as whole numbers
    for k, v in one(
        recut[(recut["scenario"] == 1) & (recut["year"] == 2030)], "recut S1 2030"
    )[
        [
            "year",
            "electric_duties_timetable",
            "duties_short_timetable",
            "electric_duties_recut",
            "duties_short_recut",
        ]
    ].items()
}
short_rows = battery[(battery["scenario"] == 1) & (battery["flag"] == "short")]
short_one = short_rows.iloc[0] if len(short_rows) else None
replay_short_max = num("replay: S1 duties short, most in one year")
replay_ok_years = num("replay: S1 years with 0 duties short (re-cut, depot works)")
if short_one is None:
    # Solved: the day replay on the re-cut duties and the works moves has no short duty.
    replay_stat = (
        f'<div class="stat good"><b>{n0(replay_short_max)}</b><span>duties short in every year '
        f"of the 2030 path (S1), {n0(replay_ok_years)} of {n0(battery.loc[battery['scenario'] == 1, 'year'].nunique())} years, in the day replay "
        f"on the re-cut duties, also while lines park at a temporary depot during works</span></div>"
    )
    replay_note = (
        f"Then we replayed the day for every year of the 2030 path, with the re-cut duties and the depot works moves: "
        f"{n0(replay_short_max)} duties run short in every year, also at the temporary depots."
    )
else:
    replay_stat = (
        f'<div class="stat warn"><b>{n0(replay_short_max)}</b><span>duties short in {short_one["year"]}, '
        f"while line {short_one['line_id']} parks at {short_one['depot_name']} during works: "
        f"{n2(short_one['shortfall_kwh'])} kWh each. Still open</span></div>"
    )
    replay_note = (
        f"One gap is left: in {short_one['year']}, {n0(replay_short_max)} duties of line {short_one['line_id']} "
        f"parked at {short_one['depot_name']} during works miss by {n2(short_one['shortfall_kwh'])} kWh each. "
        f"We report it, we do not hide it."
    )

sim_2030 = sim[(sim["scenario"] == 1) & (sim["year"] == 2030)].set_index("depot_name")
over_s1 = first_over[first_over["scenario"] == "S1"].set_index("depot")

plan_rows = works_plan[works_plan["is_plan"]].set_index("year")
plan_level = num("depot works plan level (D-042)")
unphased = works_levels[
    (works_levels["scenario"] == 1)
    & works_levels["level_role"].str.startswith("not phased")
    & ~works_levels["all_targets_met"]
]
phased_same_years = works_levels[
    (works_levels["scenario"] == 1)
    & works_levels["is_plan"]
    & works_levels["year"].isin(unphased["year"])
]
unphased_level = unphased["places_lost_share"].iloc[0]
# Sites out of service with La Elipa's rebuild counted (depot_works_summary.csv, plan rows).
most_sites = plan_rows["n_sites_under_works_with_la_elipa"].max()
most_sites_years = [
    int(y)
    for y in plan_rows.index
    if plan_rows.loc[y, "n_sites_under_works_with_la_elipa"] == most_sites
]
elipa_years = [
    int(y) for y in plan_rows.index if plan_rows.loc[y, "la_elipa_closed_for_rebuild"]
]

life_used = one(life[life["used"]], "the bus life used")
life_15 = one(life[life["life_years"] == 15], "bus life 15 years")
life_18 = one(life[life["life_years"] == 18], "bus life 18 years")
premium_band = mc.loc["premium_eur_t"]
mc_share = mc[
    mc["share_Critical"].notna()
]  # the rows with the share of draws per status
reinf = sweeps[sweeps["sweep"] == "reinforcement year"].set_index("value")
late_avoided = reinf.loc["2029", "s1_avoided_kt"]

x365 = one(peers_run[peers_run["city"] == "Madrid"], "Madrid in peer_run_summary")[
    "ratio_x365"
]

order = list(f3.sort_values(["conversion_year", "peak_mw_managed"])["depot_name"])


# ---------- drawing helpers ----------
def img(name, x, y, w, h, out_w):
    """A crop of a 1440x900 capture, shown out_w pixels wide."""
    data = base64.b64encode((HERE / "img" / name).read_bytes()).decode()
    k = out_w / w
    return (
        f'<div class="shot" style="width:{out_w}px;height:{h * k:.0f}px;'
        f"background-image:url(data:image/png;base64,{data});"
        f'background-size:{1440 * k:.0f}px {900 * k:.0f}px;background-position:-{x * k:.0f}px -{y * k:.0f}px"></div>'
    )


def chip(status):
    mark = "✓" if status == "Ready" else "!"
    return f"<span class='chip {status.lower()}'>{mark} {status}</span>"


def check_row(ok, text):
    """ok: True (a test that holds), False (one that fails) or None (a fact, not a test)."""
    cls, mark = {True: ("ok", "✓"), False: ("no", "!"), None: ("info", "·")}[ok]
    return f"<li class='{cls}'><i>{mark}</i><span>{text}</span></li>"


# ---------- slide 3: depot table ----------
depot_rows = ""
for d in order:
    r = one(f3[f3["depot_name"] == d], f"{d} in File_3")
    over = over_s1.loc[d, "first_year_over_managed"]
    over_txt = f"{over:.0f}" if over == over else "never"
    depot_rows += (
        f"<tr><td>{d}</td><td class='n'>{r['conversion_year']}</td>"
        f"<td class='n'>{n1(r['peak_mw_unmanaged'])}</td>"
        f"<td class='n'><b>{n1(r['peak_mw_managed'])}</b></td>"
        f"<td class='n'>{r['connection_mw_estimate']:g}"
        + (" <small>planned</small>" if r["connection_evidence"] == "Estimated" else "")
        + f"</td><td>{chip(r['readiness_status'])}</td>"
        f"<td class='n'>{share(mc_share.loc[d, 'share_Critical'])}</td>"
        f"<td class='n'>{over_txt}</td></tr>"
    )

# ---------- slide 4: buses per year ----------
W, H, L, B, T = 620, 380, 50, 44, 26
ymax = 550
bw, gap = 66, 24


def ys(v):
    """Chart geometry: the y pixel of a bar height."""
    return H - B - (H - B - T) * v / ymax


PR = L + 22 + 5 * bw + 4 * gap + 10
buys = [int(s1.loc[y, "ze_added"]) for y in plan_years]
svg = [
    f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
    f'aria-label="Electric buses S1 buys each year: {", ".join(map(str, buys))}; EMT best year {best_rate}">'
]
for v in (0, 100, 200, 300, 400, 500):
    svg.append(
        f'<line x1="{L}" x2="{PR}" y1="{ys(v):.1f}" y2="{ys(v):.1f}" class="grid"/>'
        f'<text x="{L - 8}" y="{ys(v) + 4:.1f}" class="tick" text-anchor="end">{v}</text>'
    )
for i, (y, v) in enumerate(zip(plan_years, buys)):
    x = L + 22 + i * (bw + gap)
    svg.append(
        f'<path d="M{x},{ys(0):.1f} V{ys(v) + 4:.1f} q0,-4 4,-4 H{x + bw - 4} q4,0 4,4 V{ys(0):.1f} Z" '
        f'class="{"bar over" if v > best_rate else "bar"}"/>'
        f'<text x="{x + bw / 2}" y="{ys(v) - 8:.1f}" class="val" text-anchor="middle">{v}</text>'
        f'<text x="{x + bw / 2}" y="{H - B + 20}" class="tick" text-anchor="middle">{y}</text>'
    )
svg.append(
    f'<line x1="{L}" x2="{PR}" y1="{ys(best_rate):.1f}" y2="{ys(best_rate):.1f}" class="ref"/>'
    f'<text x="{PR + 8}" y="{ys(best_rate) - 3:.1f}" class="reflab">EMT best</text>'
    f'<text x="{PR + 8}" y="{ys(best_rate) + 15:.1f}" class="reflab">year: {best_rate}</text></svg>'
)
chart4 = "".join(svg)

rate_rows = "".join(
    f"<tr><td>{'<b>' if rate == best_rate else ''}{rate}{' (best year)</b>' if rate == best_rate else ''}</td>"
    f"<td class='n'>{'<b>' if rate == best_rate else ''}{year}{'</b>' if rate == best_rate else ''}</td></tr>"
    for rate, year in sorted(year_at_rate.items(), reverse=True)[:3]
)
peer_rows = "".join(
    f"<tr><td>{r['city']}</td><td class='n'>{n1(r['ze_share_pct'])}%</td>"
    f"<td class='n'>{r['ze_target_year'] or 'none'}</td></tr>"
    for _, r in peers.iterrows()
)

# ---------- slide 5: works phasing ----------
works_rows = ""
for label, frame in (
    (f"Phased: at most {share(plan_level)} of places", phased_same_years),
    (f"Not phased: {share(unphased_level)} in one go", unphased),
):
    for _, r in frame.sort_values("year").iterrows():
        bad = not r["all_targets_met"]
        works_rows += (
            f"<tr class='{'bad' if bad else ''}'><td>{label}</td><td class='n'>{r['year']}</td>"
            f"<td class='n'>{n1(r['buses_usable_pct'])}%</td>"
            f"<td class='n'>{n1(r['displaced_placed_pct'])}%</td>"
            f"<td class='n'>{n1(r['trips_covered_pct'])}%</td>"
            f"<td class='n'>{r['buses_unplaced']}</td></tr>"
        )
        label = ""

# ---------- slide 7: investment by year ----------
inv_rows = ""
for y in plan_years:
    r = s1.loc[y]
    works_at = plan_rows.loc[y, "depots_under_works"] if y in plan_rows.index else ""
    works_at = ", ".join(str(works_at).split(";")) if works_at == works_at else "none"
    inv_rows += (
        f"<tr><td>{y}</td><td>{works_at}</td>"
        f"<td class='n'>{n1(r['grid_mw']) if r['grid_mw'] else '-'}</td>"
        f"<td class='n'>{r['ze_added']}</td>"
        f"<td class='n'>{meur(r['bus_eur'])}</td>"
        f"<td class='n'>{meur(r['charger_eur'])}</td>"
        f"<td class='n'>{meur(r['works_eur']) if r['works_eur'] else '-'}</td>"
        f"<td class='n'>{meur(r['grid_eur']) if r['grid_eur'] else '-'}</td>"
        f"<td class='n'><b>{n1(r['capex_meur'])} M€</b></td></tr>"
    )

sanch_committed = sim_2030.loc["Sanchinarro", "connection_mw_committed"]
sanch_need = one(f3[f3["depot_name"] == "Sanchinarro"], "Sanchinarro")[
    "peak_mw_managed"
]

MAP = dict(x=16, y=90, w=1054, h=628)

# ---------- the slides, in the order of the story page (D-056) ----------
paths = read_table(HANDOFF / "path_2032_summary.csv")
p_s0 = one(paths[paths["path"] == "S0"], "S0 in path_2032_summary")
p_s1 = one(paths[paths["path"] == "S1"], "S1 in path_2032_summary")
p_32 = one(
    paths[paths["path"].str.startswith("2032")], "the 2032 path in path_2032_summary"
)
s1_year = int(num("S1 first year at 100 % zero-emission"))
recut_s1 = one(
    recut[(recut["scenario"] == 1) & (recut["year"] == s1_year)],
    "the re-cut in S1's last year",
)
critical = list(f3.loc[f3["readiness_status"] == "Critical", "depot_name"])
depot_rows = "".join(
    f"<tr><td>{r.depot_name}</td><td class='n'>{n1(r.connection_mw_estimate)}{'*' if r.connection_evidence != 'Evidenced' else ''}</td>"
    f"<td class='n'>{n1(r.peak_mw_unmanaged)}</td><td class='n'>{n1(r.peak_mw_managed)}</td><td>{chip(r.readiness_status)}</td></tr>"
    for r in f3.itertuples()
)
pace_rows = "".join(
    f"<tr><td class='n'>{rate}</td><td class='n'>{year_at_rate[rate]}</td></tr>"
    for rate in sorted(year_at_rate, reverse=True)
)
path_cells = [
    ("First year at 100%", lambda p: str(int(p["first_year_100_pct"]))),
    ("Most buses added in one year", lambda p: n0(p["buses_a_year_at_most"])),
    ("Cost 2026-2035", lambda p: f"{n1(p['capex_meur'])} M€"),
    ("Highest single year", lambda p: f"{n1(p['highest_year_meur'])} M€"),
    ("CO2 avoided", lambda p: thousand(p["co2_avoided_t"]) + " t"),
    ("Cost per tonne of CO2", lambda p: f"{n0(p['eur_per_t'])} €"),
    ("Gas buses written off early", lambda p: f"{n1(p['early_value_meur'])} M€"),
]
path_rows = "".join(
    f"<tr><td>{name}</td><td class='n'>{cell(p_s0)}</td><td class='n'><b>{cell(p_32)}</b></td><td class='n'>{cell(p_s1)}</td></tr>"
    for name, cell in path_cells
)
peer_rows = "".join(
    f"<tr><td>{r.city}</td><td class='n'>{n1(r.ze_share_pct)}%</td><td class='n'>{r.ze_target_year or 'no dated target'}</td></tr>"
    for r in f1.itertuples()
)
LIMITS = (
    f"The {credible_year} path uses the ledger of NB2b at {best_rate} buses a year; its CO2 is interpolated and its "
    f"depot works and grid are timed as in the {s1_year} scenario."
)

slides = [
    dict(
        time="0:00-0:25",
        kicker="The answer",
        title="The answer",
        serves="Path",
        cls="title",
        page="The opening and the first chapter: one bus, the city, the answer",
        screen=(
            f"Zero-emission by {credible_year}. Three figures: {credible_year} at {best_rate} buses a year; "
            f"{n1(p_32['capex_meur'])} M€ over ten years, against {n1(p_s1['capex_meur'])} M€ for {s1_year} and "
            f"{n1(p_s0['capex_meur'])} M€ for today's pace; {n0(num('managed peak, all depots'))} MW of managed depot need "
            f"with {n0(num('depots rated Critical'))} of {n0(num('depots'))} depots Critical."
        ),
        body=f"""
<h1>Zero-emission by <em>{credible_year}</em></h1>
<p class="lede">Madrid asked whether every bus can be zero-emission by {s1_year}. Technically yes. Credibly, {credible_year}:
a pace EMT has already delivered, time for the grid works, and the same money.</p>
<div class="tiles">
  <div class="tile"><b>{credible_year}</b><span>the last gas bus leaves, at {best_rate} electric buses a year, EMT's best year</span></div>
  <div class="tile"><b>{n1(p_32["capex_meur"])} <small>M€</small></b><span>over ten years; {s1_year} costs {n1(p_s1["capex_meur"])} M€ and today's pace {n1(p_s0["capex_meur"])} M€</span></div>
  <div class="tile"><b>{n0(num("managed peak, all depots"))} MW</b><span>depot need with managed charging; {n0(num("depots rated Critical"))} of {n0(num("depots"))} depots cannot take it today</span></div>
</div>""",
        notes=[
            f"This is one bus in Madrid. EMT runs {n0(madrid['fleet_total'])}.",
            f"Can every one be zero-emission by {s1_year}? Technically yes. Credibly, {credible_year}.",
            "It costs the same as going faster and the same as today's pace. Three things explain it.",
        ],
    ),
    dict(
        time="0:25-1:05",
        kicker="1 · The bus",
        title="Range is not the limit",
        serves="Evidence",
        cls="",
        page="Chapter 'The bus': the bus and its battery through the day",
        screen=(
            f"{n0(recut_s1['duties_short_timetable'])} of {n0(recut_s1['electric_duties_timetable'])} electric duties run short as "
            f"timetabled in {s1_year}; {n0(recut_s1['duties_short_recut'])} after the re-cut, with {n0(recut_s1['extra_buses'])} buses already in the fleet."
        ),
        body=f"""
<h2>Range is not the limit</h2>
<p class="sub">One real weekday, every bus followed through its day</p>
<div class="tiles">
  <div class="tile"><b>{n0(recut_s1["duties_short_timetable"])}</b><span>of {n0(recut_s1["electric_duties_timetable"])} electric duties run out of battery as timetabled, in {s1_year}</span></div>
  <div class="tile"><b>{n0(recut_s1["duties_short_recut"])}</b><span>after trips are moved between buses of the same line</span></div>
  <div class="tile"><b>{n0(recut_s1["extra_buses"])}</b><span>buses needed for that, taken from the buses already in the fleet</span></div>
</div>""",
        notes=[
            "We rebuilt a real weekday from EMT's timetable and followed every bus.",
            f"{n0(recut_s1['duties_short_timetable'])} of {n0(recut_s1['electric_duties_timetable'])} run out of battery.",
            f"Move trips between buses of the same line and {n0(recut_s1['duties_short_recut'])} do, with {n0(recut_s1['extra_buses'])} buses already in the fleet.",
            "Range is not the limit.",
        ],
    ),
    dict(
        time="1:05-2:05",
        kicker="2 · The depots",
        title="Depot power is the limit",
        serves="Evidence, conditions, investment",
        cls="",
        page="Chapter 'The depots': today, all at once, managed, reinforced",
        screen=(
            "The five depots: connection today, need if every bus plugs in at once, need with managed charging, status. "
            f"Grid reinforcement: {n1(p_32['grid_meur'])} M€ of the total."
        ),
        body=f"""
<h2>Depot power is the limit</h2>
<div class="cols c64">
  <div><table class="t"><tr><th>Depot</th><th class="n">Connection today, MW</th><th class="n">All at once, MW</th><th class="n">Managed, MW</th><th>Status</th></tr>
  {depot_rows}</table><p class="note">* La Elipa: its planned substation, an estimate. The others are contracted power, a billing limit.</p></div>
  <div class="stack">
    <div class="stat"><b>{n0(num("managed peak, all depots"))} MW</b><span>the whole city with managed charging: a software decision</span></div>
    <div class="stat warn"><b>{n0(num("depots rated Critical"))} of {n0(num("depots"))}</b><span>depots still short: {", ".join(critical)}</span></div>
    <div class="stat good"><b>{n1(p_32["grid_meur"])} M€</b><span>to reinforce them. Cheap, but slow: so it comes first</span></div>
  </div>
</div>""",
        notes=[
            "At night the bus goes home. This is the power each depot has today.",
            "If every bus plugs in when it gets home, every depot is far over its connection.",
            f"Managed charging, which is software, brings the city to {n0(num('managed peak, all depots'))} MW.",
            f"{n0(num('depots rated Critical'))} depots are still short. Reinforcing them is {n1(p_32['grid_meur'])} M€. It is cheap. It is slow. So it comes first.",
            "If asked: the connection is contracted power from EMT's February 2025 electricity tender, a billing limit and not cable capacity.",
        ],
    ),
    dict(
        time="2:05-2:50",
        kicker="3 · The plan",
        title=f"Why {credible_year}",
        serves="Path, conditions",
        cls="",
        page="Chapter 'The plan': the decade plays, depots and their lines turn green",
        screen=(
            f"Electric buses the {s1_year} scenario buys each year: {', '.join(map(str, buys))}; EMT's best year {best_rate}. "
            "The year of 100% at each delivery rate."
        ),
        body=f"""
<h2>Why {credible_year}</h2>
<div class="cols">
  <div class="stack">
    <div class="stat warn"><b>{max(buys)}</b><span>electric buses in one year: what {s1_year} needs ({", ".join(map(str, buys))} over the five years)</span></div>
    <div class="stat"><b>{best_rate}</b><span>EMT's best delivery year so far</span></div>
    <div class="stat good"><b>{credible_year}</b><span>the last gas bus leaves at that pace</span></div>
  </div>
  <div><table class="t"><tr><th class="n">Electric buses a year</th><th class="n">Year of 100%</th></tr>{pace_rows}</table>
  <p class="note">Depots convert one at a time, with works phased so every bus stays in service.</p></div>
</div>""",
        notes=[
            "Depots convert one at a time, with the works phased, and every bus stays in service.",
            f"{s1_year} would need {max(buys)} buses in one year. EMT's best year is {best_rate}.",
            f"At that pace the last gas bus leaves in {credible_year}.",
        ],
    ),
    dict(
        time="2:50-3:30",
        kicker="The cost",
        title="What it costs",
        serves="Investment",
        cls="",
        page="Chapter 'The cost'",
        screen=(
            "Today's pace, the recommended path and the brief's scenario side by side: year of 100%, cost, highest year, "
            "CO2 avoided, cost per tonne, gas buses written off. " + LIMITS
        ),
        body=f"""
<h2>The same money, at a pace EMT can deliver</h2>
<table class="t"><tr><th></th><th class="n">Today's pace</th><th class="n">Our path, {best_rate} a year</th><th class="n">100% by {s1_year}</th></tr>{path_rows}</table>
<p class="note">Buses {n1(p_32["bus_meur"])} M€, depot works {n1(p_32["works_meur"])} M€, chargers {n1(p_32["charger_meur"])} M€, grid {n1(p_32["grid_meur"])} M€. {LIMITS}</p>""",
        notes=[
            f"{n1(p_32['capex_meur'])} M€ over ten years. The same as {s1_year}, the same as today's pace: only when it is spent changes.",
            f"Our path's highest year is {n1(p_32['highest_year_meur'])} M€, against {n1(p_s1['highest_year_meur'])} M€ for {s1_year}.",
            f"It avoids {thousand(p_32['co2_avoided_t'])} tonnes of CO2, against {thousand(p_s0['co2_avoided_t'])} at today's pace, at {n0(p_32['eur_per_t'])} € a tonne against {n0(p_s0['eur_per_t'])} €.",
            f"If asked: {LIMITS}",
        ],
    ),
    dict(
        time="3:30-4:00",
        kicker="Trust",
        title="Can you trust it",
        serves="Assumptions",
        cls="",
        page="Chapter 'Trust': the ticks and crosses",
        screen="What was checked: the cross-checks between the four files, the assumptions register, the three tests that failed and what each changed, and the day replay.",
        body=f"""
<h2>Three tests failed, and each one changed the plan</h2>
<ul class="checks">
  {check_row(True, f"<b>{n0(num('NB4 cross-checks that pass'))} cross-checks</b> between the four files pass")}
  {check_row(True, "<b>Every assumption</b> in the register is tested or decided; none is open")}
  {check_row(False, "<b>Runs to the depot were left out.</b> With them more buses go over range, so the trips were re-cut")}
  {check_row(False, "<b>Solar the same every night.</b> It is not, so the grid connection is still needed")}
  {check_row(False, "<b>One line's bus size rested on weak evidence.</b> Its tag was lowered")}
  {check_row(True, f"<b>Every bus replayed, every year:</b> no bus short in {n0(num('replay: S1 years with 0 duties short (re-cut, depot works)'))} years of the plan")}
</ul>
<p class="note">The one to watch is bus life: the cost comparison is reported as a range.</p>""",
        notes=[
            "Every assumption is in a register, and each one is tested or decided.",
            "Three tests failed, and each changed the plan: depot runs, solar, one line's evidence.",
            "Then every bus is replayed through its day in every year, and none runs short.",
            "The one to watch is bus life.",
        ],
    ),
    dict(
        time="4:00-4:25",
        kicker="Other cities",
        title="Does the method travel",
        serves="Evidence",
        cls="",
        page="Chapter 'Other cities': the method passes over four city maps",
        screen="Madrid and the four peer cities: zero-emission share today and target year. Only the timetable step ran on the other cities.",
        body=f"""
<h2>The same timetable step, four cities</h2>
<div class="cols">
  <div><table class="t"><tr><th>City</th><th class="n">Zero-emission today</th><th class="n">Target year</th></tr>{peer_rows}</table></div>
  <div><p class="lede">Nothing in the steps names Madrid. The timetable step ran on each city's own feed.
  For the depot and cost steps, a recipe lists what a city must supply: a timetable, its depots and their connections, its prices.</p></div>
</div>""",
        notes=[
            "The same timetable step ran on Helsinki, Berlin, Brussels and Paris.",
            "For the depot and cost steps a new city supplies its own inputs: a timetable, its depots and connections, its prices.",
        ],
    ),
    dict(
        time="4:25-5:00",
        kicker="Monday",
        title="What EMT does on Monday",
        serves="Investment, implementation",
        cls="",
        page="Chapter 'Monday', then the close on the bus",
        screen="Three actions: the grid request, the bus tender, managed charging.",
        body=f"""
<h2>What EMT does on Monday</h2>
<div class="three">
  <div><b>1 · The grid</b><span>Request reinforcement at {", ".join(critical)} this year. It sets the date.</span></div>
  <div><b>2 · The buses</b><span>Tender about {best_rate} electric buses a year.</span></div>
  <div><b>3 · The software</b><span>Managed charging at every depot, from the first electric bus.</span></div>
</div>
<p class="lede" style="margin-top:34px">Zero-emission by {credible_year}.</p>""",
        notes=[
            f"Request the {n0(num('depots rated Critical'))} connections this year.",
            f"Tender {best_rate} electric buses a year.",
            "Managed charging from the first bus.",
            f"Zero-emission by {credible_year}.",
        ],
    ),
]

sections = ""
for i, s in enumerate(slides, 1):
    notes = "".join(f"<li>{n}</li>" for n in s["notes"])
    sections += (
        f'<section class="slide {s["cls"]}" data-n="{i}"><div class="kick">{s["kicker"]}</div>{s["body"]}'
        f"<footer><span>EMT Madrid · every line, every depot, every kilowatt</span><span>{s['time']} · {i} / {len(slides)}</span></footer>"
        f'<aside class="notes"><b>Say</b><ul>{notes}</ul></aside></section>'
    )

CSS = """
:root{--bg:#F6F1E7;--panel:#EEE7D9;--line:#D6CCB9;--ink:#15130F;--soft:#4F493F;--mute:#7A7366;
 --c1:#1F8A4C;--c2:#C8372D;--c0:#8E877B;--good:#1F8A4C;--crit:#C8372D;--warn:#A9730C}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:#E9E2D3;color:var(--ink);color-scheme:light;
 font-family:"Segoe UI",system-ui,-apple-system,sans-serif;overflow:hidden}
#stage{position:absolute;left:50%;top:50%;width:1280px;height:720px;transform-origin:0 0}
.slide{position:absolute;inset:0;background:var(--bg);padding:44px 60px 54px;display:none;flex-direction:column}
.slide.on{display:flex}
h1,h2,.tile b,.stat b,.three b{font-family:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif;font-weight:600}
.kick{font-size:15px;letter-spacing:.14em;text-transform:uppercase;color:var(--mute);margin-bottom:10px}
h1{font-size:62px;line-height:1.04;margin:44px 0 20px;font-weight:700;text-wrap:balance}
h1 em{font-style:normal;color:var(--c1)}
h2{font-size:42px;line-height:1.08;margin:0 0 18px;font-weight:700}
.lede{font-size:22px;color:var(--soft);max-width:960px;margin:0 0 auto;line-height:1.4}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:28px}
.tile,.stat,.range,.three>div{background:var(--panel);border:1px solid var(--line);border-radius:10px}
.tile{padding:20px 22px}.tile b{display:block;font-size:46px;line-height:1.05}
.tile small,.stat small{font-size:.5em;color:var(--soft);font-weight:400}
.tile span{display:block;margin-top:8px;font-size:17px;color:var(--soft);line-height:1.35}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:38px;flex:1;min-height:0}
.cols.c64{grid-template-columns:620px 1fr}
.cols>div{min-width:0}.cols{align-items:center;padding-bottom:26px}
.shot{border-radius:10px;border:1px solid var(--line);background-repeat:no-repeat}
.cap,.note{font-size:15px;color:var(--soft);margin:10px 0 0;line-height:1.4}
.sub{font-size:17px;color:var(--soft);margin:0 0 12px;letter-spacing:.02em}
.stack{display:flex;flex-direction:column;gap:12px}
.stat{padding:12px 18px;display:grid;grid-template-columns:150px 1fr;gap:14px;align-items:center}
.stat b{font-size:36px;line-height:1}.stat span{font-size:16px;color:var(--soft);line-height:1.35}
.stat.warn{border-color:#C9A46A}.stat.warn b{color:var(--warn)}.stat.good b{color:var(--good)}
table.t{border-collapse:collapse;width:100%;font-size:18px}
.t th{font-weight:600;color:var(--soft);font-size:13px;text-align:left;padding:6px 8px;border-bottom:1px solid var(--soft);vertical-align:bottom}
.t td{padding:9px 8px;border-bottom:1px solid var(--line)}
.t .n{text-align:right;font-variant-numeric:tabular-nums}.t small{color:var(--mute);font-size:12px}
.t tr.bad td{color:var(--crit)}
.t.inv{font-size:16px}
.chip{display:inline-block;white-space:nowrap;padding:2px 10px;border-radius:99px;font-size:14px;font-weight:600;color:#fff}
.chip.ready{background:#0a7d0a}.chip.critical{background:var(--crit)}.chip.upgrade{background:#9a6a00}
svg .grid{stroke:var(--line);stroke-width:1}svg .tick{fill:var(--mute);font-size:13px}
svg .bar{fill:var(--c1)}svg .bar.over{fill:var(--c2)}
svg .val{fill:var(--ink);font-size:17px;font-weight:600}
svg .ref{stroke:var(--ink);stroke-width:2;stroke-dasharray:7 5}
svg .reflab{fill:var(--ink);font-size:14px}
.checks{list-style:none;margin:0;padding:0;font-size:17px;line-height:1.35;color:var(--soft)}
.checks li{display:grid;grid-template-columns:28px 1fr;margin-bottom:11px}
.checks i{font-style:normal;font-weight:700;color:var(--good)}.checks li.no i{color:var(--crit)}.checks li.info i{color:var(--mute)}
.checks b{color:var(--ink)}
.dep{margin:0 0 16px;padding-left:24px;font-size:17px;line-height:1.4;color:var(--soft)}
.dep li{margin-bottom:10px}.dep b{color:var(--ink)}
.range{padding:14px 18px}.range span{display:block;font-size:15px;color:var(--soft)}
.range b{display:block;font-size:30px;margin:3px 0;font-family:"Bahnschrift","Segoe UI",sans-serif}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.three>div{padding:16px 20px}.three b{display:block;font-size:22px;margin-bottom:6px}.three span{font-size:16px;color:var(--soft);line-height:1.4}
footer{position:absolute;left:60px;right:60px;bottom:18px;display:flex;justify-content:space-between;font-size:13px;color:var(--mute)}
.notes{display:none;position:absolute;left:0;right:0;bottom:0;background:rgba(246,241,231,.97);border-top:2px solid var(--c1);
 padding:14px 60px 16px;font-size:16px;line-height:1.4;max-height:46%;overflow:auto}
.notes ul{margin:4px 0 0;padding-left:20px}.notes li{margin-bottom:3px}
body.shownotes .notes{display:block}
#help{position:fixed;right:12px;top:8px;font-size:12px;color:#7A7366}
@media print{
 @page{size:1280px 720px;margin:0}
 html,body{overflow:visible;height:auto;background:var(--bg)}
 #stage{position:static;transform:none!important;width:auto;height:auto}
 .slide{display:flex!important;position:relative;width:1280px;height:720px;break-after:page;
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
 .notes,#help{display:none!important}
}
"""

JS = """
const S=[...document.querySelectorAll('.slide')],stage=document.getElementById('stage');let i=0;
function fit(){const k=Math.min(innerWidth/1280,innerHeight/720);stage.style.transform='scale('+k+') translate(-50%,-50%)';}
function go(n){i=Math.max(0,Math.min(S.length-1,n));S.forEach((s,j)=>s.classList.toggle('on',j===i));
 try{history.replaceState(null,'','#'+(i+1));}catch(e){}}
addEventListener('resize',fit);
addEventListener('keydown',e=>{
 if(['ArrowRight','PageDown',' ','Enter'].includes(e.key)){e.preventDefault();go(i+1);}
 else if(['ArrowLeft','PageUp','Backspace'].includes(e.key)){e.preventDefault();go(i-1);}
 else if(e.key==='Home')go(0);else if(e.key==='End')go(S.length-1);
 else if(e.key==='n'||e.key==='N')document.body.classList.toggle('shownotes');});
stage.addEventListener('click',e=>{if(e.target.closest('.notes'))return;go(i+(e.clientX<innerWidth/3?-1:1));});
fit();go((parseInt(location.hash.slice(1))||1)-1);
if(new URLSearchParams(location.search).has('notes'))document.body.classList.add('shownotes');
"""

doc = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width, initial-scale=1">'
    f"<title>Madrid bus transition: pitch</title><style>{CSS}</style></head><body>"
    f'<div id="stage">{sections}</div>'
    '<div id="help">← → move · N speaker notes</div>'
    f"<script>{JS}</script></body></html>"
)
out = HERE / "pitch_deck.html"
out.write_text(doc, encoding="utf-8")

# ---------- the speaking outline, from the same slides ----------
timed = [s for s in slides if s["time"] != "backup"]
outline = [
    "# Pitch outline: five minutes",
    "",
    "> Written by `build_deck.py` from the same values as the slides. Do not edit by hand: change the"
    " builder and run it again, so the outline, the deck and the files never disagree.",
    "",
    "The brief asks the pitch to do three things: state the recommended path and its critical conditions,"
    " show which assumptions matter, and turn the analysis into investment and implementation choices."
    " Each slide is marked with the one it serves.",
    "",
    "Every number is read from Files 1-4, the analysis tables or `frozen_results.csv`.",
    "",
    "| # | Time | Slide | Serves |",
    "|---|---|---|---|",
]
outline += [
    f"| {i} | {s['time']} | {s['title']} | {s['serves']} |"
    for i, s in enumerate(timed, 1)
]
outline += ["", "---", ""]
for i, s in enumerate(slides, 1):
    outline += [
        f"## Slide {i}. {s['title']} ({s['time']})",
        "",
        f"**On the page:** {s['page']}",
        "",
        f"**On the slide:** {s['screen']}",
        "",
        "**Say:**",
    ]
    outline += [f"- {n}" for n in s["notes"]]
    outline += [""]
outline += [
    "## To prepare",
    "",
    "- Present from the page, `pipeline/output/Madrid_Simulation.html`. The slides, `pitch_deck.html`, hold the same story as tables: send them, and fall back on them.",
    "- `presentation_guidelines.md` beside this file says how to run the page, what to do if it fails, and the questions to expect.",
    "- If the analysis changes, run the notebooks, then `path_2032.py`, then the page builder and `build_deck.py`: the page, the deck and this outline follow.",
    "",
]
(HERE / "pitch_outline.md").write_text("\n".join(outline), encoding="utf-8")

# ---------- how to present, from the same slides ----------
guide = [
    "# Presentation guidelines",
    "",
    "> Written by `build_deck.py`. Do not edit by hand.",
    "",
    "## What you present from",
    "",
    "- **The page**, `pipeline/output/Madrid_Simulation.html`: one screen, a few words per step, the simulation behind them. Open it by double-click; it needs no internet.",
    "- **The deck**, `pitch_deck.html`: the same story as tables. It is what you send, and what you switch to if the page fails.",
    "",
    "## Running the page",
    "",
    "- Full screen (F11) before you start. The page opens on the bus with the title only.",
    "- **Space or the right arrow**: the next step. **Left arrow**: one step back. **Page Down and Page Up**: a whole chapter.",
    "- A click on the thin bar at the bottom jumps to that chapter. The bar is faint until the mouse is over it.",
    "- Nothing moves on by itself. Say the sentence, then press.",
    "- **Explore** (bottom right) shows the sources, the data cards, the sliders and the appendix with the brief's four required views. Use it for questions, not during the five minutes.",
    "- By day the page is warm white with the city in black; at night the same picture is inverted. Green is electric, grey is gas.",
    "",
    "## The five minutes",
    "",
    "| Time | Page | Slide if the page fails | Serves |",
    "|---|---|---|---|",
]
guide += [
    f"| {s['time']} | {s['page']} | {i}. {s['title']} | {s['serves']} |"
    for i, s in enumerate(slides, 1)
]
guide += [
    "",
    "What to say on each is in `pitch_outline.md`.",
    "",
    "## Rules for the words",
    "",
    "- One idea per step. The screen carries the number; you carry the reason.",
    "- Say the answer first and last: the year, and the three actions.",
    "- Say the limits when you show the cost, once, without apology: " + LIMITS,
    "- Do not read the lists. Let them appear and name the one that matters.",
    "",
    "## If something fails",
    "",
    "- The page does not open or stutters: open `pitch_deck.html`, arrow keys move, N shows the notes.",
    "- A step shows the wrong view: press the left arrow, then the right arrow; the step sets its own view again.",
    "- You lose your place: click the bar at the bottom at the chapter you want.",
    "",
    "## Questions to expect",
    "",
    f"- **Why not {s1_year}?** It needs {max(buys)} electric buses in one year; EMT's best year is {best_rate}. No tested rate reaches {s1_year}.",
    f"- **What does {credible_year} cost?** {n1(p_32['capex_meur'])} M€ over ten years, against {n1(p_s1['capex_meur'])} M€ and {n1(p_s0['capex_meur'])} M€. "
    + LIMITS,
    f"- **Is the grid in the cost?** Yes: {n1(p_32['grid_meur'])} M€. It is small; the time it takes is the risk, so the request comes first.",
    "- **What is the connection number?** Contracted power from EMT's February 2025 electricity tender: a billing limit, not cable capacity. La Elipa's is its planned substation.",
    "- **Which assumptions failed?** Three tests: the runs to the depot were left out, solar was taken as the same every night, and one line's bus size rested on weak evidence. Each was fixed or replaced.",
    "- **What could change the answer?** Bus life. The cost comparison is reported as a range.",
    "- **Did the whole method run on the other cities?** No. The timetable step did; the recipe says what the depot and cost steps need.",
    "- **What is not covered?** Running costs, who funds it, staff training, and a day without grid power. Say so plainly.",
    "",
]
(HERE / "presentation_guidelines.md").write_text("\n".join(guide), encoding="utf-8")

print(
    f"{len(slides)} slides, {out.stat().st_size / 1e6:.2f} MB -> {out}; outline -> {HERE / 'pitch_outline.md'}"
)
