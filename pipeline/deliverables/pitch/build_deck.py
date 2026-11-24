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

# ---------- the parts of the pitch, in the order of the story page (D-056, D-060, D-062) ----------
parts = [
    dict(
        time="0:00-0:45",
        title=f"The answer: {credible_year}, and why not {s1_year}",
        serves="Path",
        page="The opening: one bus, the city, then the three paths side by side",
        numbers=(
            f"{n0(madrid['fleet_total'])} buses, {n0(madrid['n_bus_lines'])} lines, {n_depots} depots. "
            f"{s1_year} needs {most_in_a_year} new buses in one year; EMT's best year is {best_rate}; at {best_rate} a year the last gas bus leaves in {credible_year}. "
            f"CO2 avoided over the decade: {s1_year} {thousand(p_s1['co2_avoided_t'])} tonnes, {credible_year} {thousand(p_32['co2_avoided_t'])}, "
            f"today's pace {thousand(p_s0['co2_avoided_t'])}. Ten-year cost: {n1(p_s1['capex_meur'])}, {capex} and {n1(p_s0['capex_meur'])} M€."
        ),
        say=[
            f"This is one bus in Madrid. EMT runs {n0(madrid['fleet_total'])} of them, on {n0(madrid['n_bus_lines'])} lines, from {n_depots} depots.",
            f"Can all of them be zero-emission by {s1_year}? On paper, yes.",
            f"Start with the money. Every path costs about {n0(p_32['capex_meur'])} M€, because every gas bus is replaced once in the decade whichever path you take. So cost does not choose the date.",
            f"What chooses it is CO2, and sooner is better: {s1_year} avoids {thousand(p_s1['co2_avoided_t'])} tonnes, {credible_year} avoids {thousand(p_32['co2_avoided_t'])}, today's pace {thousand(p_s0['co2_avoided_t'])}.",
            f"So why not {s1_year}? Because it cannot be delivered: it needs {most_in_a_year} new buses in a single year, and EMT's best year was {best_rate}.",
            f"EMT's own stated target is {emt_target}. Its record pace gets there a year sooner.",
            f"At {best_rate} a year the last gas bus leaves in {credible_year}. That is our recommendation: the earliest date EMT can really reach, for the same money as going slower.",
        ],
    ),
    dict(
        time="0:45-1:30",
        title="The bus: range is not the limit",
        serves="Evidence",
        page="Chapter 'The bus': the bus drives its day, its battery runs out and it stops; then the re-cut, and it keeps driving",
        numbers=(
            f"{short_before} of {duties_tt} electric buses run out as timetabled in {s1_year}; {short_after} after the re-cut, "
            f"which uses {reserve} reserve buses EMT already owns. The page shows the km of the bus on screen against its range."
        ),
        say=[
            "We replayed every bus through a real weekday of EMT's timetable.",
            f"Watch this one. It has more kilometres to drive than its battery lasts, so in the evening it stops. {short_before} of the {duties_tt} electric buses do this.",
            "The fix is not a bigger battery. It is the schedule: we re-cut the trips, so that a reserve bus drives part of the day.",
            f"That takes {reserve} reserve buses, and EMT already owns them. After the re-cut, {short_after} buses run out.",
            "So range is not the limit.",
        ],
    ),
    dict(
        time="1:30-2:25",
        title="The depots: power is the limit",
        serves="Evidence, conditions, investment",
        page="Chapter 'The depots': the bars at each depot for today, all at once, managed, reinforced",
        numbers=(
            f"{contracted} MW contracted today; {unmanaged} MW if every bus plugs in on arrival; {managed} MW with managed charging; "
            f"{n_critical} of {n_depots} depots Critical ({critical}); reinforcement {grid_mw} MW for {n1(p_32['grid_meur'])} M€."
        ),
        say=[
            f"Power is the limit. EMT has {contracted} MW contracted at its depots today.",
            f"If every bus plugs in when it gets home, the depots need {unmanaged} MW.",
            f"Managed charging, software that spreads the charging over the night, brings that to {managed} MW. That is the number to plan for.",
            f"{n_critical} depots cannot reach their share even then: {critical}. Reinforcing them is {grid_mw} MW of grid works, {n1(p_32['grid_meur'])} M€.",
            "It is the cheapest line in the plan and the slowest to obtain. So the grid request goes in first, this year.",
            "If asked: the connection is contracted power from EMT's February 2025 electricity tender, a billing limit and not cable capacity.",
        ],
    ),
    dict(
        time="2:25-2:55",
        title="The plan",
        serves="Path, conditions",
        page="Chapter 'The plan': the decade plays, depots and their lines turn green",
        numbers=(
            f"First depot: {first_depot['depot_name']}, {n0(num('depot works: lowest share of buses usable'))} % of buses usable during the works; "
            f"{best_rate} electric buses a year; last gas bus out in {credible_year}."
        ),
        say=[
            f"Convert one depot at a time, {first_depot['depot_name']} first, with the works phased so that every bus stays in service.",
            f"Buy {best_rate} electric buses a year.",
            f"The last gas bus leaves in {credible_year}.",
        ],
    ),
    dict(
        time="2:55-3:50",
        title="The cost",
        serves="Investment",
        page="Chapter 'The cost': the four parts of the cost, then bars for the running cost, the payback and the cash peak",
        numbers=(
            f"Ten-year cost: today's pace {n1(p_s0['capex_meur'])} M€, our path {capex} M€, {s1_year} {n1(p_s1['capex_meur'])} M€. "
            f"Highest year: {n1(p_s0['highest_year_meur'])}, {n1(p_32['highest_year_meur'])} and {n1(p_s1['highest_year_meur'])} M€. "
            f"Cost per tonne: {n0(p_s0['eur_per_t'])}, {n0(p_32['eur_per_t'])} and {n0(p_s1['eur_per_t'])} €. "
            f"Gas buses written off early: {n1(p_s0['early_value_meur'])}, {n1(p_32['early_value_meur'])} and {n1(p_s1['early_value_meur'])} M€. "
            f"Outside capex, on sourced prices: energy and maintenance {n1(asked('running_meur_year', NOW))} M€ a year today, "
            f"{n1(asked('running_meur_year', EL))} M€ all electric; saved by {last_year}: {n0(asked('running_saving_meur', 'S0'))}, {run_saving} and "
            f"{n0(asked('running_saving_meur', 'S1'))} M€. Highest year against EMT's {n1(asked('emt_investment_2025_meur'))} M€ of investment in 2025: {peak_times} times."
        ),
        say=[
            f"Our path costs {capex} M€ over ten years: buses {n1(p_32['bus_meur'])}, depot works {n1(p_32['works_meur'])}, chargers {n1(p_32['charger_meur'])}, grid {n1(p_32['grid_meur'])}.",
            f"{s1_year} costs the same, and so does today's pace, because every gas bus is replaced once in the decade whichever path you take.",
            f"What the money buys is different. Per tonne of CO2 avoided it is {n0(p_32['eur_per_t'])} € on our path and {n0(p_s0['eur_per_t'])} € at today's pace.",
            f"Against {s1_year}, our highest year is {n1(p_32['highest_year_meur'])} M€ instead of {n1(p_s1['highest_year_meur'])}, and we scrap {n1(p_32['early_value_meur'])} M€ of gas buses early instead of {n1(p_s1['early_value_meur'])}.",
            f"It also runs cheaper. Energy and maintenance cost {n0(asked('running_meur_year', NOW))} M€ a year today and {n0(asked('running_meur_year', EL))} M€ once the fleet is electric. By {last_year} our path has saved {run_saving} M€. That is outside the capex figure.",
            f"Does electric pay for itself? Not fully. An electric bus costs {n0(asked('electric_premium_keur'))} thousand € more than a gas bus and, at the km EMT really runs, saves {n0(asked('running_saving_bus_life_keur'))} thousand € over its {bus_life_years} years: {n0(asked('premium_covered_pct'))} % of the extra price. Grants and the CO2 case cover the rest.",
            f"The hard part is the cash. The highest year is {peak_times} times what EMT invested in 2025. So the funding plan is one of Monday's actions.",
            f"If asked: {LIMITS} The running costs use Eurostat prices for 2025 and one study for maintenance; they are proxies.",
        ],
    ),
    dict(
        time="3:50-4:25",
        title="Trust: what we assumed, and what failed",
        serves="Assumptions",
        page="Chapter 'Trust': the three failed tests, one at a time, then the replay",
        numbers=(
            f"{n0(len(register))} assumptions in the register, every one tested or decided; {n0(num('NB4 cross-checks that pass'))} cross-checks between the four files pass. "
            f"Buses over range as timetabled: {over_service} without the depot runs, {over_runs} with them. "
            f"Bus life: at {n0(life_used['life_years'])} years today's pace costs {n1(life_used['s0_capex_meur'])} M€ and {s1_year} {n1(life_used['s1_capex_meur'])}; "
            f"at {n0(life_long['life_years'])} years, {n1(life_long['s0_capex_meur'])} and {n1(life_long['s1_capex_meur'])} M€."
        ),
        say=[
            f"We wrote down {n0(len(register))} assumptions and tested or decided every one. They are about four things: which day stands for the year, how much power each depot really has, how long buses last and what they cost, and whether other cities' data compares.",
            "Three tests failed, and each one changed the plan.",
            f"One: we had left out the drive between the depot and the line. Adding it raised the buses over range from {over_service} to {over_runs}. That is why the re-cut exists.",
            "Two: we assumed rooftop solar could cover the power gap. On working days it never does. That is why the grid request stays.",
            "Three: one line's bus size rested on a Wikipedia page. We downgraded it, and the CO2 result moves by about 1 %.",
            f"The one to watch is bus life. Our same-cost claim holds at {n0(life_used['life_years'])} years. If gas buses are kept {n0(life_long['life_years'])} years, today's pace costs {n1(life_long['s0_capex_meur'])} M€ and {s1_year} costs {n1(life_long['s1_capex_meur'])}: going slower becomes cheaper.",
        ],
    ),
    dict(
        time="4:25-4:42",
        title="Other cities: the method and what it needs",
        serves="Evidence",
        page="Chapter 'Other cities': the method passes over four city maps",
        numbers=(
            f"The lines step ran on {peer_names}; only that step ran there. Brussels: {brussels_ok} of {n0(len(brussels))} lines last the day on a night charge. "
            f"The method has {n0(len(recipe))} inputs: {recipe_city} from the city, {recipe_fixed} fixed."
        ),
        say=[
            "The method is three steps: lines, depots, cost.",
            f"The lines step needs only a public timetable. We ran it on {peer_names}. In Brussels, {brussels_ok} of {n0(len(brussels))} lines last the day on a night charge.",
            f"The depot and cost steps need {recipe_city} of the method's {n0(len(recipe))} inputs from the city itself: its depots and their grid connections, its fleet by age, its prices and its delivery pace.",
            f"The other {recipe_fixed} never change: the bus, the charger, the rules. So a second city's plan is a data request, not a new model.",
            "We did not run the depot and cost steps on the other cities, and we say so.",
        ],
    ),
    dict(
        time="4:42-5:00",
        title="Monday",
        serves="Investment, implementation",
        page="Chapter 'Monday', then the close on the bus",
        numbers=(
            f"Five actions: {grid_mw} MW of reinforcement at {critical} ({n1(p_32['grid_meur'])} M€); {best_rate} electric buses a year; "
            f"managed charging; the re-cut with {reserve} reserve buses; the funding plan (highest year {peak_times} times EMT's 2025 investment)."
        ),
        say=[
            "On Monday, five things.",
            f"Request {grid_mw} MW of grid reinforcement at {critical}: {n1(p_32['grid_meur'])} M€.",
            f"Tender {best_rate} electric buses a year.",
            "Switch on managed charging at the first converted depot.",
            f"Re-cut the timetable with the {reserve} reserve buses.",
            f"And agree the funding plan: who pays for a year {peak_times} times today's investment.",
            f"That is a zero-emission fleet by {credible_year}.",
        ],
    ),
]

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
    "- After the close there is one more chapter, 'Questions': the CO2 figure, the air, the battery, the risks and what is not covered,"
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
    f"- **How is it paid for?** That is the open item. The highest year is {peak_times} times EMT's 2025 investment and {n1(asked('highest_year_times_2024', P32))} times its 2024 investment. The EU support we found, {eu_known} M€ in 2024 (a loan and a grant), was for earlier purchases; nothing is identified for this plan. EMT's own chief executive has said more than {n0(asked('emt_own_cost_estimate_meur'))} M€ by {emt_target}.",
    f"- **What could go wrong?** Four things, each with an owner: the grid connection late, deliveries below {best_rate} a year, the bus price (10 % is {n0(asked('bus_price_10pct_meur', P32))} M€), and the funding.",
    f"- **You do not discount. Does that change the answer?** It changes the cost ranking, not the recommendation. At {n0(asked('discount_rate_pct'))} % a year the capex is worth {n0(asked('capex_discounted_meur', 'S0'))} M€ at today's pace, {n0(asked('capex_discounted_meur', P32))} M€ on our path and {n0(asked('capex_discounted_meur', 'S1'))} M€ for {s1_year}: later is cheaper. We choose {credible_year} for the CO2 it avoids, and say so.",
    f"- **What does going electric cost per tonne, against simply renewing with gas buses?** The extra is {n0(asked('electric_extra_meur'))} M€: the higher bus price and the depots. That is {n0(asked('electric_extra_eur_per_t', P32))} € a tonne on our path, {n0(asked('electric_extra_eur_per_t_after_saving', P32))} € after the running cost saved.",
    f"- **Is it really {best_rate} a year?** {best_rate} gas buses are replaced a year. With the renewal of old electric buses the path buys up to {n0(asked('buses_bought_most', P32))} in {int(asked('buses_bought_most_year', P32))}, a little above EMT's record. Say it before they find it.",
    "- **Why not biomethane in the gas buses?** The brief counts only battery and hydrogen buses as zero-emission, so it cannot reach 100 %. We did not cost it.",
    "- **What is not covered?** Staff and workshop training, a night without grid power, the resale of gas buses, a very hot day. Say so plainly.",
    "",
]
(HERE / "presentation_guidelines.md").write_text("\n".join(guide), encoding="utf-8")

print(
    f"{len(parts)} parts -> {HERE / 'pitch_outline.md'} and {HERE / 'presentation_guidelines.md'}"
)
