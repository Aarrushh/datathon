# UI vision notes

The user's own description of the finished visualisation, verbatim, given on 2026-11-16 during P2 Vision. Kept here so it can be reused in P3 (feature map). Not checked by any gate.

"Finish pristine data visualization is something, this is how I envision it. It's that we open the HTML file and it's like a super clean, minimal interface where you open it and the first thing you see is just a black outline, which is the map of the entire city. And then as this outline starts, we bring in our text and say like, the 2030 100% emission free challenge by Kearney, okay, or some bullshit like that, okay. And then from there we go on to introduce our 4 data sets, and we tell them how we use like the right kind of data analysis for the data set, like how we transformed it, what we found in each data set. Like we basically start setting up the context for every single part of the simulation. So all the little parts that I mentioned earlier as the goals and the deliverables, those will be start like we'll start explaining those, and we'll start explaining how the data sets connect together and how each part of the thing kind of plays into each other. And so first of all, we explain everything individually really quickly, and as we're explaining things individually, we're also connecting multiple data sets and models together. And then after we've explained all of that, we make the data visualization come to life, and you see the simulation of the city from 2026 all the way to 2035, day through night. And on top of that, you clearly see how all the different 4 data sets or all the different models we've built are working into the simulation, so the person can have the clearest view about what this transition plan is, and also understand the framework we are using to create this transition plan, so then we can talk about the reproducibility of it in other cities."

## How the user wants the work split (said on 2026-11-17, to use in P9)
"Eech person will be assigned a notebook and an output files with clear deliberables of what they have to show and produce. They will work on finishing up/adding on to/ editing and fixing one notebook and tis correpsonding output file."

Also from P2: "I first have to set up the whole project which outlines exactly what each person has to do. Then I will do the presentation and actual presentation ui and mapping after all data is done and frozen and the report is being written."

## Other ideas the user raised (to place in P3)
- Explore solar panels as a way to supply the extra power the depots need, in a notebook or the report; the task has to be delegated to someone.
- Re-cut the bus duties (reassign trips between buses) so that every bus finishes its day on its battery; today 93 of 2,098 duties run short in S1 2030 and no fix is calculated. Chosen over longer-battery buses (decision D-005).
- Dropped by the user on 2026-11-16: finding what EMT paid per bus and comparing bus makers ("I guess we don't have to find the model of the bus then since we have place holders with standard and 300km range and 240km").

## The new presentation (said on 2026-11-23, decision D-044)
"the final presentation is where I have strong views we need to change this current ui completely and I also want a brief on how the research report should be framed. The presentation should break this problem down into a lot fo smaller problems and this should be seen in our notebooks and output files and then on top of that the presentation in itself should not just be bombarding the judges with infomration I want it to be almost 3d and feels like a video game where you can look at a single bus see it change thoruhg the years as if in a video game whilst still giving a slideshow presentation type of feeling with a city simulation that you can zoom out of to see."

What the data allows (checked on `gw/integration`, 2026-11-23):
- A bus's day exists: `sim/duty_timeline.json` gives each of the 2,123 duties its route shapes, trip times and battery level after each trip.
- A bus's years exist per line: `line_year_state.csv` (technology by year), `depot_works_moves.csv` (temporary depot, S1), `sim/duty_battery.csv` (short or not, by year).
- No table links a real vehicle to a line, depot or duty, so "one bus" is one duty of one line.
- The day is the same weekday in every year.
- No building shapes and no stop coordinates in the analysis tables.

## How the report is framed (proposed 2026-11-23, accepted with D-044; the report stays the user's)
A decision memo on the same five questions as the page.
- Page 1: the answer and the three numbers behind it.
- Pages 2 to 4: one small question per half page: the method in one line, one figure, the number, the limit.
- Page 5: what could change the answer, and the recipe for another city.
- Annexes: the assumptions register and the methods.
- Start from the pitch outline, not the old draft: the old draft's numbers are from before the duty re-cut.
