"""Write the speaking notes of the five-minute pitch and the presentation guidelines.

The pitch is given from the story page, pipeline/output/Madrid_Simulation.html; there is no
separate deck (decision D-060). This script writes what the presenter reads beforehand:

    pipeline/deliverables/pitch/pitch_outline.md             what to say, part by part
    pipeline/deliverables/pitch/presentation_guidelines.md   how to run the page, and the questions to expect

Every number in both files is read from Files 1-4 or the analysis tables in
pipeline/analysis/handoff/. The script only formats values; it does not add, count or divide them.

Run: pipeline/.venv/Scripts/python.exe -I pipeline/deliverables/pitch/build_deck.py
"""

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.common.tables import read_table  # noqa: E402

FILES = ROOT / "pipeline" / "analysis" / "files"
HANDOFF = ROOT / "pipeline" / "analysis" / "handoff"

f1 = read_table(FILES / "File_1.csv", keep_default_na=False)
f3 = read_table(FILES / "File_3.csv")
frozen = read_table(HANDOFF / "frozen_results.csv")
ledger = read_table(HANDOFF / "fleet_ledger_capex.csv")
recut = read_table(HANDOFF / "duty_recut_by_year.csv")
tests = read_table(HANDOFF / "roadmap_assumption_tests.csv")
paths = read_table(HANDOFF / "path_2032_summary.csv")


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
recut_s1 = one(
    recut[(recut["scenario"] == 1) & (recut["year"] == s1_year)],
    "the re-cut in S1's last year",
)
critical = ", ".join(f3.loc[f3["readiness_status"] == "Critical", "depot_name"])
p_s0 = one(paths[paths["path"] == "S0"], "S0 in path_2032_summary")
p_s1 = one(paths[paths["path"] == "S1"], "S1 in path_2032_summary")
p_32 = one(
    paths[paths["path"].str.startswith("2032")], "the 2032 path in path_2032_summary"
)
managed = n0(num("managed peak, all depots"))
n_critical = n0(num("depots rated Critical"))
LIMITS = (
    f"The {credible_year} path uses the ledger of NB2b at {best_rate} buses a year; its CO2 is interpolated and its "
    f"depot works and grid are timed as in the {s1_year} scenario."
)

# ---------- the parts of the pitch, in the order of the story page (D-056, D-060) ----------
parts = [
    dict(
        time="0:00-0:25",
        title="The answer",
        serves="Path",
        page="The opening and the first chapter: one bus, the city, the answer",
        numbers=(
            f"{n0(madrid['fleet_total'])} buses, {n0(madrid['n_bus_lines'])} lines, {n0(num('depots'))} depots; "
            f"the brief's scenario is {s1_year}; our answer is {credible_year}."
        ),
        say=[
            f"This is one bus in Madrid. EMT runs {n0(madrid['fleet_total'])}.",
            f"Can every one be zero-emission by {s1_year}? Technically yes. Credibly, {credible_year}.",
            "It costs the same as going faster and the same as today's pace. Three things explain it.",
        ],
    ),
    dict(
        time="0:25-1:05",
        title="The bus: range is not the limit",
        serves="Evidence",
        page="Chapter 'The bus': the bus and its battery through the day",
        numbers=(
            f"{n0(recut_s1['duties_short_timetable'])} of {n0(recut_s1['electric_duties_timetable'])} electric duties run short as "
            f"timetabled in {s1_year}; {n0(recut_s1['duties_short_recut'])} after the re-cut, with {n0(recut_s1['extra_buses'])} buses already in the fleet."
        ),
        say=[
            "We rebuilt a real weekday from EMT's timetable and followed every bus.",
            f"{n0(recut_s1['duties_short_timetable'])} of {n0(recut_s1['electric_duties_timetable'])} run out of battery.",
            f"Move trips between buses of the same line and {n0(recut_s1['duties_short_recut'])} do, with {n0(recut_s1['extra_buses'])} buses already in the fleet.",
            "Range is not the limit.",
        ],
    ),
    dict(
        time="1:05-2:05",
        title="The depots: power is the limit",
        serves="Evidence, conditions, investment",
        page="Chapter 'The depots': today, all at once, managed, reinforced",
        numbers=(
            f"{managed} MW with managed charging; {n_critical} of {n0(num('depots'))} depots Critical ({critical}); "
            f"grid reinforcement {n1(p_32['grid_meur'])} M€ of the total. The page shows each depot's connection and need as bars."
        ),
        say=[
            "At night the bus goes home. These bars are the power each depot has today.",
            "If every bus plugs in when it gets home, every depot is far over its connection.",
            f"Managed charging, which is software, brings the city to {managed} MW.",
            f"{n_critical} depots are still short. Reinforcing them is {n1(p_32['grid_meur'])} M€. It is cheap. It is slow. So it comes first.",
            "If asked: the connection is contracted power from EMT's February 2025 electricity tender, a billing limit and not cable capacity.",
        ],
    ),
    dict(
        time="2:05-2:50",
        title=f"The plan: why {credible_year}",
        serves="Path, conditions",
        page="Chapter 'The plan': the decade plays, depots and their lines turn green",
        numbers=(
            f"{s1_year} needs {most_in_a_year} electric buses in one year; EMT's best year is {best_rate}; "
            f"at that pace the last gas bus leaves in {credible_year}."
        ),
        say=[
            "Depots convert one at a time, with the works phased, and every bus stays in service.",
            f"{s1_year} would need {most_in_a_year} buses in one year. EMT's best year is {best_rate}.",
            f"At that pace the last gas bus leaves in {credible_year}.",
        ],
    ),
    dict(
        time="2:50-3:30",
        title="The cost",
        serves="Investment",
        page="Chapter 'The cost'",
        numbers=(
            f"Ten-year cost: today's pace {n1(p_s0['capex_meur'])} M€, our path {n1(p_32['capex_meur'])} M€, {s1_year} {n1(p_s1['capex_meur'])} M€. "
            f"Highest year: {n1(p_s0['highest_year_meur'])}, {n1(p_32['highest_year_meur'])} and {n1(p_s1['highest_year_meur'])} M€. "
            f"CO2 avoided: {thousand(p_s0['co2_avoided_t'])}, {thousand(p_32['co2_avoided_t'])} and {thousand(p_s1['co2_avoided_t'])} tonnes. "
            f"Cost per tonne: {n0(p_s0['eur_per_t'])}, {n0(p_32['eur_per_t'])} and {n0(p_s1['eur_per_t'])} €. "
            f"Gas buses written off early: {n1(p_s0['early_value_meur'])}, {n1(p_32['early_value_meur'])} and {n1(p_s1['early_value_meur'])} M€. "
            f"Our path: buses {n1(p_32['bus_meur'])} M€, depot works {n1(p_32['works_meur'])} M€, chargers {n1(p_32['charger_meur'])} M€, grid {n1(p_32['grid_meur'])} M€."
        ),
        say=[
            f"{n1(p_32['capex_meur'])} M€ over ten years. The same as {s1_year}, the same as today's pace: only when it is spent changes.",
            f"Our path's highest year is {n1(p_32['highest_year_meur'])} M€, against {n1(p_s1['highest_year_meur'])} M€ for {s1_year}.",
            f"It avoids {thousand(p_32['co2_avoided_t'])} tonnes of CO2, against {thousand(p_s0['co2_avoided_t'])} at today's pace, at {n0(p_32['eur_per_t'])} € a tonne against {n0(p_s0['eur_per_t'])} €.",
            f"If asked: {LIMITS}",
        ],
    ),
    dict(
        time="3:30-4:00",
        title="Trust",
        serves="Assumptions",
        page="Chapter 'Trust': the ticks and crosses",
        numbers=(
            f"{n0(num('NB4 cross-checks that pass'))} cross-checks between the four files pass; every entry of the assumptions "
            "register is tested or decided; three tests failed and were fixed or replaced; the day replay finds no bus short."
        ),
        say=[
            "Every assumption is in a register, and each one is tested or decided.",
            "Three tests failed, and each changed the plan: the runs to the depot, solar, one line's evidence.",
            "Then every bus is replayed through its day in every year, and none runs short.",
            "The one to watch is bus life.",
        ],
    ),
    dict(
        time="4:00-4:25",
        title="Other cities",
        serves="Evidence",
        page="Chapter 'Other cities': the method passes over four city maps",
        numbers=f"The timetable step ran on {peer_names}. Only that step ran there.",
        say=[
            f"The same timetable step ran on {peer_names}.",
            "For the depot and cost steps a new city supplies its own inputs: a timetable, its depots and connections, its prices.",
        ],
    ),
    dict(
        time="4:25-5:00",
        title="Monday",
        serves="Investment, implementation",
        page="Chapter 'Monday', then the close on the bus",
        numbers=f"Three actions: the grid request at {critical}; about {best_rate} electric buses a year; managed charging.",
        say=[
            f"Request the {n_critical} connections this year.",
            f"Tender {best_rate} electric buses a year.",
            "Managed charging from the first converted depot.",
            f"Zero-emission by {credible_year}.",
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
    "- **The page**, `pipeline/output/Madrid_Simulation.html`: one screen, a few words per step, the simulation behind them."
    " Open it by double-click; it needs no internet. It is the whole presentation: there is no separate deck.",
    "",
    "## Running the page",
    "",
    "- Full screen (F11) before you start. The page opens on the bus with the title only.",
    "- **Space or the right arrow**: the next step. **Left arrow**: one step back. **Page Down and Page Up**: a whole chapter.",
    "- A click on the thin bar at the bottom jumps to that chapter. The bar is faint until the mouse is over it.",
    "- Nothing moves on by itself. Say the sentence, then press.",
    "- **Explore** (bottom right) shows the sources, the data cards, the sliders and the appendix with the brief's four required views."
    " Use it for questions, not during the five minutes.",
    "- By day the page is warm white with the city in black; at night the same picture is inverted. Green is electric, grey is gas.",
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
    "- One idea per step. The screen carries the number; you carry the reason.",
    "- Say the answer first and last: the year, and the three actions.",
    "- Say the limits when you show the cost, once, without apology: " + LIMITS,
    "- Do not read the lists. Let them appear and name the one that matters.",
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
    f"{len(parts)} parts -> {HERE / 'pitch_outline.md'} and {HERE / 'presentation_guidelines.md'}"
)
