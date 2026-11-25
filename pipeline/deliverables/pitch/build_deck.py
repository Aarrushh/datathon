"""Write the speaking notes of the five-minute pitch and the presentation guidelines.

The pitch is given from the story page, pipeline/output/Madrid_Simulation.html; there is no
separate deck (decision D-060). It speaks as a consultant to a client: each part says what EMT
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
slow_rate = max(
    int(k.split("_")[4])
    for k, _ in ASKED
    if k.startswith("last_cng_year_at_") and asked(k) == emt_target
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
parts = [
    dict(
        time="0:00-0:40",
        title=f"The answer: {credible_year}, and why not {s1_year}",
        serves="Path",
        page="The opening: one bus, the city, then bars for the CO2 of the three paths, the buses 2030 needs, and EMT's own target",
        numbers=(
            f"{n0(madrid['fleet_total'])} buses, {n0(madrid['n_bus_lines'])} lines, {n_depots} depots. "
            f"{s1_year} needs {most_in_a_year} new buses in one year; EMT's best year is {best_rate}; at {best_rate} a year the last gas bus leaves in {credible_year}. "
            f"CO2 avoided over the decade: {s1_year} {thousand(p_s1['co2_avoided_t'])} tonnes, {credible_year} {thousand(p_32['co2_avoided_t'])}, "
            f"today's pace {thousand(p_s0['co2_avoided_t'])}. Ten-year cost: {n1(p_s1['capex_meur'])}, {capex} and {n1(p_s0['capex_meur'])} M€. EMT's own target: {emt_target}."
        ),
        say=[
            f"This is one bus in Madrid, on its real timetable. EMT runs {n0(madrid['fleet_total'])} of them, on {n0(madrid['n_bus_lines'])} lines, from {n_depots} depots.",
            f"Can all of them be zero-emission by {s1_year}? On paper, yes.",
            f"Every path costs about {n0(p_32['capex_meur'])} M€, so cost does not choose the date. The question is how soon.",
            f"Sooner avoids more CO2: {thousand(p_s1['co2_avoided_t'])} tonnes by {s1_year}, {thousand(p_32['co2_avoided_t'])} by {credible_year}, {thousand(p_s0['co2_avoided_t'])} at today's pace.",
            f"But {s1_year} needs {most_in_a_year} new buses in one year, and EMT's best year is {best_rate}.",
            f"So our answer is {credible_year}: a year before EMT's own target, at the cost of going slower.",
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
            "We replayed every bus through a real weekday.",
            f"This one has more kilometres to drive than its battery lasts, so it stops. {short_before} of {duties_tt} do.",
            "The fix is the schedule, not a bigger battery: a reserve bus takes some of its trips.",
            f"{reserve} reserve buses that EMT already owns fix all {short_before}. On a normal day, range is not the limit.",
        ],
    ),
    dict(
        time="1:10-1:45",
        title="The depots: power is the limit",
        serves="Evidence, conditions, investment",
        page="Chapter 'The depots': the bars at each depot for today, all at once, managed, reinforced",
        numbers=(
            f"{contracted} MW contracted today; {unmanaged} MW if every bus plugs in on arrival; {managed} MW with managed charging; "
            f"{n_critical} of {n_depots} depots Critical ({critical}); reinforcement {grid_mw} MW for {n1(p_32['grid_meur'])} M€."
        ),
        say=[
            f"Power is the limit. EMT has {contracted} MW contracted at its depots today.",
            f"If every bus plugs in when it gets home, it needs {unmanaged}.",
            f"Software that spreads the charging over the night brings that to {managed}.",
            f"{n_critical} depots still cannot reach it: {critical}.",
            f"Reinforcing them is {grid_mw} MW for {n1(p_32['grid_meur'])} M€: cheap, but slow, so it is requested first.",
        ],
    ),
    dict(
        time="1:45-2:05",
        title="The plan",
        serves="Path, conditions",
        page="Chapter 'The plan': the decade plays, depots and their lines turn green; the depots listed in order with their year",
        numbers=(
            f"First depot: {first_depot['depot_name']}, {n0(num('depot works: lowest share of buses usable'))} % of buses usable during the works; "
            f"{best_rate} electric buses a year; last gas bus out in {credible_year}. All electric on our path: {depot_years}."
        ),
        say=[
            f"Convert one depot at a time, {first_depot['depot_name']} first, with every bus kept in service.",
            f"Replace {best_rate} gas buses a year, the pace EMT has already managed.",
            f"The last gas bus leaves in {credible_year}.",
        ],
    ),
    dict(
        time="2:05-3:00",
        title="The cost, and who pays",
        serves="Investment",
        page="Chapter 'The cost': the four parts of the cost, bars for the running cost, the payback and the cash peak, then one bar split in two (what gas buses would cost anyway, the extra that is borrowed) and bars for who repays it each year",
        numbers=(
            f"Ten-year cost: today's pace {n1(p_s0['capex_meur'])} M€, our path {capex} M€, {s1_year} {n1(p_s1['capex_meur'])} M€. "
            f"Cost per tonne: {n0(p_s0['eur_per_t'])}, {n0(p_32['eur_per_t'])} and {n0(p_s1['eur_per_t'])} €. "
            f"Energy and maintenance: {a('running_meur_year', NOW, 1)} M€ a year today, {a('running_meur_year', EL, 1)} all electric. "
            f"Highest year {n1(p_32['highest_year_meur'])} M€ against EMT's {a('emt_investment_2025_meur', d=1)} M€ of investment in 2025: {peak_times} times. "
            f"Financing: {a('renewal_anyway_meur', P32)} M€ is the same buses bought as gas buses; the extra {a('borrowed_extra_meur', P32)} M€ is borrowed as it is spent, "
            f"{a('loan_years')} years at {a('loan_rate_pct')} %. The debt peaks at {a('debt_peak_meur', P32)} M€ in {int(asked('debt_peak_year', P32))} and is cleared by {int(asked('loan_end_year', P32))} "
            f"with {a('saving_meur_a_year', P32)} M€ a year of running cost saved (at EMT's published km) and {a('city_meur_a_year', P32)} M€ a year from the city and the Consorcio."
        ),
        say=[
            f"It costs {n0(p_32['capex_meur'])} M€ over ten years, mostly buses.",
            f"Every path costs the same, but ours buys more: {n0(p_32['eur_per_t'])} € a tonne of CO2, against {n0(p_s0['eur_per_t'])} at today's pace.",
            f"It also runs cheaper: energy and maintenance fall from {a('running_meur_year', NOW)} to {a('running_meur_year', EL)} M€ a year.",
            f"Does electric pay for itself? Not fully: the savings repay {a('premium_covered_pct')} % of each bus's extra price.",
            f"And the cash is the hard part: the highest year is {peak_times} times what EMT invested in 2025.",
            f"So here is who pays. Gas buses would cost {a('renewal_anyway_meur', P32)} M€ anyway. The extra {a('borrowed_extra_meur', P32)} M€ is borrowed.",
            f"The savings repay {a('saving_meur_a_year', P32)} M€ a year. The city and the Consorcio add {a('city_meur_a_year', P32)}: {a('city_cent_per_trip', P32, 1)} cents a trip.",
        ],
    ),
    dict(
        time="3:00-3:55",
        title="Trust: what failed, and the bad days",
        serves="Assumptions, conditions",
        page="Chapter 'Trust': the three failed tests, then bars for a hot day and for the morning after a night without grid, then the time each grid request has to spare, and bars for bus life",
        numbers=(
            f"{n0(len(register))} assumptions in the register, every one tested or decided; {n0(num('NB4 cross-checks that pass'))} cross-checks between the four files pass. "
            f"Hot day: {a('hot_day_range_loss_pct')} % of the range lost, {a('duties_short', 'hot day')} of {a('duties')} buses short, {a('topup_minutes_average', 'hot day')} minutes of top-up on average; "
            f"with a battery at {a('battery_soh_warranty_pct')} % as well, {a('duties_short', 'hot day, aged battery')}. "
            f"Night without grid: {a('trips_run_pct', EL)} % of trips run all electric, {a('trips_run_pct', str(mid_year))} % in {mid_year}. "
            f"Grid connection: {a('grid_connection_years')} years assumed; latest request {apply_years}, so all three go in now. "
            f"At {slow_rate} buses a year the last gas bus leaves in {emt_target}. "
            f"Bus life: at {n0(life_used['life_years'])} years today's pace costs {n1(life_used['s0_capex_meur'])} M€ and {s1_year} {n1(life_used['s1_capex_meur'])}; "
            f"at {n0(life_long['life_years'])} years, {n1(life_long['s0_capex_meur'])} and {n1(life_long['s1_capex_meur'])} M€."
        ),
        say=[
            f"We wrote down {n0(len(register))} assumptions and tested or decided every one.",
            "Three tests failed, and each one changed the plan.",
            f"Then the bad days. A hot day takes {a('hot_day_range_loss_pct')} % of the range: {a('duties_short', 'hot day')} of {a('duties')} buses fall short.",
            "The fix is a midday top-up, a summer re-cut, and a battery sized for the worst day.",
            f"If the depots lose power for a night, up to {a('trips_run_pct', EL)} % of the next day's trips still run.",
            f"A grid connection takes about {a('grid_connection_years')} years, so all three requests go in this year.",
            f"If deliveries slip to {slow_rate} a year, the date is {emt_target}: still EMT's own target.",
            f"The one to watch is bus life: if EMT keeps buses {n0(life_long['life_years'])} years, not {n0(life_used['life_years'])}, the slower path becomes cheaper.",
        ],
    ),
    dict(
        time="3:55-4:15",
        title="Other cities: the method and what it needs",
        serves="Evidence",
        page="Chapter 'Other cities': the method passes over four city maps",
        numbers=(
            f"The lines step ran on {peer_names}; only that step ran there. Brussels: {brussels_ok} of {n0(len(brussels))} lines last the day on a night charge. "
            f"The method has {n0(len(recipe))} inputs: {recipe_city} from the city, {recipe_fixed} fixed."
        ),
        say=[
            "The method is three steps: lines, depots, cost.",
            f"The first needs only a timetable. We ran it on {peer_names}.",
            f"In Brussels, {brussels_ok} of {n0(len(brussels))} lines last the day on a night charge.",
            f"The other two need the city's own data, {recipe_city} of {n0(len(recipe))} inputs. So a second city is a data request, not a new model.",
        ],
    ),
    dict(
        time="4:15-4:45",
        title="Monday",
        serves="Investment, implementation",
        page="Chapter 'Monday', then the close on the bus",
        numbers=(
            f"Five actions: {grid_mw} MW of reinforcement at {critical} ({n1(p_32['grid_meur'])} M€); {best_rate} electric buses a year; "
            f"managed charging; the re-cut with {reserve} reserve buses; the loan talks and {a('city_meur_a_year', P32)} M€ a year from the city and the Consorcio."
        ),
        say=[
            f"On Monday, five things. Request the {grid_mw} MW of grid.",
            f"Tender {best_rate} electric buses a year, with the battery sized for the worst day.",
            "Switch on managed charging at the first converted depot.",
            f"Re-cut the timetable with the {reserve} reserve buses.",
            f"Open the loan talks, and ask the city and the Consorcio for {a('city_meur_a_year', P32)} M€ a year.",
            f"That is a zero-emission fleet by {credible_year}.",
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
if spoken_seconds > 270:
    raise SystemExit(
        f"the pitch is {spoken} words, {spoken_seconds} s at {WORDS_A_MINUTE} words a minute: cut it below 4:30"
    )

# ---------- what to say ----------
outline = [
    "# The pitch: five minutes, spoken over the page",
    "",
    "> Written by `build_deck.py` from the tables. Do not edit by hand: change the builder and run it again,"
    " so these notes, the page and the files never disagree.",
    "",
    "The pitch is given from `pipeline/output/Madrid_Simulation.html`. There is no separate deck."
    " You speak as a consultant to EMT: each part says what to do, why, and what it costs."
    " The brief asks the pitch to state the recommended path and its critical conditions, to show which"
    " assumptions matter, and to turn the analysis into investment and implementation choices."
    " Each part is marked with the one it serves.",
    "",
    f"The spoken lines are {spoken} words: {spoken_seconds // 60}:{spoken_seconds % 60:02d} at {WORDS_A_MINUTE} words a minute,"
    " which leaves time for the pictures to play. The builder stops if the words go past 4:30.",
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
    "- **The page**, `pipeline/output/Madrid_Simulation.html`: one screen, one sentence per step, the simulation behind it."
    " Open it by double-click; it needs no internet. It is the whole presentation: there is no separate deck.",
    "",
    "## Running the page",
    "",
    "- Full screen (F11) before you start. The page opens on the bus with the title only.",
    "- **Space or the right arrow**: the next step. **Left arrow**: one step back. **Page Down and Page Up**: a whole chapter.",
    "- A click on the thin bar at the bottom jumps to that chapter. The bar is faint until the mouse is over it.",
    "- Nothing moves on by itself. Say the sentence, then press.",
    "- In the bus chapter, wait a few seconds after 'It stops': the battery bar empties, the bus turns red and halts."
    " On the next step the reserve bus arrives and the bus sets off; on the one after, it is still driving at the minute it had stopped.",
    "- **Explore** (bottom right) shows the sources, the data cards, the sliders and the appendix with the brief's four required views."
    " Use it for questions, not during the five minutes.",
    "- After the close there is one more chapter, 'Questions': the CO2 figure, the air, the battery, the electricity price, grants, the 2025 blackout and what is not covered,"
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
    "- One sentence per step. Say it, let the picture move, then press.",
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
    f"- **Why not {s1_year}?** It needs {most_in_a_year} electric buses in one year; EMT's best year is {best_rate}. No tested rate reaches {s1_year}.",
    f"- **Is {s1_year} not greener?** Yes: {thousand(p_s1['co2_avoided_t'])} tonnes avoided against {thousand(p_32['co2_avoided_t'])}. It also costs the same. It fails on delivery, not on merit, and it would scrap {n1(p_s1['early_value_meur'])} M€ of gas buses early.",
    f"- **Why not just keep today's pace?** Same {n0(p_32['capex_meur'])} M€, but {thousand(p_s0['co2_avoided_t'])} tonnes avoided instead of {thousand(p_32['co2_avoided_t'])}, and gas buses until {int(p_s0['first_year_100_pct'])}.",
    f"- **What does {credible_year} cost?** {capex} M€ over ten years, against {n1(p_s1['capex_meur'])} M€ and {n1(p_s0['capex_meur'])} M€. "
    + LIMITS,
    f"- **Is the grid in the cost?** Yes: {n1(p_32['grid_meur'])} M€ for {grid_mw} MW. It is small; the time it takes is the risk, so the request comes first.",
    f"- **Where do the {reserve} buses come from?** EMT's reserve: buses it owns that are in no duty on the reference day. The fleet does not grow.",
    "- **What is the connection number?** Contracted power from EMT's February 2025 electricity tender: a billing limit, not cable capacity. La Elipa's is its planned substation.",
    f"- **Which assumptions failed?** Three tests: the depot runs were left out ({over_service} buses over range became {over_runs}), solar was taken as enough to cover the power gap, and one line's bus size rested on weak evidence. Each was fixed or replaced.",
    f"- **What could change the answer?** Bus life. At {n0(life_long['life_years'])} years instead of {n0(life_used['life_years'])}, today's pace is cheaper: {n1(life_long['s0_capex_meur'])} M€ against {n1(life_long['s1_capex_meur'])} M€ for {s1_year}.",
    f"- **Did the whole method run on the other cities?** No. The lines step did; the recipe lists the {recipe_city} inputs a city supplies for the depot and cost steps.",
    f"- **What about running costs?** Outside capex, on sourced prices: {n1(asked('running_meur_year', NOW))} M€ a year today, {n1(asked('running_meur_year', EL))} M€ all electric. Our path saves {run_saving} M€ by {last_year}, {n0(asked('running_saving_meur_more_than_s0', P32))} M€ more than today's pace. The modelled gas bill is {n1(asked('gas_bill_meur_year', NOW))} M€; EMT paid {n1(asked('emt_gas_bill_2024_meur'))} M€ in 2024.",
    f"- **Does it pay for itself?** Not quite. The extra price of an electric bus is repaid in {n1(asked('premium_payback_years'))} years; the bus lasts {bus_life_years}. The gap is about {n0(asked('premium_not_covered_meur'))} M€ for the whole fleet. Maintenance rests on one study, so say it is a proxy.",
    f"- **Is the CO2 figure fair?** It is on the low side. It counts the tailpipe only. With the gas supply chain ({n0(asked('gas_chain_pct'))} % more) and battery production, our path avoids {n0(asked('avoided_with_both_low_kt', P32))} to {n0(asked('avoided_with_both_high_kt', P32))} kt, not {n0(p_32['co2_avoided_t'] / 1e3)} kt. If Spain's grid reaches its 2030 target, {n0(asked('avoided_kt', P32))} kt.",
    f"- **Does it clean Madrid's air?** A little: {n0(asked('nox_avoided_t', P32))} tonnes of NOx in the decade. Madrid's highest station is at {n0(asked('madrid_no2_highest_2025'))}: under today's limit of {n0(asked('madrid_no2_limit'))}, above the {n0(asked('eu_no2_limit_2030'))} that applies from 2030. So it helps, but the main case is CO2.",
    f"- **What about the batteries?** EMT asks for a {n0(asked('warranty_years'))}-year warranty; the bus lasts {bus_life_years}. A new battery is up to {n0(asked('pack_keur'))} thousand € a bus, and for buses bought from 2028 it falls after {last_year}.",
    f"- **How is it paid for?** {a('renewal_anyway_meur', P32)} M€ is what the same buses would cost as gas buses: EMT renews its fleet anyway. The extra {a('borrowed_extra_meur', P32)} M€ is borrowed as it is spent. The debt peaks at {a('debt_peak_meur', P32)} M€ in {int(asked('debt_peak_year', P32))} and is cleared by {int(asked('loan_end_year', P32))}: the running cost saved repays {a('saving_meur_a_year', P32)} M€ a year once the fleet is electric, and the city and the Consorcio add {a('city_meur_a_year', P32)} M€ a year, {a('city_cent_per_trip', P32, 1)} cents a trip.",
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
    f"- **What if the grid connection is late?** We assume {a('grid_connection_years')} years; the one study that covers Spain says 'multiple years'. By law the distributor answers in {a('grid_proposal_days')} days; the works take the time. The latest dates are {apply_years}; we ask for all three in 2026, so only the first has no time to spare. Until the power arrives a depot charges what its connection allows and keeps gas buses.",
    f"- **Which depot when, on your path?** {depot_years}. The works keep the dates of the {s1_year} scenario, so each depot is ready before its buses arrive.",
    f"- **What if electricity gets dearer?** It must rise {a('electricity_breakeven_pct')} %, to {a('electricity_breakeven_eur_mwh')} € per MWh, before energy stops being cheaper than gas. Maintenance still saves {a('maintenance_saving_meur_year', EL)} M€ a year. A 20 % rise takes the yearly saving from {a('running_saving_meur_year', EL)} to {a('saving_meur_year_electricity_+20pct', EL)} M€.",
    f"- **What if a depot fails, or a charger?** In the works test a depot can lose up to {a('places_lost_all_placed_pct')} % of its places and every bus still finds a place at another depot. A failed charger is a spare charger; a failed depot is that same move.",
    f"- **Are there enough spare buses?** {a('spare_buses')} buses are in no duty on the reference day, and the re-cut uses {reserve} more. Electric buses that are less available would need more; we did not model availability.",
    "- **And the Opportunity lines?** Six lines run further than the range and need a short top-up at the end of the route. Their chargers are not in the cost, and we say so.",
    f"- **What if a supplier cannot deliver?** At {slow_rate} a year the date is {emt_target}. Split the tender between makers, as EMT already does.",
    f"- **What does EMT get for the old gas buses?** Almost nothing. The only sale we found is {a('resale_lot_eur')} € for {a('resale_lot_buses')} broken gas vehicles in 2024, and in 2023 EMT gave {a('donated_buses_2023')} old buses away. At that price the {a('gas_buses_leaving', P32)} buses bring {a('resale_meur', 'floor', 1)} M€. Even at ten times that it is {a('resale_meur', 'ten times the floor', 1)} M€, under 1 % of the plan, so no number in the plan changes. The gas stations written off are not covered.",
    "- **What if the rules change?** A tighter air limit or an earlier EU date favours going faster; a cut in funds favours going slower. The yearly tender lets EMT speed up or slow down without changing the plan.",
    f"- **You do not discount. Does that change the answer?** It changes the cost ranking, not the recommendation. At {n0(asked('discount_rate_pct'))} % a year the capex is worth {n0(asked('capex_discounted_meur', 'S0'))} M€ at today's pace, {n0(asked('capex_discounted_meur', P32))} M€ on our path and {n0(asked('capex_discounted_meur', 'S1'))} M€ for {s1_year}: later is cheaper. We choose {credible_year} for the CO2 it avoids, and say so.",
    f"- **What does going electric cost per tonne, against simply renewing with gas buses?** The extra is {n0(asked('electric_extra_meur'))} M€: the higher bus price and the depots. That is {n0(asked('electric_extra_eur_per_t', P32))} € a tonne on our path, {n0(asked('electric_extra_eur_per_t_after_saving', P32))} € after the running cost saved.",
    f"- **Is it really {best_rate} a year?** {best_rate} gas buses are replaced a year. With the renewal of old electric buses the path buys up to {n0(asked('buses_bought_most', P32))} in {int(asked('buses_bought_most_year', P32))}, a little above EMT's record. Say it before they find it.",
    "- **Why not biomethane in the gas buses?** The brief counts only battery and hydrogen buses as zero-emission, so it cannot reach 100 %. We did not cost it.",
    "- **What is not covered?** Staff and workshop training, the gas stations written off, and how available electric buses are. Say so plainly.",
    "",
]
(HERE / "presentation_guidelines.md").write_text("\n".join(guide), encoding="utf-8")

print(
    f"{len(parts)} parts -> {HERE / 'pitch_outline.md'} and {HERE / 'presentation_guidelines.md'}"
)
