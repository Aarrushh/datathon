# Presentation guidelines

> Written by `build_deck.py`. Do not edit by hand.

## What you present from

- **The story page**, `pipeline/output/Madrid_Simulation.html` (D-070): one screen, one sentence per step, the simulation behind it. Open it by double-click; it needs no internet.
- **The BI page**, `pipeline/output/EMT_BI_Visualisation.html` (Deliverable 3): the same simulation, free to play, with the brief's four views. Open it for questions about the data, after the five minutes.

## Running the page

- Full screen (F11) before you start. The page opens on the bus with the title only.
- **Space or the right arrow**: the next step. **Left arrow**: one step back. **Page Down and Page Up**: a whole chapter.
- A click on the thin bar at the bottom jumps to that chapter. The bar is faint until the mouse is over it.
- Nothing moves on by itself. Say the sentence, then press.
- In the bus chapter, wait a few seconds after 'It stops': the battery bar empties, the bus turns red and halts. On the next step the reserve bus arrives and the bus sets off; on the one after, it is still driving at the minute it had stopped.
- **Explore** (bottom right) shows the sources, the data cards and the sliders. Use it for questions, not during the five minutes; for the brief's four views, open the BI page.
- After Monday there is one more chapter, 'Questions': the CO2 figure, the air, the battery, the electricity price, grants, the 2025 blackout and what is not covered, each with its picture. Do not show it in the five minutes; click the last part of the bar when a question comes.
- By day the page is warm white with the city in black; at night the same picture is inverted. Green is electric, grey is gas, red is out of battery.

## The five minutes

| Time | Part | On the page | Serves |
|---|---|---|---|
| 0:00-0:40 | The answer: 2032, and why not 2030 | The opening: one bus, the city, then bars for the buses 2030 needs against EMT's best year for all buses, the depots' managed peak against the power contracted today, and the answer | Path |
| 0:40-1:10 | The bus: range is not the limit | Chapter 'The bus': the bus drives its day, its battery runs out and it stops; then the re-cut, and it keeps driving | Evidence |
| 1:10-1:45 | The depots: power is the limit | Chapter 'The depots': the bars at each depot for today, all at once, managed, reinforced | Evidence, conditions, investment |
| 1:45-2:05 | The plan | Chapter 'The plan': the decade plays on our path, each depot's lines turn green in its year; the roadmap beside it: the year, the depot, who acts and what must come first | Path, conditions |
| 2:05-3:00 | The cost, and who pays | Chapter 'The cost': the four parts of the cost, bars for the running cost, the payback and the cash peak, then one bar split in two (what gas buses would cost anyway, the extra that is borrowed) and bars for who repays it each year | Investment |
| 3:00-3:20 | Other cities: the method and what it needs | Chapter 'Other cities': the method passes over four city maps | Evidence |
| 3:20-4:15 | Trust: what failed, and the bad days | Chapter 'Trust': the three failed tests, then bars for a hot day and for the morning after a night without grid, then the time each grid request has to spare, and bars for bus life | Assumptions, conditions |
| 4:15-4:25 | The answer | The answer, on the bus: the last gas bus leaves | Path |
| 4:25-4:55 | Monday | Chapter 'Monday': the five actions | Investment, implementation |

What to say on each is in `pitch_outline.md`.

## Rules for the words

- You are advising a client. Every part ends on what EMT should do, why, and what it costs.
- Say the number and its reason in the same sentence. Never a count on its own.
- Say plainly that 2030 would avoid more CO2, and that it cannot be delivered. Do not let the audience find it.
- Say the answer first and last: the year, and the five actions.
- One step on the page for each line of the notes, in the same order. Say the line, let the picture move, then press.
- Kept for questions, with their pictures in the last chapter: the payback, the cash peak, a night without grid, the grid time, the CO2 figure, air, the battery, prices, grants.
- Say the limits when you show the cost, once, without apology: The 2032 path uses the ledger of NB2b at 382 buses a year; its CO2 is interpolated and its depot works and grid are timed as in the 2030 scenario.

## If something fails

- The page is one file. Keep a second copy on the desktop and on a USB stick, and open it in Chrome or Edge.
- A step shows the wrong view: press the left arrow, then the right arrow; the step sets its own view again.
- You lose your place: click the bar at the bottom at the chapter you want.
- The computer is slow: stay at the city level (the bar's later chapters) and speak the bus part without the close-up.

## Questions to expect

- **Why not 2030?** It needs 483 electric buses in one year; EMT's best year for all buses is 382. No tested rate reaches 2030.
- **Is 2030 not greener?** Yes: 843 thousand tonnes avoided against 746 thousand. It also costs the same. It fails on delivery, not on merit, and it would scrap 110.3 M€ of gas buses early.
- **Why not just keep today's pace with the renewal floor?** Same 1,500 M€, but 564 thousand tonnes avoided instead of 746 thousand, and gas buses until 2035.
- **What does 2032 cost?** 1,500.1 M€ over ten years, against 1,499.2 M€ and 1,500.1 M€. The 2032 path uses the ledger of NB2b at 382 buses a year; its CO2 is interpolated and its depot works and grid are timed as in the 2030 scenario.
- **Is the grid in the cost?** Yes: 3.8 M€ for 25.6 MW at the central cost per MW; the 25.6 MW counts Sanchinarro's announced 8 MW, and against File 3 the 3 depots are 30.4 MW short. With no grid cost or twice it, S1 capex is 1,495.4 to 1,503.1 M€. It is small; the time it takes is the risk, so the request comes first.
- **Where do the 17 buses come from?** EMT's reserve: buses it owns that are in no duty on the reference day. The fleet does not grow.
- **What is the connection number?** Contracted power from EMT's February 2025 electricity tender: a billing limit, not cable capacity; reading it as the site's physical limit is an assumption (AS-004). La Elipa's is its planned substation. In File 3 they add to 50.9 MW: 30.9 MW contracted, 20 MW planned.
- **Which assumptions failed?** Three tests: the depot runs were left out (74 buses over range became 95), solar was taken as enough to cover the power gap, and one line's bus size rested on weak evidence. Each was fixed or replaced.
- **What could change the answer?** Bus life. At 15 years instead of 12, today's pace with the renewal floor is cheaper: 1,044.7 M€ against 1,378.7 M€ for 2030. That is why our case rests on what can be delivered, not on cost.
- **Did the whole method run on the other cities?** No. The lines step did; the recipe lists the 96 inputs a city supplies for the depot and cost steps.
- **What about running costs?** Outside capex, on sourced prices: 85.3 M€ a year today, 44.0 M€ all electric. Our path saves 278 M€ by 2035, 68 M€ more than today's pace with the renewal floor. The modelled gas bill is 26.5 M€; EMT paid 28.8 M€ in 2024.
- **Does it pay for itself?** Not quite. The extra price of an electric bus is repaid in 16.6 years; the bus lasts 12. The gap is about 157 M€ for the whole fleet. Maintenance rests on one study (Hooftman, Messagie and Coosemans, 2018), so say it is a proxy.
- **Is the CO2 figure fair?** It is on the low side. It counts the gas at the tailpipe and already takes off the CO2 of the electricity the buses use, 12 % of the saving. It leaves out the gas supply chain (20 % more) and battery production. With both, our path avoids 841 to 875 kt, not 746 kt. If Spain's grid reaches its 2030 target, 804 kt before those two.
- **Does it clean Madrid's air?** A little: 280 tonnes of NOx in the decade. Madrid's highest station is at 32: under today's limit of 40, above the 20 that applies from 2030. So it helps, but the main case is CO2.
- **What is the cleaner air worth in euros?** Little, and we say so. At the European Commission's published damage costs the NOx and the particles avoided are worth 4 to 12 M€ in the decade, at most 0.8 % of the plan. Modern gas buses are already clean at the tailpipe; our rates are from two new buses on a test bench, so it is a floor. Cleaner air does not pay for the plan. CO2 and the 20 limit from 2030 do.
- **Who does what, and when?** In 2026 EMT files the three grid requests, launches the tender and opens the loan talks with the City Council and the Consorcio; the distributor must answer in 30 days. The depots go all electric in this order: Carabanchel 2027, Sanchinarro 2028, Fuencarral 2030, Entrevías 2031, La Elipa 2032. One rule holds every year: no bus is delivered to a depot before its grid connection is in service. The loan is repaid by 2042. The report has the table, with the owner and the gate for each year.
- **What is outside this study?** Four things that come next: the procurement strategy, staff training and the unions, the legal frame for the city's payment, and the end of life of the batteries. We sized the plan; we did not design its delivery. We would also check our figures against the data of the electric buses EMT already runs before the tender is written.
- **What about the batteries?** EMT asks for a 10-year warranty; the bus lasts 12. A new battery is up to 77 thousand € a bus, and for buses bought from 2028 it falls after 2035.
- **How is it paid for?** 822 M€ is what the same buses would cost as gas buses: EMT renews its fleet anyway. The extra 678 M€ is borrowed as it is spent. The debt peaks at 426 M€ in 2031 and is cleared by 2042: the running cost saved repays 34 M€ a year once the fleet is electric, and the city and the Consorcio would add 22 M€ a year, 4.3 cents a trip, a condition of the plan they have not yet agreed.
- **Is 822 M€ really in EMT's budget?** It is 82 M€ a year. EMT invested 52.7 M€ in 2025 and 123 M€ in 2024, and its draft 2027 budget has 167.2 M€. It is a cost EMT cannot avoid on any path, not money already set aside.
- **Why a loan, and from whom?** The EIB lends up to 50 % of a project and lent EMT 50 M€ over 15 years in 2024. Our peak debt is 28 % of the plan. The rate, 4 %, is our assumption; the Madrid region paid 3.0 % on a green bond in 2026.
- **Who has to agree?** The Consorcio, above all. It paid EMT 776.8 M€ in 2025; the City Council paid 31.8 M€. If the Consorcio cuts what it pays per km as EMT's costs fall, the saving cannot repay the loan. That condition is the first thing to settle.
- **The saving is 85 to 44 on the page, and 34 here. Which?** Both. The page uses the brief's rule of one weekday times 365. For the loan we use the km EMT really runs, 82 % of that.
- **Why not grants?** They are small or closed. The Next Generation grants ended in 2025 (203 M€ for 837 buses in all of Spain). The EU charging call is closed. The draft Social Climate Plan has 381.4 M€ for all of Spain's city buses to 2032. Apply for them, but do not build the plan on them.
- **Why not lease the buses?** It is a real option: a Spanish operator signed a lease framework of 120 M€ in 2026 that also moves the battery risk to the lessor. It costs more than an EIB loan, so we keep it as the fallback if the loan is smaller than planned.
- **Is EMT already planning this?** Its draft 2027 budget has 65 electric buses and 167.2 M€ of investment. Our path also buys 65 buses in 2027. The step up comes in 2028.
- **What if there is no grid for a night?** Each bus keeps what its day left in the battery, and 87 spare buses are full. All electric, up to 66 % of the next day's trips still run; in 2028, with gas buses, 85 %. It is an upper bound: it lets any bus take any duty of its size. Until 2032 the gas buses are the reserve; after that each depot needs a second grid feed, as Carabanchel has. In the blackout of 2025, which lasted up to 18.5 hours, EMT's buses carried about 2 million people, a record.
- **What about a very hot or cold day?** A hot day takes 20 % of the range (one study, Valencia): 312 of 2,123 buses fall short, by 35 km on average. A cold day is about the same: 335. The fix is a top-up at midday (27 minutes of charging on average, plus the drive to the depot), which needs a summer re-cut, and a tender that states the range on the worst day.
- **And when the battery is old?** At 80 % of capacity, 312 buses fall short on a normal day and 757 on a hot one. That is why the tender asks for the range at the end of the warranty, and why the new battery is in the risk list.
- **What if the grid connection is late?** We assume 2 years; the one study that covers Spain says 'multiple years'. By law the distributor answers in 30 days; the works take the time. The plan requests all 3 in 2026; the works come in stages, the first live in 2028 and the last in 2030. The latest dates, Sanchinarro by 2026, Fuencarral by 2028, Entrevías by 2029, are the last moment a request still keeps the 2032 path; only the first has no time to spare. Until the power arrives a depot charges what its connection allows and keeps gas buses.
- **Which depot when, on your path?** Carabanchel 2027, Sanchinarro 2028, Fuencarral 2030, Entrevías 2031, La Elipa 2032. The works keep the dates of the 2030 scenario, so each depot is ready before its buses arrive.
- **What if electricity gets dearer?** It must rise 53 %, to 168 € per MWh, before energy stops being cheaper than gas. Maintenance still saves 31 M€ a year. A 20 % rise takes the yearly saving from 41 to 37 M€.
- **What if a depot fails, or a charger?** In the works test a depot can lose up to 47 % of its places and every bus still finds a place at another depot. A failed charger is a spare charger; a failed depot is that same move.
- **Are there enough spare buses?** 87 buses are in no duty on the reference day, and the re-cut uses 17 more. Electric buses that are less available would need more; we did not model availability.
- **And the Opportunity lines?** Six lines run further than the range and need a short top-up at the end of the route. Their chargers are not in the cost, and we say so.
- **What if a supplier cannot deliver?** At 300 a year the date is 2033, the stop-loss. Split the tender between makers, as EMT already does.
- **What does EMT get for the old gas buses?** Almost nothing. The only sale we found is 1,200 € for 2 broken gas vehicles in 2024, and in 2023 EMT gave 32 old buses away. At that price the 1,748 buses bring 1.0 M€. Even at ten times that it is 10.5 M€, under 1 % of the plan, so no number in the plan changes. The gas stations written off are not covered.
- **What if the rules change?** A tighter air limit or an earlier EU date favours going faster; a cut in funds favours going slower. The yearly tender lets EMT speed up or slow down without changing the plan.
- **You do not discount. Does that change the answer?** No. Take everything EMT pays in the decade, capex, energy and maintenance, and bring each year back to 2025 at 4 %: 1,729 M€ at today's pace with the renewal floor, 1,738 M€ on our path, 1,739 M€ for 2030. They are within 0.6 % of each other: going faster spends earlier and saves on running costs sooner. At 2 % our path is the cheaper one, at 6 % today's pace with the renewal floor is, by 35 M€. So cost does not choose between the paths. CO2 does.
- **What does going electric cost per tonne, against simply renewing with gas buses?** The extra is 678 M€: the higher bus price and the depots. That is 908 € a tonne on our path.
- **Is it really 382 a year?** From 2028 the plan replaces 382 gas buses a year; 382 is EMT's best year for all buses, in 2018. With the renewal of old electric buses the path buys up to 401 in 2031, a little above EMT's record. Say it before they find it.
- **Why not biomethane in the gas buses?** The brief counts only battery and hydrogen buses as zero-emission, so it cannot reach 100 %. We did not cost it.
- **What is your weakest point?** One weekday stands for the whole year. The km EMT really runs are 82 % of that, so our totals of energy and CO2 run high. Every path carries the same factor, so the comparison holds. Say it before they find it.
- **Has another city tried 2030?** Berlin did, and dropped it. Its lesson is ours: depots, not buses, set the pace. Staff shortage was also a stated cause there.
- **How does this compare with EMT's own target?** Madrid's published target is 2030 (File 1), and its latest wording covers the buses in service, not the whole fleet. EMT's chief executive has since said 2033 and more than 2,000 M€. We find 2032 is possible at EMT's best delivery year, for 1,500.1 M€ in 2026 to 2035 at the brief's prices. The two figures do not cover the same things, so do not call ours cheaper.
- **What about the gas buses retired early?** On our path 75.1 M€ of their value is written off. It is not new spending, so it is shown beside capex, not in it.
- **What is not covered?** Staff and workshop training, the gas stations written off, and how available electric buses are. Say so plainly.
