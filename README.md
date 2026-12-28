# Madrid bus transition

**Can all of Madrid's city buses be zero-emission by 2030? Not realistically. By 2032, yes, for about the same money.**

Madrid's bus company, EMT, runs 2,210 buses, and at the end of 2025 about four in five still ran on gas. A date nobody can deliver doesn't clean the air. So I looked for the earliest date that can really be delivered, and what has to be signed to get there.

This was my solo entry for the Kearney × IE Sustainability Datathon in November 2026. (Some files carry the entry's team name, "The Datathoners".)

[![The pace needed: going zero-emission by 2030 takes 483 new electric buses in 2028, against EMT's best year of 382. The 2032 path stays at 382.](pipeline/checks/verdicts/reports/shots/bi-msg-pace.png)](https://raw.githack.com/Aarrushh/datathon/main/pipeline/output/Madrid_Simulation.html)

▶ **[Open the presentation in your browser](https://raw.githack.com/Aarrushh/datathon/main/pipeline/output/Madrid_Simulation.html)**. A page called "One more step" comes up first. Click **Open the page** and the presentation starts.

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
