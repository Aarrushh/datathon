"""Build the five-minute pitch deck as one self-contained HTML file, and its speaking outline.

Every number on a slide, in the speaker notes and in the outline is read from Files 1-4, the
analysis tables in pipeline/analysis/handoff/ or frozen_results.csv. The deck only formats
values (rounding, thousands separators, M EUR); it does not add, count or divide them.

Writes:
    pipeline/deliverables/pitch/pitch_deck.html     the slides (arrow keys move, N shows the notes)
    pipeline/deliverables/pitch/pitch_outline.md    the same slides as a speaking outline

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

# ---------- the slides ----------
slides = [
    dict(
        time="0:00-0:35",
        kicker="The answer",
        title="The answer",
        serves="Path",
        cls="title",
        screen=(
            f"One sentence, 100% zero-emission by {credible_year} with managed charging from day one, "
            f"and three figures: {credible_year} at {best_rate} buses a year; {n0(num('managed peak, all depots'))} MW "
            f"of managed depot need with {n0(num('depots rated Critical'))} of {n0(num('depots'))} depots Critical; "
            f"{n0(life_used['s1_eur_per_t'])} against {n0(life_used['s0_eur_per_t'])} EUR per tonne of CO2 on the costed "
            f"2030 path (S1) against today's pace (S0); the {credible_year} path is not costed."
        ),
        body=f"""
<h1>100% zero-emission by <em>{credible_year}</em>,<br>with managed charging from day one</h1>
<p class="lede">Madrid asked whether its buses can be fully zero-emission by 2030. The plan gets there in 2030 only if EMT can buy
{buys[2]} buses a year. At its best delivery year, {best_rate}, the last gas bus leaves in {credible_year}.</p>
<div class="tiles">
  <div class="tile"><b>{credible_year}</b><span>last gas bus at {best_rate} electric buses a year, EMT's best year. No tested rate reaches 2030</span></div>
  <div class="tile"><b>{n0(num("managed peak, all depots"))} MW</b><span>depot need with managed charging; {n0(num("depots rated Critical"))} of {n0(num("depots"))} depots cannot take it today</span></div>
  <div class="tile"><b>{n0(life_used["s1_eur_per_t"])} <small>vs {n0(life_used["s0_eur_per_t"])} €/t</small></b><span>CO2 cost per tonne on the 2030 path (S1) against today's pace (S0). The {credible_year} path is not costed yet</span></div>
</div>""",
        notes=[
            f"Madrid asked whether its buses can be fully zero-emission by 2030. Technically yes. Credibly, {credible_year}.",
            "The batteries are not the problem. The depots' grid connections and the delivery pace are.",
            "Three numbers explain it; we take them in turn.",
            f"The costs we show are for the 2030 path (S1), the one the tables cost. The {credible_year} path is not costed yet.",
        ],
    ),
    dict(
        time="0:35-1:20",
        kicker="1 · Lines and duties",
        title="Range is not the limit",
        serves="Evidence, conditions",
        cls="",
        screen=(
            f"The map of lines from the interactive page, daytime. Beside it: {madrid['n_bus_lines']} lines, "
            f"{n0(madrid['daily_bus_km'])} km a day, {n0(madrid['fleet_total'])} buses; "
            f"{recut_2030['duties_short_timetable']} of {n0(recut_2030['electric_duties_timetable'])} duties short before the re-cut, "
            f"{recut_2030['duties_short_recut']} after, with {n0(num('extra buses for the re-cut (D-038)'))} reserve buses (D-038)."
        ),
        body=f"""
<h2>Battery range is not the limit</h2>
<div class="cols">
  <div>{img("day.png", out_w=560, **MAP)}<p class="cap">One timetabled weekday. Each dot is one bus on its duty.</p></div>
  <div class="stack">
    <div class="stat"><b>{madrid["n_bus_lines"]}</b><span>lines, {n0(madrid["daily_bus_km"])} km a day, {n0(madrid["fleet_total"])} buses, rebuilt from EMT's timetable</span></div>
    <div class="stat"><b>{n0(recut_2030["duties_short_timetable"])} <small>of {n0(recut_2030["electric_duties_timetable"])}</small></b><span>electric duties in {recut_2030["year"]} on the 2030 path (S1) run short as timetabled. Every line but the Opportunity lines charges overnight at its depot</span></div>
    <div class="stat good"><b>{n0(num("S1 2030 duties short after the re-cut (home depot)"))} <small>of {n0(recut_2030["electric_duties_recut"])}</small></b><span>short after re-cutting the duties, with {n0(num("extra buses for the re-cut (D-038)"))} reserve buses already in the fleet ({meur(num("price of the extra buses"))}, in the investment of the 2030 path, S1)</span></div>
    {replay_stat}
  </div>
</div>""",
        notes=[
            f"We rebuilt one real weekday from EMT's timetable: {madrid['n_bus_lines']} lines, {n0(madrid['daily_bus_km'])} km, {n0(madrid['fleet_total'])} buses in the fleet.",
            f"Every line except {', '.join(str(x) for x in opp_lines['line_id'])} runs the day on one overnight depot charge with the brief's buses.",
            f"Averages hide long days, so we followed every bus. As timetabled, {recut_2030['duties_short_timetable']} of {n0(recut_2030['electric_duties_timetable'])} electric duties in {recut_2030['year']} run short.",
            f"Re-cut, they need {n0(num('extra buses for the re-cut (D-038)'))} more buses. We take them from the buses already in the fleet without a timetabled duty, so the fleet stays at {n0(madrid['fleet_total'])}. Then none run short at their home depot.",
            replay_note,
            f"If asked: the lines {', '.join(str(x) for x in opp_lines['line_id'])} are labelled Opportunity, an end-of-route charger; our assumption, not a brief value.",
        ],
    ),
    dict(
        time="1:20-2:20",
        kicker="2 · Depots · live demo",
        title="Depot power is the limit",
        serves="Evidence, conditions, investment",
        cls="",
        screen=(
            "The interactive page at night, S1 2030: toggle All at once, then Managed. Then the depot table "
            "(conversion year, need all at once and managed, connection, status, share Critical in the random draws, "
            "first year over the connection)."
        ),
        body=f"""
<h2>Depot power is the limit</h2>
<p class="sub">Managed charging spreads each depot's charging across the night. It is not enough at {n0(num("depots rated Critical"))} of {n0(num("depots"))}: their grid connection must grow first.</p>
<table class="t">
  <thead><tr><th>Depot</th><th class="n">Converts</th><th class="n">All at once (MW)</th><th class="n">Managed (MW)</th>
  <th class="n">Connection (MW)</th><th>Status</th><th class="n">Critical in random draws</th><th class="n">Over its connection from</th></tr></thead>
  <tbody>{depot_rows}</tbody>
</table>
<p class="note">Managed need, five depots: {n0(num("managed peak, all depots"))} MW. In the day replay of {recut_2030["year"]}, {n0(num("replay: S1 2030 depots over their connection, managed charging"))} depots are over their connection even with managed charging.</p>""",
        notes=[
            "Switch to the live page: night, S1, 2030. Toggle All at once, then Managed.",
            f"If every bus plugs in when it comes home, Fuencarral alone draws {n1(f3.set_index('depot_name').loc['Fuencarral', 'peak_mw_unmanaged'])} MW. Spread across the night, {n1(f3.set_index('depot_name').loc['Fuencarral', 'peak_mw_managed'])} MW. Its connection is {f3.set_index('depot_name').loc['Fuencarral', 'connection_mw_estimate']:g} MW.",
            "Managed charging is a software decision. It makes Carabanchel and La Elipa ready.",
            f"Fuencarral is Critical in {share(mc_share.loc['Fuencarral', 'share_Critical'])} of the random draws and under every connection reading we tested.",
            f"The last column is the deadline for each grid request: Sanchinarro is over its connection from {over_s1.loc['Sanchinarro', 'first_year_over_managed']:.0f}.",
            "If asked: the connection is contracted power from EMT's February 2025 electricity tender, a billing limit and not cable capacity. La Elipa's connection is the planned substation of its rebuild.",
        ],
    ),
    dict(
        time="2:20-3:05",
        kicker="3 · Deliveries",
        title=f"Why {credible_year} and not 2030",
        serves="Path, conditions",
        cls="",
        screen=(
            f"Bar chart of electric buses S1 buys each year ({', '.join(map(str, buys))}) with a line at {best_rate}, "
            "EMT's best year; the year of 100% at each delivery rate; the peer cities' target years."
        ),
        body=f"""
<h2>Why {credible_year} and not 2030</h2>
<div class="cols c64">
  <div><p class="sub">Electric buses to buy each year for 100% by 2030</p>{chart4}</div>
  <div class="stack">
    <table class="t"><thead><tr><th>Buses a year</th><th class="n">Last gas bus leaves</th></tr></thead>
      <tbody>{rate_rows}</tbody></table>
    <table class="t"><thead><tr><th>City</th><th class="n">Zero-emission share</th><th class="n">Target year</th></tr></thead><tbody>{peer_rows}</tbody></table>
  </div>
</div>""",
        notes=[
            f"Depot power lets only {buys[0]} and {buys[1]} buses convert in {plan_years[0]} and {plan_years[1]}. So 2030 needs {buys[2]}, {buys[3]} and {buys[4]} in the three years after.",
            f"EMT's best year ever was {best_rate}.",
            f"At {best_rate} a year the last gas bus leaves in {credible_year}. At {sorted(year_at_rate)[-2]} a year it is {year_at_rate[sorted(year_at_rate)[-2]]}.",
            "The peer cities' own target years are on the right.",
        ],
    ),
    dict(
        time="3:05-3:45",
        kicker="4 · Works",
        title="Rebuild the depots in phases",
        serves="Conditions, implementation",
        cls="",
        screen=(
            f"Table: the same works years with at most {share(plan_level)} of a depot's places lost at a time "
            f"against {share(unphased_level)} in one go: buses usable, displaced buses placed, trips covered, buses without a place."
        ),
        body=f"""
<h2>Rebuild the depots in phases, never in one go</h2>
<table class="t">
  <thead><tr><th>Works</th><th class="n">Year</th><th class="n">Buses usable</th><th class="n">Displaced buses placed</th>
  <th class="n">Trips covered</th><th class="n">Buses without a place</th></tr></thead>
  <tbody>{works_rows}</tbody>
</table>
<div class="three" style="margin-top:22px">
  <div><b>Up to {n0(most_sites)} sites at once</b><span>At most {n0(num("depot works: most depots under works in one year"))} depots converting at a time, plus La Elipa closed for its rebuild ({elipa_years[0]}-{elipa_years[-1]}): {n0(most_sites)} sites in {" and ".join(map(str, most_sites_years))}.</span></div>
  <div><b>{share(plan_level)} of places at a time</b><span>Every displaced bus finds a place in another depot, every trip still runs.</span></div>
  <div><b>{meur(num("depot works: cost of the extra empty km 2026-2035"), 2)}</b><span>extra empty km while buses park away from home, 2026-2035.</span></div>
</div>""",
        notes=[
            f"Converting a depot means works, and works take parking places. Lose {share(unphased_level)} of a depot's places at once and in {unphased['year'].min()}, {unphased.sort_values('year')['buses_unplaced'].iloc[0]} buses have nowhere to park.",
            f"Phase the works so a depot never loses more than {share(plan_level)} at a time, and every bus is placed and every trip runs, in every year.",
            f"At the busiest, {n0(most_sites)} sites are out of service at once in {' and '.join(map(str, most_sites_years))}: up to {n0(num('depot works: most depots under works in one year'))} depots converting, and La Elipa closed for its rebuild.",
            f"The price is {meur(num('depot works: cost of the extra empty km 2026-2035'), 2)} of extra empty km over ten years.",
        ],
    ),
    dict(
        time="3:45-4:25",
        kicker="Cost and assumptions",
        title="What it costs, and what could change our mind",
        serves="Assumptions, investment",
        cls="",
        screen=(
            "Left, the cost checks on the 2030 path (S1) against today's pace (S0): ten-year spend, cost per tonne, "
            f"no cheaper conversion order, gas buses retired early, the reserve buses and the works km; the {credible_year} "
            "path is not costed. Right, what the recommendation depends on."
        ),
        body=f"""
<h2>What it costs, and what could change our mind</h2>
<div class="cols">
  <div>
    <p class="sub">The cost checks, 2026-2035: the 2030 path (S1) against today's pace (S0). The {credible_year} path is not costed yet</p>
    <ul class="checks">
      {check_row(None, f"<b>Ten-year spend:</b> {n0(num('S1 capex 2026-2035'))} M€ on the 2030 path, {n0(num('S0 capex 2026-2035'))} M€ at today's pace")}
      {check_row(None, f"<b>CO2 avoided:</b> {thousand(num('S1 CO2 avoided 2026-2035'))} t against {thousand(num('S0 CO2 avoided 2026-2035'))} t")}
      {check_row(bool(life_used["s1_eur_per_t"] < life_used["s0_eur_per_t"]), f"<b>Cheaper per tonne:</b> {n0(life_used['s1_eur_per_t'])} €/t against {n0(life_used['s0_eur_per_t'])} €/t")}
      {check_row(bool(life_used["orders_cheaper"] == 0), "<b>No tested conversion order is cheaper</b>")}
      {check_row(None, f"<b>Gas buses retired early:</b> worth {n1(life_used['early_value_s1_meur'])} M€ on the 2030 path, {n1(life_used['early_value_s0_meur'])} M€ at today's pace")}
      {check_row(None, f"<b>Priced in:</b> {n0(num('extra buses for the re-cut (D-038)'))} reserve buses, {meur(num('price of the extra buses'))}; works km, {meur(num('depot works: cost of the extra empty km 2026-2035'), 2)}")}
    </ul>
  </div>
  <div>
    <p class="sub">The {credible_year} date depends on</p>
    <ol class="dep">
      <li><b>Grid works at the Critical depots by {reinf.index[0]}.</b> On the 2030 path, if they slip a year, most purchases pile up into {plan_years[-2]} and {plan_years[-1]}, and the CO2 avoided falls to {thousand(late_avoided * 1e3)} t.</li>
      <li><b>{best_rate} electric buses a year.</b> EMT's best delivery year. At {sorted(year_at_rate)[-2]} a year the date is {year_at_rate[sorted(year_at_rate)[-2]]}.</li>
      <li><b>Bus life.</b> Still failing its test in the assumptions register (AS-119). At {life_15["life_years"]} years today's pace costs {n0(life_15["s0_capex_meur"])} M€ against {n0(life_15["s1_capex_meur"])} M€.</li>
    </ol>
    <div class="range"><span>Price of acceleration, per extra tonne of CO2</span><b>{signed(premium_band["low (p5)"])} € to {signed(premium_band["high (p95)"])} €</b><span>in the random draws (5th to 95th percentile); up to {n0(life_18["premium_eur_per_t"])} € if buses last {life_18["life_years"]} years.</span></div>
  </div>
</div>""",
        notes=[
            f"These costs are for the 2030 path (S1), the path the tables cost; the {credible_year} path at {best_rate} a year is not costed yet.",
            f"Over ten years the 2030 path spends {n0(num('S1 capex 2026-2035'))} M€, today's pace {n0(num('S0 capex 2026-2035'))} M€: the same money, spent earlier.",
            f"It avoids {thousand(num('S1 CO2 avoided 2026-2035'))} tonnes of CO2 against {thousand(num('S0 CO2 avoided 2026-2035'))}, so each tonne costs {n0(life_used['s1_eur_per_t'])} € against {n0(life_used['s0_eur_per_t'])} €.",
            f"The price of going early on the 2030 path is retiring gas buses before their time: {n1(life_used['early_value_s1_meur'])} M€.",
            f"What could change our mind: bus life. If buses last {life_18['life_years']} years, each extra tonne costs {n0(life_18['premium_eur_per_t'])} €. We report the range, not one number.",
            f"If asked: the day is multiplied by 365; that overstates Madrid's published annual km by a factor of {n2(x365)}. The comparison between scenarios is unaffected.",
        ],
    ),
    dict(
        time="4:25-5:00",
        kicker="The roadmap",
        title="What EMT does on Monday",
        serves="Investment, implementation",
        cls="",
        screen=(
            "The investment by year as costed, on the 2030 path (S1): depots under works, grid reinforcement, buses, "
            f"and the money for buses, chargers, works and grid. It is the cost basis, not the purchase plan: the "
            f"{credible_year} path at {best_rate} a year is not costed yet. Then three principles."
        ),
        body=f"""
<h2>What EMT does on Monday</h2>
<p class="sub">Investment by year as costed, on the 2030 path (S1). The {credible_year} path at {best_rate} buses a year is not costed yet: this is the cost basis, not the purchase plan.</p>
<table class="t inv">
  <thead><tr><th>Year</th><th>Depots under works</th><th class="n">Grid added (MW)</th><th class="n">Buses</th>
  <th class="n">Buses €</th><th class="n">Chargers €</th><th class="n">Works €</th><th class="n">Grid €</th><th class="n">Total</th></tr></thead>
  <tbody>{inv_rows}</tbody>
</table>
<div class="three" style="margin-top:22px">
  <div><b>Kilowatts before buses</b><span>Request the grid now. Sanchinarro gets {sanch_committed:g} MW; it needs {n1(sanch_need)}.</span></div>
  <div><b>Managed charging from the first bus</b><span>Carabanchel can start today.</span></div>
  <div><b>Works in phases</b><span>At most {share(plan_level)} of a depot's places lost at once.</span></div>
</div>""",
        notes=[
            "Order the kilowatts before the buses: request reinforcement at the Critical depots this year. This sets the date.",
            f"Tender about {best_rate} electric buses a year from {reinf.index[0]}. The table is the 2030 path (S1) as costed; the {credible_year} path at {best_rate} a year is not costed yet, so its yearly bill is still to come.",
            "Install managed charging at every depot from the first electric bus.",
            f"Convert depot by depot, works phased: {credible_year}, three conditions, and one request to the grid operator this year.",
        ],
    ),
    dict(
        time="backup",
        kicker="Backup · if the live page is slow",
        title="Backup: all at once, then managed",
        serves="Evidence",
        cls="",
        screen="Two captures of the page at night: all at once, then managed.",
        body=f"""
<h2>Half past midnight: all at once, then managed</h2>
<div class="cols">
  <div>{img("night_unmanaged.png", out_w=560, **MAP)}<p class="cap">All at once: every depot draws more than its connection.</p></div>
  <div>{img("night_managed.png", out_w=560, **MAP)}<p class="cap">Managed: Carabanchel and La Elipa stay inside their connection.</p></div>
</div>""",
        notes=["Use only if the live demo on slide 3 fails."],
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
:root{--bg:#0b1420;--panel:#131f2e;--line:#26364a;--ink:#eef3f8;--soft:#a5b4c5;--mute:#7d8da0;
 --c1:#3987e5;--c2:#d95926;--c0:#8b98a8;--good:#0ca30c;--crit:#d03b3b;--warn:#fab219}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:#05090f;color:var(--ink);color-scheme:dark;
 font-family:"Segoe UI",system-ui,-apple-system,sans-serif;overflow:hidden}
#stage{position:absolute;left:50%;top:50%;width:1280px;height:720px;transform-origin:0 0}
.slide{position:absolute;inset:0;background:var(--bg);padding:44px 60px 54px;display:none;flex-direction:column}
.slide.on{display:flex}
h1,h2,.kick,.tile b,.stat b,.three b{font-family:"Bahnschrift","Segoe UI",system-ui,sans-serif;font-stretch:condensed}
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
.stat.warn{border-color:#6b4a22}.stat.warn b{color:var(--warn)}.stat.good b{color:#4cc44c}
table.t{border-collapse:collapse;width:100%;font-size:18px}
.t th{font-weight:600;color:var(--soft);font-size:13px;text-align:left;padding:6px 8px;border-bottom:1px solid var(--soft);vertical-align:bottom}
.t td{padding:9px 8px;border-bottom:1px solid var(--line)}
.t .n{text-align:right;font-variant-numeric:tabular-nums}.t small{color:var(--mute);font-size:12px}
.t tr.bad td{color:#f0a0a0}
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
.notes{display:none;position:absolute;left:0;right:0;bottom:0;background:rgba(5,9,15,.96);border-top:2px solid var(--c1);
 padding:14px 60px 16px;font-size:16px;line-height:1.4;max-height:46%;overflow:auto}
.notes ul{margin:4px 0 0;padding-left:20px}.notes li{margin-bottom:3px}
body.shownotes .notes{display:block}
#help{position:fixed;right:12px;top:8px;font-size:12px;color:#5d6b7c}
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
        f"**On screen:** {s['screen']}",
        "",
        "**Say:**",
    ]
    outline += [f"- {n}" for n in s["notes"]]
    outline += [""]
outline += [
    "## To prepare",
    "",
    "- The slides are `pitch_deck.html`, built by `build_deck.py` from the files. Arrow keys move; N shows the speaker notes.",
    "- Slide 3 runs on `pipeline/output/Madrid_Simulation.html`. Open it before the pitch with S1, 2030, night selected; the backup slide has static captures.",
    "- The captures in `img/` were taken from an earlier build of the page; take them again once the page is final.",
    "- Rehearse to time: slides 3 and 6 are the ones that overrun.",
    "- If the analysis changes, run the notebooks, then `build_deck.py`: the deck and this outline follow.",
    "",
]
(HERE / "pitch_outline.md").write_text("\n".join(outline), encoding="utf-8")

print(
    f"{len(slides)} slides, {out.stat().st_size / 1e6:.2f} MB -> {out}; outline -> {HERE / 'pitch_outline.md'}"
)
