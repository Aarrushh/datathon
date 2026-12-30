# Madrid bus transition

**Can all of Madrid's city buses be emission-free by 2030? Not realistically. By 2032, yes, for about the same money.**

Energy, transport · Solo entry, Kearney x IE Sustainability Datathon · November 2026

[![The pace needed: going zero-emission by 2030 takes 483 new electric buses in 2028, against EMT's best year of 382. The 2032 path stays at 382.](pipeline/checks/verdicts/reports/shots/bi-msg-pace.png)](https://raw.githack.com/Aarrushh/datathon/main/pipeline/output/Madrid_Simulation.html)

▶ **[Open the presentation in your browser](https://raw.githack.com/Aarrushh/datathon/main/pipeline/output/Madrid_Simulation.html)**. A page called "One more step" comes up first. Click **Open the page** and the presentation starts.

## The idea

Madrid's bus company, EMT, runs 2,210 buses. At the end of 2025, about four in five still ran on gas.

Making them all emission-free sounds like a question of buying new buses. It's bigger than that. Every electric bus needs a depot with enough power to charge it overnight, and a battery that lasts the whole day. And the buses have to arrive fast enough.

So I planned it the way a consultant would. What does it cost? Do people still get their bus every day? Can it really be built by then?

2030 turned out not to be realistic. A date nobody can deliver doesn't clean the air, so I looked for the earliest date that works, and what has to be signed to get there.

## What I did

- Planned how Madrid could make its 2,210 buses emission-free, weighing cost, convenience and feasibility as a consultant would; found 2032 was realistic
- Built a visual simulation of the buses, depots and charging
- Listed all 201 assumptions behind the plan, with how each one was tested or decided

I entered alone. Some files carry the entry's team name, "The Datathoners".

## What I found

- **2030 needs too many buses at once.** It takes 483 new electric buses in one year. EMT's best year for all buses is 382, in 2018.
- **2032 works at that best pace, and costs about the same.** Every path buys the same buses, only at different times.
- **The real limit is electricity, not battery range.** Even with charging spread over the night, the depots need 71 MW. They have 30.9 MW contracted today, and 20 MW more is planned at one depot.
- **The decision comes early.** If the bus orders and the grid connections aren't signed by the end of 2027, the city should switch to 2033.

| Path | Last gas bus leaves | Most gas buses replaced in a year | Cost, 2026 to 2035 | CO2 avoided |
|---|---|---|---|---|
| Everything by 2030 | 2030 | 483 | €1,499M | 843,000 tonnes |
| **My plan** | **2032** | **382** | **€1,500M** | **746,000 tonnes** |
| Go electric only as gas buses wear out | 2035 | 365 | €1,500M | 564,000 tonnes |

## What isn't true yet

- This is a datathon entry, not EMT's plan.
- 382 counts every kind of bus. The most zero-emission buses EMT has added in a year is 115, in 2024, so 2032 is still a big jump.
- The costs use the datathon's fixed prices. In real life, buying faster could cost more.
- The plan needs new grid connections working by 2028. That date is an assumption.
- It rests on 201 assumptions. They're all listed, with how each one was tested or decided, in [`pipeline/register/assumptions_register.csv`](pipeline/register/assumptions_register.csv).

## Everything you can open

| What | Open it | File in this repo |
|---|---|---|
| The presentation, with the simulation built in | [open in the browser](https://raw.githack.com/Aarrushh/datathon/main/pipeline/output/Madrid_Simulation.html) | [`pipeline/output/Madrid_Simulation.html`](pipeline/output/Madrid_Simulation.html) |
| The BI dashboard | [open in the browser](https://raw.githack.com/Aarrushh/datathon/main/pipeline/output/EMT_BI_Visualisation.html) | [`pipeline/output/EMT_BI_Visualisation.html`](pipeline/output/EMT_BI_Visualisation.html) |
| The written report (PDF) | [read it on GitHub](pipeline/deliverables/report/Analytical_Report_The_Datathoners.pdf) | `pipeline/deliverables/report/` |

> GitHub shows HTML files as source code. The browser links go through rawgit.hack, a free service that opens them as web pages. If you have cloned the repo, you can also open both files straight from your computer: each one is a single, self-contained file.

## What is in this repo

| Folder | What it holds |
|---|---|
| `pipeline/output/` | The finished pages: the presentation and the BI visualisation |
| `pipeline/` | The notebooks, the analysis code and the evidence behind every number |
| `groundwork/` | The project plan: vision, features, architecture, rules and tasks |
