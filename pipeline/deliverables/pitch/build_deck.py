"""Write the speaking notes of the five-minute pitch and the presentation guidelines.

The pitch is given from the story page pipeline/output/Madrid_Simulation.html (decision D-070). It speaks as a consultant to a client: each part says what EMT
should do, why, and what it costs (decision D-062). This script writes what the presenter reads
beforehand:

    pipeline/deliverables/pitch/pitch_outline.md             what to say, part by part
    pipeline/deliverables/pitch/presentation_guidelines.md   how to run the page, and the questions to expect

Every number in both files is read from Files 1-4 or the analysis tables in
pipeline/analysis/handoff/. The script formats values, counts rows, and adds up the depot columns
of File 3 and the grid MW of the ledger; it does no other arithmetic.

Run: pipeline/.venv/Scripts/python.exe -I pipeline/deliverables/pitch/build_deck.py
"""

import ast
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.common.tables import read_table

FILES = ROOT / "pipeline" / "analysis" / "files"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"

f1 = read_table(FILES / "File_1.csv", keep_default_na=False)
f3 = read_table(FILES / "File_3.csv")
frozen = read_table(HANDOFF / "frozen_results.csv")
ledger = read_table(HANDOFF / "fleet_ledger_capex.csv")
recut = read_table(HANDOFF / "duty_recut_by_year.csv")
tests = read_table(HANDOFF / "roadmap_assumption_tests.csv")
paths = read_table(HANDOFF / "path_2032_summary.csv")
over_range = read_table(HANDOFF / "duties_deadhead.csv")
bus_life = read_table(HANDOFF / "roadmap_bus_life_retest.csv")
recipe = read_table(HANDOFF / "recipe.csv")
night_charge = read_table(HANDOFF / "peer_run_night_charge.csv")
register = read_table(ROOT / "pipeline" / "register" / "assumptions_register.csv")
asked_table = read_table(HANDOFF / "client_questions.csv")
depots_model = read_table(HANDOFF / "depots_model.csv")
path_by_year = read_table(HANDOFF / "path_2032_by_year.csv")
grid_timeline = read_table(HANDOFF / "depot_grid_timeline.csv")


def one(frame, what):
    """The single row of `frame`; stop if there is not exactly one."""
    if len(frame) != 1:
        raise SystemExit(f"Expected one row for {what}, found {len(frame)}")
    return frame.iloc[0]


def num(name):
    """A value of frozen_results.csv, by its name."""
    return float(
        one(frozen[frozen["name"] == name], f"frozen result '{name}'")["value"]
    )


def n0(v):
    return f"{float(v):,.0f}"


def n1(v):
    return f"{float(v):,.1f}"


def thousand(v):
    """A value written in thousands (the V-16 check reads the thousand scale)."""
    return f"{float(v) / 1e3:,.0f} thousand"


# ---------- the values the pitch says ----------
madrid = one(f1[f1["city"] == "Madrid"], "Madrid in File_1")
peer_names = ", ".join(f1.loc[f1["city"] != "Madrid", "city"])
delivery = one(
    tests[tests["variable"] == "delivery capacity for the earliest credible year"],
    "the delivery capacity test",
)
year_at_rate = ast.literal_eval(
    delivery["value_tested"]
)  # {buses a year: year of 100 %}
best_rate = max(year_at_rate)  # the top rate tested: EMT's best delivery year
credible_year = year_at_rate[best_rate]
s1_year = int(num("S1 first year at 100 % zero-emission"))
s1_ledger = ledger[ledger["scenario"] == 1]
most_in_a_year = int(s1_ledger["ze_added"].max())
grid_mw = n1(s1_ledger["grid_mw"].sum())
recut_s1 = one(
    recut[(recut["scenario"] == 1) & (recut["year"] == s1_year)],
    "the re-cut in S1's last year",
)
short_before = n0(recut_s1["duties_short_timetable"])
duties_tt = n0(recut_s1["electric_duties_timetable"])
short_after = n0(recut_s1["duties_short_recut"])
reserve = n0(recut_s1["extra_buses"])
critical = ", ".join(f3.loc[f3["readiness_status"] == "Critical", "depot_name"])
first_depot = f3.loc[f3["conversion_year"].idxmin()]
p_s0 = one(paths[paths["path"] == "S0"], "S0 in path_2032_summary")
p_s1 = one(paths[paths["path"] == "S1"], "S1 in path_2032_summary")
p_32 = one(
    paths[paths["path"].str.startswith("2032")], "the 2032 path in path_2032_summary"
)
contracted = n1(
    f3.loc[f3["connection_evidence"] == "Evidenced", "connection_mw_estimate"].sum()
)
unmanaged = n0(f3["peak_mw_unmanaged"].sum())
managed = n0(num("managed peak, all depots"))
n_critical = n0(num("depots rated Critical"))
n_depots = n0(num("depots"))
over_service = n0(over_range["over_range_service_only"].sum())
over_runs = n0(over_range["over_range_with_depot_runs"].sum())
life_used = one(bus_life[bus_life["used"]], "the bus life used")
life_long = bus_life[bus_life["in_register_range"]].iloc[-1]
recipe_city = n0((recipe["city_must_supply"] == "yes").sum())
recipe_fixed = n0((recipe["city_must_supply"] == "no").sum())
brussels = night_charge[night_charge["city"] == "Brussels"]
brussels_ok = n0(brussels["lasts_day_on_night_charge"].astype(bool).sum())
capex = n1(p_32["capex_meur"])
# depot power on the File 3 basis (D-079): the connection of every depot, the planned part (La Elipa),
# and each Critical depot's shortfall against its own File 3 connection (solar_study.csv)
connection = n1(f3["connection_mw_estimate"].sum())
planned = n0(
    f3.loc[f3["connection_evidence"] == "Estimated", "connection_mw_estimate"].sum()
)
solar = read_table(HANDOFF / "solar_study.csv")
shortfall = n1(
    solar.loc[solar["readiness_status"] == "Critical", "extra_power_mw"].sum()
)
# S0 named for what it is (D-079): the unadjusted pace in the words of the roadmap test table, and
# the two factors that adjust it (the budgeted 2026 and 2027 buses, the renewal floor)
pace_test = one(tests[tests["variable"] == "ze_stock_2020-12-31"], "the S0 pace test")
s0_unadj = re.search(r"pace used (\d+(?:\.\d+)?)", pace_test["measure"]).group(1)
s0_ledger = ledger[ledger["scenario"] == 0].set_index("year")["ze_added"]
S0_NAME = "today's pace with the renewal floor"
# the ranges the tables hold (D-079): S1 capex in the random draws and with no grid cost or twice it
mc = read_table(HANDOFF / "roadmap_mc_bands.csv", index_col=0)
mc_low, mc_high = (
    n1(mc.loc["s1_capex_meur", "low (p5)"]),
    n1(mc.loc["s1_capex_meur", "high (p95)"]),
)
grid_sweep = sorted(
    tests.loc[tests["variable"] == "grid_connection_cost_per_mw", "s1_capex_meur"]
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
topic_counts = {
    topic: int(register["source_file"].isin(files).sum())
    for topic, files in REGISTER_TOPICS.items()
}
if sum(topic_counts.values()) != len(register):
    raise SystemExit("a register row has a source file outside REGISTER_TOPICS")
reg_topics = ", ".join(f"{n0(n)} on {k}" for k, n in topic_counts.items())
reg_tested = n0(register["status"].astype(str).str.startswith("tested").sum())
madrid_target = int(madrid["ze_target_year"])
# what a client asks beyond capex (D-063): the answers of client_questions.py, by item and path
ASKED = {(r.item, r.path): float(r.value) for r in asked_table.itertuples()}
P32, NOW, EL = "2032 path", "2025 fleet kept", "all electric"


def asked(item, path="all"):
    return ASKED[item, path]


emt_target = int(asked("emt_own_target_year"))
last_year = int(p_s0["first_year_100_pct"])
run_saving = n0(asked("running_saving_meur", P32))
peak_times = n1(asked("highest_year_times_2025", P32))
eu_known = n1(asked("eu_funding_known_meur"))
bus_life_years = n0(asked("bus_life_years"))
LIMITS = (
    f"The {credible_year} path uses the ledger of NB2b at {best_rate} buses a year; its CO2 is interpolated and its "
    f"depot works and grid are timed as in the {s1_year} scenario."
)


def a(item, path="all", d=0):
    """An answer of client_questions.py, formatted."""
    return n1(asked(item, path)) if d else n0(asked(item, path))


mid_year = int(p_32["highest_year"])
# where the delivery rate comes from (D-073), in the register's own words
best_rate_year = re.search(
    r"best year in the register, ((?:19|20)\d\d)",
    one(
        register[
            register["variable"] == "delivery capacity for the earliest credible year"
        ],
        "the delivery capacity row of the register",
    )["value_or_range"],
).group(1)
# the connection readings of NB2a (the main one and six alternatives), and the depots Critical in all
READINGS = [
    c
    for c in depots_model.columns
    if c.startswith("readiness_")
    and c not in ("readiness_nearest", "readiness_four_sites", "readiness_opp_adjusted")
]
always_critical = ", ".join(
    depots_model.loc[(depots_model[READINGS] == "Critical").all(axis=1), "depot_name"]
)
n_readings = n0(len(READINGS))
slow_rate = max(
    int(k.split("_")[4])
    for k, _ in ASKED
    if k.startswith("last_cng_year_at_") and asked(k) == emt_target
)
# the stop-loss year: the year the last gas bus leaves at the slower pace of slow_rate buses a year
year_at_slow_rate = int(asked(f"last_cng_year_at_{slow_rate}_a_year"))
# the answer as a target with a stop-loss, in the same words as the report, the story page and the BI page (D-076).
# The years come from the tables (D-085): the orders are the years the 2032 path buys EMT's best year of buses
# (path_2032_by_year.csv); the grid commitments are the depots whose grid works the timeline shows under
# construction in the first of those years, on the S1 rows, which book the same grid as the 2032 path (checked
# here against the ledger); the date by which both are signed is the D-076 answer's one constant.
SIGN_BY_YEAR = 2027  # D-076: "Yes, end-2027", the user's decision, held by no table
order_years = (
    path_by_year.loc[path_by_year["ze_added"] == int(best_rate), "year"]
    .astype(int)
    .tolist()
)
s1_grid_eur = ledger[ledger["scenario"] == 1].set_index("year")["grid_eur"]
if ((path_by_year.set_index("year")["grid_meur"] * 1e6 - s1_grid_eur).abs() > 1).any():
    raise SystemExit(
        "the 2032 path's grid capex is not the S1 grid of the ledger: the S1 grid timeline is not its own"
    )
under_works = grid_timeline[
    (grid_timeline["scenario"] == 1)
    & (grid_timeline["year"] == order_years[0])
    & (grid_timeline["grid_state"] == "under_construction")
]["depot"].tolist()
grid_commit = [d for d in f3["depot_name"] if d in under_works]  # in File 3's order
STOP_LOSS = {
    "orders": f"{order_years[0]}-{order_years[-1]}",
    "grid": f"the {order_years[0]} grid commitments for {' and '.join(grid_commit)}",
    "by": f"the end of {SIGN_BY_YEAR}",
}
ANSWER = (
    f"Our answer: 100 % zero-emission by {credible_year}; if the {STOP_LOSS['orders']} electric-bus orders (about {best_rate} a year)"
    f" or {STOP_LOSS['grid']} are not signed by {STOP_LOSS['by']},"
    f" EMT moves to {year_at_slow_rate} at {slow_rate} buses a year."
)
sanch_mw = n0(asked("planned_mw", "Sanchinarro"))
# the years said beside a source or a request (T-061): the maintenance study's year in the answers
# table's own note, the plan's first year (the year of the grid requests), and the year those
# connections are live at the assumed connection time
NOTES = dict(zip(asked_table["item"], asked_table["note"].astype(str)))
maint_study_year = re.search(
    r"study, ((?:19|20)\d\d) prices", NOTES["maintenance_bev_eur_km"]
).group(1)
plan_first_year = int(ledger["year"].min())
# the Critical depots' grid works in stages (D-086): the first live in the earliest live year of S1's
# grid timeline and the last in its latest (depot_grid_timeline.csv), and the first year the 2032 path
# buys EMT's best year of buses (path_2032_by_year.csv)
s1_live = (
    grid_timeline[
        (grid_timeline["scenario"] == 1) & (grid_timeline["grid_state"] == "live")
    ]
    .groupby("depot")["year"]
    .min()
)
grid_first_live, grid_last_live = int(s1_live.min()), int(s1_live.max())
full_rate_year = int(
    path_by_year.loc[path_by_year["ze_added"] == int(best_rate), "year"].min()
)
grid_first = min((v, p) for (k, p), v in ASKED.items() if k == "apply_by_year")[1]
depot_years = ", ".join(
    f"{p} {int(v)}"
    for (k, p), v in sorted(ASKED.items(), key=lambda kv: kv[1])
    if k == "all_electric_year"
)
apply_years = ", ".join(
    f"{p} by {int(v)}"
    for (k, p), v in sorted(ASKED.items(), key=lambda kv: kv[1])
    if k == "apply_by_year"
)

# ---------- the parts of the pitch, in the order of the story page (D-056, D-060, D-062, D-064) ----------
# the first and the last depot of the path, as 'name year'
path_first, path_last = depot_years.split(", ")[0], depot_years.split(", ")[-1]
parts = [
    dict(
        time="0:00-0:40",
        title=f"The answer: {credible_year}, and why not {s1_year}",
        serves="Path",
        page="The opening: one bus, the city, then bars for the buses 2030 needs against EMT's best year for all buses, the depots' managed peak against the power contracted today, and the answer",
        numbers=(
            f"{n0(madrid['fleet_total'])} buses, {n0(madrid['n_bus_lines'])} lines, {n_depots} depots. "
            f"{s1_year} needs {most_in_a_year} new buses in one year; EMT's best year for all buses is {best_rate}; at {best_rate} a year the last gas bus leaves in {credible_year}. "
            f"The depots' managed peak is {managed} MW against {contracted} MW contracted today and La Elipa's {planned} MW planned. "
            f"CO2 avoided over the decade: {s1_year} {thousand(p_s1['co2_avoided_t'])} tonnes, {credible_year} {thousand(p_32['co2_avoided_t'])}, "
            f"{S0_NAME} {thousand(p_s0['co2_avoided_t'])} (unadjusted, the 2021-2025 pace is {s0_unadj} buses a year; the adjustment adds the budgeted "
            f"{n0(s0_ledger[2026])} and {n0(s0_ledger[2027])} buses of 2026 and 2027 and replaces every gas bus at the end of its life with an electric one). "
            f"Ten-year cost: {n1(p_s1['capex_meur'])}, {capex} and {n1(p_s0['capex_meur'])} M€. Madrid's published target (File 1): {madrid_target}, "
            f"in wording that covers the buses in service, not the whole fleet; EMT's chief executive has since given {emt_target}."
        ),
        say=[
            "This is one bus in Madrid, driving its real timetable.",
            f"EMT runs {n0(madrid['fleet_total'])} of them, on {n0(madrid['n_bus_lines'])} lines, from {n_depots} depots, and most burn gas.",
            f"Can every one be zero-emission by {s1_year}?",
            f"No: {s1_year} cannot be delivered. It needs {most_in_a_year} new buses in one year; EMT's best year for all buses is {best_rate}.",
            f"And the depots: with charging managed they need {managed} megawatts, against {contracted} contracted today and La Elipa's {planned} planned.",
            f"{credible_year} can be delivered, at {best_rate} buses a year, for about the same money: at the brief's prices every path costs about {n0(p_32['capex_meur'])} million euros.",
            ANSWER,
        ],
    ),
    dict(
        time="0:40-1:10",
        title="The bus: range is not the limit",
        serves="Evidence",
        page="Chapter 'The bus': the bus drives its day, its battery runs out and it stops; then the re-cut, and it keeps driving",
        numbers=(
            f"{short_before} of {duties_tt} electric buses run out as timetabled in {s1_year}; {short_after} after the re-cut, "
            f"which uses {reserve} reserve buses EMT already owns. The page shows the km of the bus on screen against its range."
        ),
        say=[
            "The first worry is range, so we followed every bus through a weekday.",
            f"This one has more kilometres to drive than its battery allows, so in the evening it stops, like {short_before} of {duties_tt} electric buses.",
            "The fix is not a bigger battery: a spare bus takes over some of its trips.",
            f"EMT already owns the {reserve} spare buses this needs. Range is not the problem.",
        ],
    ),
    dict(
        time="1:10-1:45",
        title="The depots: power is the limit",
        serves="Evidence, conditions, investment",
        page="Chapter 'The depots': the bars at each depot for today, all at once, managed, reinforced",
        numbers=(
            f"Depot power in File 3: {contracted} MW contracted (contracted power; reading it as the site's physical limit is an assumption, AS-004) "
            f"and La Elipa's {planned} MW planned, {connection} MW in all; {unmanaged} MW if every bus plugs in on arrival; {managed} MW with managed charging; "
            f"{n_critical} of {n_depots} depots Critical ({critical}), together {shortfall} MW short of their File 3 connection; {grid_mw} MW with "
            f"Sanchinarro's announced {sanch_mw} MW (AS-121), {n1(p_32['grid_meur'])} M€ at the central cost per MW; with no grid cost or twice it, "
            f"S1 capex is {n1(grid_sweep[0])} to {n1(grid_sweep[-1])} M€."
        ),
        say=[
            "The real problem is electricity at the depots, where the buses charge at night.",
            f"Today the depots have {contracted} megawatts contracted, and La Elipa {planned} planned.",
            f"If every bus began charging the moment it got home, they would need {unmanaged}.",
            f"Software that spreads the charging across the night brings that down to {managed}.",
            f"Even so, {n_critical} depots fall short: {critical}; {always_critical} under all {n_readings} connection readings we tested.",
            f"Together they are {shortfall} megawatts short. That costs little, but takes years to connect, so request it first.",
        ],
    ),
    dict(
        time="1:45-2:05",
        title="The plan",
        serves="Path, conditions",
        page="Chapter 'The plan': the decade plays on our path, each depot's lines turn green in its year; the roadmap beside it: the year, the depot, who acts and what must come first",
        numbers=(
            f"First depot: {first_depot['depot_name']}, {n0(num('depot works: lowest share of buses usable'))} % of buses usable during the works; "
            f"{best_rate} electric buses a year from {full_rate_year} ({best_rate} is EMT's best year for all buses, {best_rate_year}); last gas bus out in {credible_year}. All electric on our path: {depot_years}."
        ),
        say=[
            f"The plan converts one depot at a time, from {path_first.rsplit(' ', 1)[0]} in {path_first.rsplit(' ', 1)[1]} to {path_last.rsplit(' ', 1)[0]} in {path_last.rsplit(' ', 1)[1]}.",
            "No depot gets its buses before its grid connection is live, and no bus leaves service during the works.",
            f"From {full_rate_year} the plan replaces {best_rate} gas buses a year, EMT's best year for all buses; the {full_rate_year} tender must show makers can deliver that many electric ones.",
            f"Ours is below EMT's own figure of more than {a('emt_own_cost_estimate_meur')} million: it leaves out VAT, escalation, contingency and unpriced costs.",
        ],
    ),
    dict(
        time="2:05-3:00",
        title="The cost, and who pays",
        serves="Investment",
        page="Chapter 'The cost': the four parts of the cost, bars for the running cost, the payback and the cash peak, then one bar split in two (what gas buses would cost anyway, the extra that is borrowed) and bars for who repays it each year",
        numbers=(
            f"Ten-year cost: {S0_NAME} {n1(p_s0['capex_meur'])} M€, our path {capex} M€, {s1_year} {n1(p_s1['capex_meur'])} M€ "
            f"({mc_low} to {mc_high} M€ in the random draws). "
            f"Going electric adds {n0(asked('electric_extra_meur'))} M€ to renewing with gas buses: {a('electric_extra_eur_per_t', 'S0')}, "
            f"{a('electric_extra_eur_per_t', P32)} and {a('electric_extra_eur_per_t', 'S1')} € per tonne of CO2 avoided. "
            f"Capex, energy and maintenance of the decade, discounted at {a('rate_4_pct')} %: {a('cost_discounted_4pct_meur', 'S0')}, {a('cost_discounted_4pct_meur', P32)} and {a('cost_discounted_4pct_meur', 'S1')} M€. "
            f"Energy and maintenance: {a('running_meur_year', NOW, 1)} M€ a year today, {a('running_meur_year', EL, 1)} all electric; maintenance from one study "
            f"(Hooftman, Messagie and Coosemans, {maint_study_year}). "
            f"Highest year {n1(p_32['highest_year_meur'])} M€ against EMT's {a('emt_investment_2025_meur', d=1)} M€ of investment in 2025: {peak_times} times. "
            f"Financing: {a('renewal_anyway_meur', P32)} M€ is the same buses bought as gas buses; the extra {a('borrowed_extra_meur', P32)} M€ is borrowed as it is spent, "
            f"{a('loan_years')} years at {a('loan_rate_pct')} %. The debt peaks at {a('debt_peak_meur', P32)} M€ in {int(asked('debt_peak_year', P32))} and is cleared by {int(asked('loan_end_year', P32))} "
            f"with {a('saving_meur_a_year', P32)} M€ a year of running cost saved (at EMT's published km) and, as a condition not yet agreed, "
            f"{a('city_meur_a_year', P32)} M€ a year from the city and the Consorcio."
        ),
        say=[
            f"The plan costs {n0(p_32['capex_meur'])} million euros over ten years.",
            f"About half, {a('renewal_anyway_meur', P32)} million, EMT would spend anyway on replacing old gas buses.",
            f"The other half, {a('borrowed_extra_meur', P32)} million, is the extra cost of choosing electric, and we propose that EMT borrows it.",
            f"Cheaper running repays part of it: about {a('saving_meur_a_year', P32)} million euros a year.",
            f"The rest, {a('city_meur_a_year', P32)} million a year, would have to come from the city and the transport authority: a condition, not yet agreed.",
        ],
    ),
    dict(
        time="3:00-3:20",
        title="Other cities: the method and what it needs",
        serves="Evidence",
        page="Chapter 'Other cities': the method passes over four city maps",
        numbers=(
            f"The lines step ran on {peer_names}; only that step ran there. Brussels: {brussels_ok} of {n0(len(brussels))} lines last the day on a night charge. "
            f"The method has {n0(len(recipe))} inputs: {recipe_city} from the city, {recipe_fixed} fixed."
        ),
        say=[
            "The same method works for other cities.",
            f"We ran its first step on {peer_names}, using only their public timetables.",
            "Their lessons fit Madrid: grid first, charging managed depot by depot, one depot at a time.",
            f"And be wary of {s1_year}: Berlin's {s1_year} target slipped to 2035.",
        ],
    ),
    dict(
        time="3:20-4:15",
        title="Trust: what failed, and the bad days",
        serves="Assumptions, conditions",
        page="Chapter 'Trust': the three failed tests, then bars for a hot day and for the morning after a night without grid, then the time each grid request has to spare, and bars for bus life",
        numbers=(
            f"{n0(len(register))} assumptions in the register: {reg_topics}; {reg_tested} tested, the others decided or verified. "
            f"{n0(num('NB4 cross-checks that pass'))} cross-checks of NB4 pass. "
            f"Hot day: {a('hot_day_range_loss_pct')} % of the range lost, {a('duties_short', 'hot day')} of {a('duties')} buses short, {a('topup_minutes_average', 'hot day')} minutes of top-up on average; "
            f"with a battery at {a('battery_soh_warranty_pct')} % as well, {a('duties_short', 'hot day, aged battery')}. "
            f"Night without grid: {a('trips_run_pct', EL)} % of trips run all electric, {a('trips_run_pct', str(mid_year))} % in {mid_year}. "
            f"Grid connection: {a('grid_connection_years')} years assumed. The plan requests all {n_critical} in {plan_first_year}; the works come in stages, the first live in {grid_first_live} and the last in {grid_last_live}; the latest dates, {apply_years}, are the last moment a request still keeps the {credible_year} path. "
            f"At {slow_rate} buses a year the last gas bus leaves in {year_at_slow_rate}, the stop-loss. "
            f"Bus life: at {n0(life_used['life_years'])} years {S0_NAME} costs {n1(life_used['s0_capex_meur'])} M€ and {s1_year} {n1(life_used['s1_capex_meur'])}; "
            f"at {n0(life_long['life_years'])} years, {n1(life_long['s0_capex_meur'])} and {n1(life_long['s1_capex_meur'])} M€, which is why the case rests on delivery, not on cost."
        ),
        say=[
            f"These numbers rest on {n0(len(register))} assumptions, from depot power and bus life to bus prices and which day stands for the year.",
            f"We tested {reg_tested}. Three were wrong.",
            "We had ignored the drive to the depot; counting it is why we rearranged the timetable.",
            "We had assumed rooftop solar could supply the missing power; it cannot, so the grid request stays.",
            "And one line's bus size came from Wikipedia, so we treat that line as uncertain.",
            f"On a very hot day air conditioning takes {a('hot_day_range_loss_pct')} % of the battery, and {a('duties_short', 'hot day')} of {a('duties')} buses need a midday recharge.",
            f"Bus life matters most: at {n0(life_long['life_years'])} years, not {n0(life_used['life_years'])}, going slowly is cheaper, so our case rests on delivery.",
        ],
    ),
    dict(
        time="4:15-4:25",
        title="The answer",
        serves="Path",
        page="The answer, on the bus: the last gas bus leaves",
        numbers=(
            f"The last gas bus leaves in {credible_year} at {best_rate} buses a year; at {slow_rate} a year, in {year_at_slow_rate}, the stop-loss."
        ),
        say=[
            f"Madrid's last gas bus leaves in {credible_year}; if the orders or the grid commitments slip, the stop-loss is {year_at_slow_rate}.",
        ],
    ),
    dict(
        time="4:25-4:55",
        title="Monday",
        serves="Investment, implementation",
        page="Chapter 'Monday': the five actions",
        numbers=(
            f"Five actions: request the File 3 shortfall of {critical}, {shortfall} MW ({grid_mw} MW once Sanchinarro's announced {sanch_mw} MW arrives; {n1(p_32['grid_meur'])} M€); {best_rate} electric buses a year; "
            f"managed charging; the re-cut with {reserve} reserve buses; the loan talks, with {a('city_meur_a_year', P32)} M€ a year from the city and the Consorcio as a condition."
        ),
        say=[
            f"On Monday, EMT should do five things. Request the extra {shortfall} megawatts for the {n_critical} depots.",
            f"Launch a tender for {best_rate} electric buses a year.",
            "Switch on the charging software at the first converted depot.",
            f"Rearrange the timetable with the {reserve} spare buses.",
            "And open loan talks with the city and the transport authority.",
        ],
    ),
]
# the pitch must fit five minutes: count the words that are spoken, at a calm 140 words a minute
WORDS_A_MINUTE = 140
spoken = sum(
    len(line.split())
    for p in parts
    for line in p["say"]
    if not line.startswith("If asked")
)
spoken_seconds = round(60 * spoken / WORDS_A_MINUTE)
if spoken_seconds > 300:
    raise SystemExit(
        f"the pitch is {spoken} words, {spoken_seconds} s at {WORDS_A_MINUTE} words a minute: cut it to five minutes"
    )

# ---------- what to say ----------
outline = [
    "# The pitch: five minutes, spoken over the page",
    "",
    "> Written by `build_deck.py` from the tables. Do not edit by hand: change the builder and run it again,"
    " so these notes, the page and the files never disagree.",
    "",
    "The pitch is Deliverable 5, the native PowerPoint `pipeline/output/Pitch_The_Datathoners.pptx` (D-088),"
    " written by `build_pptx.py` from the story page, which is submitted beside it as the live version"
    " (`pipeline/output/Madrid_Simulation.html`): one sentence per step, the simulation behind it,"
    " and the spoken lines below in the deck's speaker notes."
    " You speak as a consultant to EMT: each part says what to do, why, and what it costs."
    " The brief asks the pitch to state the recommended path and its critical conditions, to show which"
    " assumptions matter, and to turn the analysis into investment and implementation choices."
    " Each part is marked with the one it serves.",
    "",
    f"The spoken lines are {spoken} words: {spoken_seconds // 60}:{spoken_seconds % 60:02d} at {WORDS_A_MINUTE} words a minute,"
    " the pitch's limit is 5:00, so rehearse it against a clock. The builder stops if the words go past five minutes.",
    "",
    "| # | Time | Part | Serves |",
    "|---|---|---|---|",
]
outline += [
    f"| {i} | {p['time']} | {p['title']} | {p['serves']} |"
    for i, p in enumerate(parts, 1)
]
outline += ["", "---", ""]
for i, p in enumerate(parts, 1):
    outline += [
        f"## {i}. {p['title']} ({p['time']})",
        "",
        f"**On the page:** {p['page']}",
        "",
        f"**The numbers behind it:** {p['numbers']}",
        "",
        "**Say:**",
    ]
    outline += [f"- {line}" for line in p["say"]]
    outline += [""]
outline += [
    "## To prepare",
    "",
    "- `presentation_guidelines.md` beside this file says how to run the page, what to do if it fails, and the questions to expect.",
    "- If the analysis changes, run the notebooks, then `path_2032.py`, then the page builder and `build_deck.py`: the page and these notes follow.",
    "",
]
(HERE / "pitch_outline.md").write_text("\n".join(outline), encoding="utf-8")

# ---------- how to present ----------
guide = [
    "# Presentation guidelines",
    "",
    "> Written by `build_deck.py`. Do not edit by hand.",
    "",
    "## What you present from",
    "",
    "- **The story page**, `pipeline/output/Madrid_Simulation.html` (D-070): one screen, one sentence per step, the simulation behind it."
    " Open it by double-click; it needs no internet.",
    "- **The BI page**, `pipeline/output/EMT_BI_Visualisation.html` (Deliverable 3): the same simulation, free to play, with the brief's four views."
    " Open it for questions about the data, after the five minutes.",
    "",
    "## Running the page",
    "",
    "- Full screen (F11) before you start. The page opens on the bus with the title only.",
    "- **Space or the right arrow**: the next step. **Left arrow**: one step back. **Page Down and Page Up**: a whole chapter.",
    "- A click on the thin bar at the bottom jumps to that chapter. The bar is faint until the mouse is over it.",
    "- Nothing moves on by itself. Say the sentence, then press.",
    "- In the bus chapter, wait a few seconds after 'It stops': the battery bar empties, the bus turns red and halts."
    " On the next step the reserve bus arrives and the bus sets off; on the one after, it is still driving at the minute it had stopped.",
    "- **Explore** (bottom right) shows the sources, the data cards and the sliders. Use it for questions, not during the five minutes;"
    " for the brief's four views, open the BI page.",
    "- After Monday there is one more chapter, 'Questions': the CO2 figure, the air, the battery, the electricity price, grants, the 2025 blackout and what is not covered,"
    " each with its picture. Do not show it in the five minutes; click the last part of the bar when a question comes.",
    "- By day the page is warm white with the city in black; at night the same picture is inverted. Green is electric, grey is gas, red is out of battery.",
    "",
    "## The five minutes",
    "",
    "| Time | Part | On the page | Serves |",
    "|---|---|---|---|",
]
guide += [
    f"| {p['time']} | {p['title']} | {p['page']} | {p['serves']} |" for p in parts
]
guide += [
    "",
    "What to say on each is in `pitch_outline.md`.",
    "",
    "## Rules for the words",
    "",
    "- You are advising a client. Every part ends on what EMT should do, why, and what it costs.",
    "- Say the number and its reason in the same sentence. Never a count on its own.",
    f"- Say plainly that {s1_year} would avoid more CO2, and that it cannot be delivered. Do not let the audience find it.",
    "- Say the answer first and last: the year, and the five actions.",
    "- One step on the page for each line of the notes, in the same order. Say the line, let the picture move, then press.",
    "- Kept for questions, with their pictures in the last chapter: the payback, the cash peak, a night without grid, the grid time, the CO2 figure, air, the battery, prices, grants.",
    "- Say the limits when you show the cost, once, without apology: " + LIMITS,
    "",
    "## If something fails",
    "",
    "- The page is one file. Keep a second copy on the desktop and on a USB stick, and open it in Chrome or Edge.",
    "- A step shows the wrong view: press the left arrow, then the right arrow; the step sets its own view again.",
    "- You lose your place: click the bar at the bottom at the chapter you want.",
    "- The computer is slow: stay at the city level (the bar's later chapters) and speak the bus part without the close-up.",
    "",
    "## Questions to expect",
    "",
    f"- **Why not {s1_year}?** It needs {most_in_a_year} electric buses in one year; EMT's best year for all buses is {best_rate}. No tested rate reaches {s1_year}.",
    f"- **Is {s1_year} not greener?** Yes: {thousand(p_s1['co2_avoided_t'])} tonnes avoided against {thousand(p_32['co2_avoided_t'])}. It also costs the same. It fails on delivery, not on merit, and it would scrap {n1(p_s1['early_value_meur'])} M€ of gas buses early.",
    f"- **Why not just keep {S0_NAME}?** Same {n0(p_32['capex_meur'])} M€, but {thousand(p_s0['co2_avoided_t'])} tonnes avoided instead of {thousand(p_32['co2_avoided_t'])}, and gas buses until {int(p_s0['first_year_100_pct'])}.",
    f"- **What does {credible_year} cost?** {capex} M€ over ten years, against {n1(p_s1['capex_meur'])} M€ and {n1(p_s0['capex_meur'])} M€. "
    + LIMITS,
    f"- **Is the grid in the cost?** Yes: {n1(p_32['grid_meur'])} M€ for {grid_mw} MW at the central cost per MW; the {grid_mw} MW counts Sanchinarro's announced {sanch_mw} MW, "
    f"and against File 3 the {n_critical} depots are {shortfall} MW short. With no grid cost or twice it, S1 capex is {n1(grid_sweep[0])} to {n1(grid_sweep[-1])} M€. "
    "It is small; the time it takes is the risk, so the request comes first.",
    f"- **Where do the {reserve} buses come from?** EMT's reserve: buses it owns that are in no duty on the reference day. The fleet does not grow.",
    "- **What is the connection number?** Contracted power from EMT's February 2025 electricity tender: a billing limit, not cable capacity; reading it as the site's physical limit is an assumption (AS-004). "
    f"La Elipa's is its planned substation. In File 3 they add to {connection} MW: {contracted} MW contracted, {planned} MW planned.",
    f"- **Which assumptions failed?** Three tests: the depot runs were left out ({over_service} buses over range became {over_runs}), solar was taken as enough to cover the power gap, and one line's bus size rested on weak evidence. Each was fixed or replaced.",
    f"- **What could change the answer?** Bus life. At {n0(life_long['life_years'])} years instead of {n0(life_used['life_years'])}, {S0_NAME} is cheaper: {n1(life_long['s0_capex_meur'])} M€ against {n1(life_long['s1_capex_meur'])} M€ for {s1_year}. "
    "That is why our case rests on what can be delivered, not on cost.",
    f"- **Did the whole method run on the other cities?** No. The lines step did; the recipe lists the {recipe_city} inputs a city supplies for the depot and cost steps.",
    f"- **What about running costs?** Outside capex, on sourced prices: {n1(asked('running_meur_year', NOW))} M€ a year today, {n1(asked('running_meur_year', EL))} M€ all electric. Our path saves {run_saving} M€ by {last_year}, {n0(asked('running_saving_meur_more_than_s0', P32))} M€ more than {S0_NAME}. The modelled gas bill is {n1(asked('gas_bill_meur_year', NOW))} M€; EMT paid {n1(asked('emt_gas_bill_2024_meur'))} M€ in 2024.",
    f"- **Does it pay for itself?** Not quite. The extra price of an electric bus is repaid in {n1(asked('premium_payback_years'))} years; the bus lasts {bus_life_years}. The gap is about {n0(asked('premium_not_covered_meur'))} M€ for the whole fleet. Maintenance rests on one study (Hooftman, Messagie and Coosemans, {maint_study_year}), so say it is a proxy.",
    f"- **Is the CO2 figure fair?** It is on the low side. It counts the gas at the tailpipe and already takes off the CO2 of the electricity the buses use, {a('electricity_pct_of_gas', P32)} % of the saving. It leaves out the gas supply chain ({n0(asked('gas_chain_pct'))} % more) and battery production. With both, our path avoids {n0(asked('avoided_with_both_low_kt', P32))} to {n0(asked('avoided_with_both_high_kt', P32))} kt, not {n0(p_32['co2_avoided_t'] / 1e3)} kt. If Spain's grid reaches its 2030 target, {n0(asked('avoided_kt', P32))} kt before those two.",
    f"- **Does it clean Madrid's air?** A little: {n0(asked('nox_avoided_t', P32))} tonnes of NOx in the decade. Madrid's highest station is at {n0(asked('madrid_no2_highest_2025'))}: under today's limit of {n0(asked('madrid_no2_limit'))}, above the {n0(asked('eu_no2_limit_2030'))} that applies from 2030. So it helps, but the main case is CO2.",
    f"- **What is the cleaner air worth in euros?** Little, and we say so. At the European Commission's published damage costs the NOx and the particles avoided are worth {a('air_value_low_meur', P32)} to {a('air_value_high_meur', P32)} M€ in the decade, at most {a('air_value_high_pct_of_capex', P32, 1)} % of the plan. Modern gas buses are already clean at the tailpipe; our rates are from two new buses on a test bench, so it is a floor. Cleaner air does not pay for the plan. CO2 and the {n0(asked('eu_no2_limit_2030'))} limit from 2030 do.",
    f"- **Who does what, and when?** In 2026 EMT files the three grid requests, launches the tender and opens the loan talks with the City Council and the Consorcio; the distributor must answer in {a('grid_proposal_days')} days. The depots go all electric in this order: {depot_years}. One rule holds every year: no bus is delivered to a depot before its grid connection is in service. The loan is repaid by {int(asked('loan_end_year', P32))}. The report has the table, with the owner and the gate for each year.",
    "- **What is outside this study?** Four things that come next: the procurement strategy, staff training and the unions, the legal frame for the city's payment, and the end of life of the batteries. We sized the plan; we did not design its delivery. We would also check our figures against the data of the electric buses EMT already runs before the tender is written.",
    f"- **What about the batteries?** EMT asks for a {n0(asked('warranty_years'))}-year warranty; the bus lasts {bus_life_years}. A new battery is up to {n0(asked('pack_keur'))} thousand € a bus, and for buses bought from 2028 it falls after {last_year}.",
    f"- **How is it paid for?** {a('renewal_anyway_meur', P32)} M€ is what the same buses would cost as gas buses: EMT renews its fleet anyway. The extra {a('borrowed_extra_meur', P32)} M€ is borrowed as it is spent. The debt peaks at {a('debt_peak_meur', P32)} M€ in {int(asked('debt_peak_year', P32))} and is cleared by {int(asked('loan_end_year', P32))}: the running cost saved repays {a('saving_meur_a_year', P32)} M€ a year once the fleet is electric, and the city and the Consorcio would add {a('city_meur_a_year', P32)} M€ a year, {a('city_cent_per_trip', P32, 1)} cents a trip, a condition of the plan they have not yet agreed.",
    f"- **Is {a('renewal_anyway_meur', P32)} M€ really in EMT's budget?** It is {a('renewal_anyway_meur_a_year', P32)} M€ a year. EMT invested {a('emt_investment_2025_meur', d=1)} M€ in 2025 and {a('emt_investment_2024_meur')} M€ in 2024, and its draft 2027 budget has {a('emt_investment_2027_budget_meur', d=1)} M€. It is a cost EMT cannot avoid on any path, not money already set aside.",
    f"- **Why a loan, and from whom?** The EIB lends up to {a('eib_max_share_pct')} % of a project and lent EMT {a('eib_loan_meur')} M€ over {a('loan_years')} years in 2024. Our peak debt is {a('debt_peak_pct_of_capex', P32)} % of the plan. The rate, {a('loan_rate_pct')} %, is our assumption; the Madrid region paid {a('region_green_bond_coupon_pct', d=1)} % on a green bond in 2026.",
    f"- **Who has to agree?** The Consorcio, above all. It paid EMT {a('crtm_payment_2025_meur', d=1)} M€ in 2025; the City Council paid {a('city_contribution_2025_meur', d=1)} M€. If the Consorcio cuts what it pays per km as EMT's costs fall, the saving cannot repay the loan. That condition is the first thing to settle.",
    f"- **The saving is 85 to 44 on the page, and {a('saving_meur_a_year', P32)} here. Which?** Both. The page uses the brief's rule of one weekday times 365. For the loan we use the km EMT really runs, {a('km_published_pct_of_modelled')} % of that.",
    f"- **Why not grants?** They are small or closed. The Next Generation grants ended in 2025 ({a('prtr_buses_grant_meur')} M€ for {a('prtr_buses')} buses in all of Spain). The EU charging call is closed. The draft Social Climate Plan has {a('social_climate_fleets_meur', d=1)} M€ for all of Spain's city buses to 2032. Apply for them, but do not build the plan on them.",
    f"- **Why not lease the buses?** It is a real option: a Spanish operator signed a lease framework of {a('lease_framework_meur')} M€ in 2026 that also moves the battery risk to the lessor. It costs more than an EIB loan, so we keep it as the fallback if the loan is smaller than planned.",
    f"- **Is EMT already planning this?** Its draft 2027 budget has {a('emt_buses_2027_budget')} electric buses and {a('emt_investment_2027_budget_meur', d=1)} M€ of investment. Our path also buys {a('path_buses_2027', P32)} buses in 2027. The step up comes in {mid_year}.",
    f"- **What if there is no grid for a night?** Each bus keeps what its day left in the battery, and {a('spare_buses')} spare buses are full. All electric, up to {a('trips_run_pct', EL)} % of the next day's trips still run; in {mid_year}, with gas buses, {a('trips_run_pct', str(mid_year))} %. It is an upper bound: it lets any bus take any duty of its size. Until {credible_year} the gas buses are the reserve; after that each depot needs a second grid feed, as Carabanchel has. In the blackout of 2025, which lasted up to {a('blackout_2025_hours', d=1)} hours, EMT's buses carried about {a('emt_passengers_blackout_day_m')} million people, a record.",
    f"- **What about a very hot or cold day?** A hot day takes {a('hot_day_range_loss_pct')} % of the range (one study, Valencia): {a('duties_short', 'hot day')} of {a('duties')} buses fall short, by {a('topup_km_average', 'hot day')} km on average. A cold day is about the same: {a('duties_short', 'cold day')}. The fix is a top-up at midday ({a('topup_minutes_average', 'hot day')} minutes of charging on average, plus the drive to the depot), which needs a summer re-cut, and a tender that states the range on the worst day.",
    f"- **And when the battery is old?** At {a('battery_soh_warranty_pct')} % of capacity, {a('duties_short', 'aged battery')} buses fall short on a normal day and {a('duties_short', 'hot day, aged battery')} on a hot one. That is why the tender asks for the range at the end of the warranty, and why the new battery is in the risk list.",
    f"- **What if the grid connection is late?** We assume {a('grid_connection_years')} years; the one study that covers Spain says 'multiple years'. By law the distributor answers in {a('grid_proposal_days')} days; the works take the time. The plan requests all {n_critical} in {plan_first_year}; the works come in stages, the first live in {grid_first_live} and the last in {grid_last_live}. The latest dates, {apply_years}, are the last moment a request still keeps the {credible_year} path; only the first has no time to spare. Until the power arrives a depot charges what its connection allows and keeps gas buses.",
    f"- **Which depot when, on your path?** {depot_years}. The works keep the dates of the {s1_year} scenario, so each depot is ready before its buses arrive.",
    f"- **What if electricity gets dearer?** It must rise {a('electricity_breakeven_pct')} %, to {a('electricity_breakeven_eur_mwh')} € per MWh, before energy stops being cheaper than gas. Maintenance still saves {a('maintenance_saving_meur_year', EL)} M€ a year. A 20 % rise takes the yearly saving from {a('running_saving_meur_year', EL)} to {a('saving_meur_year_electricity_+20pct', EL)} M€.",
    f"- **What if a depot fails, or a charger?** In the works test a depot can lose up to {a('places_lost_all_placed_pct')} % of its places and every bus still finds a place at another depot. A failed charger is a spare charger; a failed depot is that same move.",
    f"- **Are there enough spare buses?** {a('spare_buses')} buses are in no duty on the reference day, and the re-cut uses {reserve} more. Electric buses that are less available would need more; we did not model availability.",
    "- **And the Opportunity lines?** Six lines run further than the range and need a short top-up at the end of the route. Their chargers are not in the cost, and we say so.",
    f"- **What if a supplier cannot deliver?** At {slow_rate} a year the date is {year_at_slow_rate}, the stop-loss. Split the tender between makers, as EMT already does.",
    f"- **What does EMT get for the old gas buses?** Almost nothing. The only sale we found is {a('resale_lot_eur')} € for {a('resale_lot_buses')} broken gas vehicles in 2024, and in 2023 EMT gave {a('donated_buses_2023')} old buses away. At that price the {a('gas_buses_leaving', P32)} buses bring {a('resale_meur', 'floor', 1)} M€. Even at ten times that it is {a('resale_meur', 'ten times the floor', 1)} M€, under 1 % of the plan, so no number in the plan changes. The gas stations written off are not covered.",
    "- **What if the rules change?** A tighter air limit or an earlier EU date favours going faster; a cut in funds favours going slower. The yearly tender lets EMT speed up or slow down without changing the plan.",
    f"- **You do not discount. Does that change the answer?** No. Take everything EMT pays in the decade, capex, energy and maintenance, and bring each year back to 2025 at {a('rate_4_pct')} %: {a('cost_discounted_4pct_meur', 'S0')} M€ at {S0_NAME}, {a('cost_discounted_4pct_meur', P32)} M€ on our path, {a('cost_discounted_4pct_meur', 'S1')} M€ for {s1_year}. They are within {a('cost_spread_4pct_pct', d=1)} % of each other: going faster spends earlier and saves on running costs sooner. At {a('rate_2_pct')} % our path is the cheaper one, at {a('rate_6_pct')} % {S0_NAME} is, by {a('cost_above_s0_6pct_meur', P32)} M€. So cost does not choose between the paths. CO2 does.",
    f"- **What does going electric cost per tonne, against simply renewing with gas buses?** The extra is {n0(asked('electric_extra_meur'))} M€: the higher bus price and the depots. That is {n0(asked('electric_extra_eur_per_t', P32))} € a tonne on our path.",
    f"- **Is it really {best_rate} a year?** From {full_rate_year} the plan replaces {best_rate} gas buses a year; {best_rate} is EMT's best year for all buses, in {best_rate_year}. With the renewal of old electric buses the path buys up to {n0(asked('buses_bought_most', P32))} in {int(asked('buses_bought_most_year', P32))}, a little above EMT's record. Say it before they find it.",
    "- **Why not biomethane in the gas buses?** The brief counts only battery and hydrogen buses as zero-emission, so it cannot reach 100 %. We did not cost it.",
    f"- **What is your weakest point?** One weekday stands for the whole year. The km EMT really runs are {a('km_published_pct_of_modelled')} % of that, so our totals of energy and CO2 run high. Every path carries the same factor, so the comparison holds. Say it before they find it.",
    f"- **Has another city tried {s1_year}?** Berlin did, and dropped it. Its lesson is ours: depots, not buses, set the pace. Staff shortage was also a stated cause there.",
    f"- **How does this compare with EMT's own target?** Madrid's published target is {madrid_target} (File 1), and its latest wording covers the buses in service, not the whole fleet. "
    f"EMT's chief executive has since said {emt_target} and more than {a('emt_own_cost_estimate_meur')} M€. We find {credible_year} is possible at EMT's best delivery year, for {n1(p_32['capex_meur'])} M€ in 2026 to {last_year} at the brief's prices. The two figures do not cover the same things, so do not call ours cheaper.",
    f"- **What about the gas buses retired early?** On our path {n1(p_32['early_value_meur'])} M€ of their value is written off. It is not new spending, so it is shown beside capex, not in it.",
    "- **What is not covered?** Staff and workshop training, the gas stations written off, and how available electric buses are. Say so plainly.",
    "",
]
(HERE / "presentation_guidelines.md").write_text("\n".join(guide), encoding="utf-8")

print(
    f"{len(parts)} parts -> {HERE / 'pitch_outline.md'} and {HERE / 'presentation_guidelines.md'}"
)
