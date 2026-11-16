from pathlib import Path
import shutil, json
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader

ROOT=Path('C:/Users/User/Desktop/Datathon')
OUT=ROOT/'output/pdf'; OUT.mkdir(parents=True,exist_ok=True)
ASSET=OUT/'assets'; ASSET.mkdir(exist_ok=True)
IMG=ASSET/'Madrid_simulation_concept.png'
shutil.copyfile('C:/Users/User/.codex/generated_images/01a1b08d-2f30-7482-b639-461e424ec741/exec-766fb08b-cd41-4c33-bc38-21f07d9cccd0.png',IMG)
for name,f in [('Body','arial.ttf'),('Bold','arialbd.ttf')]:
    pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+f))
pdfmetrics.registerFontFamily('Body',normal='Body',bold='Bold',italic='Body',boldItalic='Bold')
W,H=595.28,841.89; M=42; CW=W-2*M
NAVY='#132D46'; TEAL='#087E83'; BLUE='#2776BD'; GRAY='#536273'; LIGHT='#EDF4F6'; GOLD='#D99C25'
styles={
 'body':ParagraphStyle('body',fontName='Body',fontSize=10,leading=14,textColor=colors.HexColor(NAVY)),
 'small':ParagraphStyle('small',fontName='Body',fontSize=8.3,leading=11.5,textColor=colors.HexColor(GRAY)),
 'cell':ParagraphStyle('cell',fontName='Body',fontSize=9,leading=12,textColor=colors.HexColor(NAVY)),
 'white':ParagraphStyle('white',fontName='Bold',fontSize=9,leading=12,textColor=colors.white),
 'h':ParagraphStyle('h',fontName='Bold',fontSize=13,leading=17,textColor=colors.HexColor(TEAL)),
}
pdf=OUT/'Madrid_Bus_Transition_Team_Guide.pdf'
c=canvas.Canvas(str(pdf),pagesize=(W,H)); c.setTitle('Madrid Bus Transition | Team Guide');c.setAuthor('Datathon team working guide')
page=0;y=0; transcript=[]
def para(text,x,width,top,style='body'):
    p=Paragraph(text,styles[style]);_,h=p.wrap(width,1000);p.drawOn(c,x,top-h);return h
def text(s,style='body',gap=10):
    global y
    transcript.append(s);y-=para(s,M,CW,y,style)+gap
def start(kicker,title,subtitle):
    global page,y
    if page:
        assert y>=54,(page,y)
        c.showPage()
    page+=1;c.bookmarkPage(f'p{page}');c.addOutlineEntry(f'{page:02}  {title}',f'p{page}',level=0);c.setFillColor(colors.HexColor(NAVY));c.rect(0,H-13,W,13,fill=1,stroke=0)
    c.setFont('Bold',9);c.setFillColor(colors.HexColor(TEAL));c.drawString(M,H-43,kicker.upper())
    c.setFont('Bold',25);c.setFillColor(colors.HexColor(NAVY));c.drawString(M,H-78,title)
    y=H-95;text(subtitle,'small',19)
    c.setStrokeColor(colors.HexColor('#D6E2E7'));c.line(M,42,W-M,42)
    c.setFont('Body',8);c.setFillColor(colors.HexColor(GRAY));c.drawString(M,28,'MADRID BUS TRANSITION  /  TEAM READING GUIDE  /  08 NOV 2026');c.drawRightString(W-M,28,f'{page:02}')
    transcript.extend(['',f'# {page:02} {title}',subtitle])
def heading(s):text(s,'h',8)
def table(headers,rows,widths=None):
    global y
    widths=widths or [CW/len(headers)]*len(headers)
    data=[[Paragraph(str(z),styles['white']) for z in headers]]+[[Paragraph(str(z),styles['cell']) for z in r] for r in rows]
    t=Table(data,colWidths=widths,hAlign='LEFT');t.setStyle(TableStyle([
      ('BACKGROUND',(0,0),(-1,0),colors.HexColor(NAVY)),('VALIGN',(0,0),(-1,-1),'TOP'),
      ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#F0F5F7'),colors.white]),
      ('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),
      ('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8),
      ('LINEBELOW',(0,0),(-1,0),.5,colors.HexColor(NAVY)),]))
    _,h=t.wrap(CW,1000);t.drawOn(c,M,y-h);y-=h+15
    transcript.append(' | '.join(headers));transcript.extend(' | '.join(map(str,r)) for r in rows)
def callout(label,s):
    global y
    h1=Paragraph('<b>'+label+'</b><br/>'+s,styles['body']);_,h=h1.wrap(CW-26,1000)
    c.setFillColor(colors.HexColor('#E6F3EF'));c.roundRect(M,y-h-23,CW,h+23,7,fill=1,stroke=0)
    h1.drawOn(c,M+13,y-11-h);y-=h+36;transcript.extend([label,s])
def flow(items):
    global y
    n=len(items);gap=14;bw=(CW-gap*(n-1))/n; bh=62
    for i,(a,b) in enumerate(items):
        x=M+i*(bw+gap);c.setFillColor(colors.HexColor(LIGHT));c.roundRect(x,y-bh,bw,bh,6,fill=1,stroke=0)
        para('<b>'+a+'</b><br/>'+b,x+9,bw-18,y-10,'cell')
        if i<n-1:
            c.setStrokeColor(colors.HexColor(TEAL));c.line(x+bw+2,y-bh/2,x+bw+gap-2,y-bh/2)
            c.line(x+bw+gap-5,y-bh/2+3,x+bw+gap-2,y-bh/2);c.line(x+bw+gap-5,y-bh/2-3,x+bw+gap-2,y-bh/2)
    y-=bh+17
def source(s):text(s,'small',5)

start('01 / Read first','The challenge, in one page','A shared guide to the analysis behind our Madrid bus simulation. This is a team handbook, not the competition submission report.')
callout('Our central question','How can EMT Madrid reach a zero-emission bus fleet while keeping its service running, supplying enough charging power and making the cost and carbon trade-offs visible?')
text('The updated IE Sustainability Datathon brief is set by Kearney with IE. EMT and the other operators are <b>not project partners</b>: use public evidence and clearly labelled assumptions. The official brief controls all submission requirements.')
table(['What we must solve','What we must produce'],[
 ('<b>Bus line</b><br/>Daily work, buses needed, electric feasibility and charging strategy.','A reproducible line model covering every active EMT line on the reference day.'),
 ('<b>Depot</b><br/>Which lines it supports; energy, electrical power and upgrade needs.','A defensible line-to-depot allocation and full-BEV depot readiness assessment.'),
 ('<b>City fleet</b><br/>Who transitions first, when, at what cost and with what CO2 benefit.','Annual S0 and S1 trajectories for 2026-2035, including the 2030 milestone.'),
 ('<b>European comparison</b><br/>What is comparable and what Madrid can learn.','Madrid plus at least three eligible peers; at least one peer analysed through reproducible GTFS.')],[CW*.49,CW*.51])
heading('Scope and clocks')
text('<b>Network:</b> EMT urban buses, including active night, airport and special lines. Metro, rail and interurban buses are outside the model.<br/><b>Baseline:</b> end-2025 fleet. <b>Service day:</b> a documented eligible Tuesday or Wednesday within the timetable validity period. <b>Roadmap:</b> 2026-2035.')
text('<b>Zero-emission buses:</b> battery electric (BEV) and hydrogen fuel-cell (FCEV). CNG and biomethane are not zero-emission under this definition. Keep any hydrogen pathway separate from the battery charging model.')
source('Basis: supplied updated competition brief [B]; editable six-team workbook [W]. The long guide explains the work; the final main analytical report must be 3-5 pages, excluding references and annexes.')
text('<b>Reading route:</b> concept and lenses 2-3 / data 4-5 / models 6-11 / team ownership and parallel work 12-13 / integration and submission 14-15 / resources 16. Use the PDF bookmarks to jump between sections.','small')

start('02 / The experience','The map is our explanation','A simplified Madrid map becomes a window into the models: service, passengers, batteries, depots and the transition roadmap.')
iw=CW;ih=iw*1024/1536;c.drawImage(str(IMG),M,y-ih,width=iw,height=ih);y-=ih+9
source('AI-generated concept illustration: schematic geography, fictional routes, buses and depot locations; no measured results. The final readiness labels must be Ready / Upgrade / Critical.')
table(['What a viewer does','What the model must supply'],[
 ('Move the <b>time-of-day</b> slider','Scheduled bus positions; optionally simulated battery, charging and departure events.'),
 ('Select a line, bus or depot','Daily work, energy, feasibility, provenance and the assumptions behind the result.'),
 ('Switch the <b>transition year</b> or S0/S1','Fleet composition, investment, grid demand and CO2 outcomes for that scenario.'),
 ('Turn on a heat map','Observed demand at its available resolution, or a clearly labelled passenger-load scenario.')],[180,CW-180])
callout('The story we want to tell','“Here is today’s service. These duties can electrify first. This depot becomes the bottleneck. Changing the rollout or charging plan resolves some constraints, at this cost.”')

start('03 / System map','Six lenses, one evidence chain','Every lens answers a different question. Together they explain whether a transition is workable and who benefits.')
table(['Lens / owner','Question','Visible evidence'],[
 ('1. Service / T1','What work must the buses perform?','Routes, trips, daily kilometres, peak buses and inferred duties.'),
 ('2. People / T2','Where and when is service most needed?','Demand patterns, service pressure and optional access indicators.'),
 ('3. Energy / T3','Can vehicles finish and recharge?','Battery trajectories, depot load and missed-departure risk.'),
 ('4. Transition / T4','Which sequence balances constraints, cost and CO2?','S0/S1 roadmap, purchases, annual energy and emissions.'),
 ('5. Comparison / T5','What can we learn from comparable cities?','Normalised benchmark with explicit network boundaries.'),
 ('6. Integration / T6','Can a reader understand and trust it?','Connected datasets, four required views, validation and a clear narrative.')],[112,177,CW-289])
flow([('Evidence','Files + dates + units'),('Models','Service + energy'),('Scenarios','Years + decisions'),('Experience','Map + explanation')])
heading('Build three layers in order')
text('<b>1. Required calculation layer:</b> reproduce the brief’s definitions and four CSV outputs.<br/><b>2. Simulation layer:</b> connect trips into duties; track energy, chargers and departures through time.<br/><b>3. Presentation layer:</b> animate and explain stored results. Every control must correspond to a calculated state.')
callout('Three meanings of “bus”','A line’s peak bus requirement is not the fleet stock. A scheduled trip is not a vehicle. A moving icon represents a real vehicle only when the source supports that identity; otherwise label it as scheduled or simulated service.')

start('04 / Evidence','What data we need','The supplied brief defines the method; public datasets provide inputs. Confirm each download’s actual fields, date range and access before promising a feature.')
table(['Data family','Inspect first','Used by'],[
 ('<b>EMT GTFS</b> [1]','routes, trips, stops, stop_times, shapes, calendars and exceptions; block IDs if present.','T1 / T6: service model and playback'),
 ('<b>Daily supply + line IDs</b> [2-4]','Bus counts by line/time band; ID mappings; operation calendar.','T1: official peak requirement'),
 ('<b>Passenger demand</b> [5]','Meaning of a record; line/day/time detail; whether boardings or actual occupancy.','T2: demand layer'),
 ('<b>Fleet and procurement</b> [6-7]','2020/2025 technology totals, bus sizes, orders, delivery years and retirement evidence.','T4: stock and purchases'),
 ('<b>Facilities + electrical evidence</b> [8]','Depot coordinates, supported lines, current/future status and actual connection capacity.','T3: allocation and readiness'),
 ('<b>Emission factors</b> [9-10]','Official 2025 electricity factor and suitable CNG factor; units and boundary.','T4: comparable CO2'),
 ('<b>Peer feeds + reports</b> [11-13]','Same operator perimeter for fleet, routes, activity and technology.','T5: benchmark'),
 ('<b>Optional enrichment</b>','Population, walking network, destinations, weather, elevation, GPS or boarding/alighting data.','T2/T3: access, load and stress tests')],[133,250,CW-383])
heading('Record provenance at the start')
text('Keep raw files unchanged. For every input record: source URL, download date, source period, units, licence/access limits, transformation and owner. Use four evidence labels throughout: <b>V</b> verified source, <b>D</b> derived value, <b>P</b> proxy, <b>A</b> assumption.')
callout('A missing dataset is a design decision','Maintain a gap log: needed field → why it matters → fallback → likely bias → sensitivity test. A synthetic passenger scenario may illustrate behaviour; it cannot be presented as measured crowding.')

start('05 / Preparation','Make the inputs agree','Start with a small, auditable dataset. Scale only after dates, IDs, units and definitions match.')
flow([('Freeze','Archive source files'),('Clean','Dates, IDs, units'),('Join','Check every match'),('Validate','Totals + exceptions')])
table(['Step','Technique','Required check'],[
 ('1. Choose the day','Apply GTFS calendar plus calendar_dates exceptions. Check working/school holidays, summer service and disruption.','Only active trips; explain mismatched source dates.'),
 ('2. Normalise keys','Build an explicit crosswalk between GTFS route IDs, public line labels and supply/demand IDs.','Unmatched and duplicate keys listed; no silent dropped lines.'),
 ('3. Handle time','Use service-day seconds; preserve GTFS times beyond 24:00. State Europe/Madrid and daylight-saving handling.','Night service stays on the correct service day.'),
 ('4. Measure distance','Use validated shape distances or geometry in suitable units; distinguish route length from trip distance.','Spot-check both directions and variants; flag implausible distances.'),
 ('5. Aggregate supply','Sum active-trip kilometres by line; take the maximum official bus count across time bands.','Peak buses are not the sum of time-band counts.'),
 ('6. Audit joins','Compare row counts, totals and coverage before/after each merge. Preserve an exceptions table.','No duplicated kilometres or inflated passenger totals.')],[100,249,CW-349])
heading('The first six exploratory views')
text('<b>Coverage:</b> missing fields and unmatched IDs. <b>Distribution:</b> kilometres per bus by line. <b>Time:</b> departures and demand by available time band. <b>Space:</b> route/depot coverage. <b>Capacity:</b> depot MWh and MW. <b>Outliers:</b> long, sparse, night and high-demand services.')
callout('Do not “clean away” the difficult cases','Investigate outliers before removal. Night lines, short workings and airport services may be valid. Impute only with a named rule, retain the original value and show the effect of the proxy.')

start('06 / Service model','From trips to moving buses','T1 owns the service baseline. T6 turns its outputs into playback; the map never invents operational facts.')
heading('Required line-level calculation')
flow([('Trips','Active service day'),('Daily km','Sum trip distances'),('Peak buses','Official maximum'),('Work / bus','Daily km ÷ peak')])
text('Use the brief’s average daily kilometres per bus for the required feasibility calculation. This is a <b>screening average</b>; it cannot prove that every individual vehicle duty is feasible.')
table(['Model stage','How to build it','What to show'],[
 ('Scheduled playback','Interpolate along route shapes between scheduled stops. Keep layovers and route variants.','“Scheduled position”; no claim of live GPS or actual delay.'),
 ('Vehicle duties','Use reliable block/vehicle IDs if available. Otherwise chain compatible trips by time and location.','Inferred duties labelled as proxies; one vehicle cannot do overlapping trips.'),
 ('Non-service work','Add depot pull-out/pull-in and between-trip travel; allow layovers and turnaround time.','Service km and deadheading separately. Keep required file definitions intact.'),
 ('Operational stress','Test longer travel times, alternate chaining and reserve availability.','Uncovered trips, late departures and extra buses required.')],[117,251,CW-368])
heading('Questions T1 must answer')
text('Which lines lack official supply? How were they retained? Do variants share the right line ID? Can inferred vehicles reach the next departure? Are depot assignments physically plausible? Does another reasonable duty rule change the electrification conclusion?')
callout('Handoff to the rest of the team','Publish line-day totals, trip/stop events, route geometry, peak buses, duty assumptions and an exceptions table. T3 uses duties for energy; T2 joins demand; T4 uses annual service; T6 animates the same records.')

start('07 / Passenger lens','Demand is not occupancy','T2 explains who uses the service and what operational changes mean for them. Start with the resolution the data actually supports.')
table(['Available evidence','Valid analysis','What it cannot establish alone'],[
 ('Line/day passenger totals','Demand ranking; daily demand versus service; demand concentration.','Passengers inside each bus at a specific time.'),
 ('Boardings by stop/time','Boarding peaks; stop-level pressure; likely busy intervals.','Onboard load without alightings, origin-destination data or a model.'),
 ('Boardings + alightings / counts','Reconstruct onboard load: previous load + boardings - alightings.','Unobserved trips or days without a justified transfer method.'),
 ('Population + stops + paths','Walking access and, with timetables, reachable destinations.','Door-to-door convenience from a simple circular buffer.')],[133,190,CW-323])
heading('A practical research ladder')
text('<b>First:</b> inspect official demand, satisfaction and survey metadata. <b>Then:</b> seek documented aggregate boarding/alighting or automatic passenger-count data. <b>If absent:</b> use transparent low/central/high synthetic load profiles, calibrated only to compatible observed totals. Publish the inference method and uncertainty.')
heading('Define “convenience” as separate measures')
text('<b>Access:</b> walking distance/time to service. <b>Waiting:</b> frequency and reliability. <b>Crowding:</b> load relative to usable capacity. <b>Journey:</b> travel time and transfers. <b>Continuity:</b> trips preserved under charging constraints. Do not combine these into one score without explaining weights.')
callout('Guardrails for honest conclusions','Half the headway estimates average waiting only under suitable random-arrival and regular-service assumptions. Electrification alone does not improve frequency or travel time. Report passenger benefits only when the scenario changes a relevant service measure.')
source('Map output: observed demand heat map first; optional scenario crowding layer with a visible “modelled” label. Compare passenger exposure to disrupted or late departures when testing charging plans.')

start('08 / Energy baseline','Energy and power are different','T3 first reproduces the fixed competition calculation. More detailed battery and charging simulation is a separate, connected layer.')
table(['Mandatory input [B]','Standard bus','Articulated bus'],[
 ('Battery energy consumption, including average HVAC','1.30 kWh/km','1.85 kWh/km'),
 ('Effective range','300 km','240 km'),
 ('CNG consumption','0.45 kg/km','0.65 kg/km'),
 ('Bus purchase price; ex VAT','EUR 615,000','EUR 800,000'),
 ],[239,136,CW-375])
text('<b>Both bus types:</b> 100 kW charger; nominal one position per active electric bus; 23:00-06:00 charging window; 90% grid-to-battery efficiency.','small')
text('<b>Line strategy:</b> Depot only when average daily km/bus is within the applicable effective range; otherwise justify Opportunity or Not_feasible. Check duty-level feasibility separately.','small')
heading('Four quantities to keep separate')
text('<b>Battery energy:</b> daily km × kWh/km.<br/><b>Grid energy:</b> battery energy ÷ 0.90.<br/><b>Unmanaged power:</b> assigned active buses × 100 kW.<br/><b>Managed screening power:</b> battery MWh ÷ (7 hours × 0.90).')
callout('Illustrative calculation - not a Madrid result','100 standard buses × 200 km/day × 1.30 = <b>26 MWh/day</b> into batteries.<br/>Grid energy = <b>28.9 MWh/day</b>; managed screening power = <b>4.13 MW</b>; simultaneous 100 kW charging = <b>10 MW</b>. Average managed power alone does not prove schedule feasibility.')
heading('Required depot screening')
text('File 3 assumes <b>full BEV operation for all assigned lines</b>, regardless of their line strategy or hydrogen share in File 4. Use active line peaks, not total owned fleet. Compare managed MW with evidenced or explicitly assumed depot connection MW.')
text('<b>Ready:</b> managed MW ≤ connection. <b>Upgrade:</b> connection &lt; managed MW ≤ 1.5 × connection. <b>Critical:</b> managed MW &gt; 1.5 × connection. These are brief-defined screening categories, not engineering certification.')

start('09 / Charging simulation','Can tomorrow’s service leave?','The simulation adds timing and physical constraints that a daily energy total cannot reveal.')
flow([('Drive','Consume battery'),('Return','Enter depot queue'),('Charge','Share power'),('Depart','Check readiness')])
table(['State or constraint','Minimum model','Research / test'],[
 ('Vehicle energy','Track battery kWh or state of charge after each trip and charge interval.','Usable battery, reserve, degradation and initial charge; do not infer capacity from range alone.'),
 ('Charger access','A bus charges only when present and connected; enforce number of positions.','Queue discipline; compatibility; overnight versus opportunity charging.'),
 ('Power','Limit charging by bus, charger and remaining depot headroom. Apply efficiency once.','Shared capacity, base load, power taper and temporary outages.'),
 ('Departure readiness','Require enough energy for the next duty plus reserve.','Flag missed departures and extra buses; do not hide failures by clipping negative energy.'),
 ('Scheduling policy','Start with an explainable rule, such as earliest departure first.','Compare with immediate charging; optimise only after the simple baseline works.')],[120,219,CW-339])
heading('Depot evidence and allocation')
text('Baseline depots: <b>Carabanchel, Fuencarral, La Elipa, Entrevías and Sanchinarro</b>. Treat Las Tablas as future infrastructure only when its timeline is supported. Public network-node headroom is not proof of a depot’s connection capacity.')
text('Prefer documented line allocations. Where missing, combine geography, plausible deadheading and depot capacity; label the result as a proxy. Test alternative allocations and connection capacities. A “nearest depot” rule alone may overload a site.')
text('<b>Battery balance:</b> next battery kWh = current kWh - driving energy + grid charging kW × hours × efficiency. Start with a repeatable event or time-step model; split intervals at departures and charging changes.','small')
callout('Pass/fail outputs for the map','For each scenario: minimum battery reserve, missed departures, charger queues, depot peak MW and completed service. Run at least the brief’s required sensitivities; prioritise uncertain connection, allocation and duty assumptions.')

start('10 / Transition model','Turn a target into a rollout','T4 owns annual fleet accounting, investment and CO2. T1 and T3 must check that its chosen sequence can deliver the service.')
table(['Scenario','Required interpretation','What to explain'],[
 ('<b>S0: continuation</b>','Start from (end-2025 ZE stock - end-2020 ZE stock) ÷ 5. Show justified order/renewal adjustments.','It need not reach 100% by 2035. Distinguish observed pace from adjusted pace.'),
 ('<b>S1: 2030 target</b>','File 4 reaches 100% ZE by 31 Dec 2030 and remains so through 2035.','Show this required target case even if constrained; report the earliest credible date separately.')],[112,238,CW-350])
flow([('Stock','Opening + buys - retirements'),('Service','km by type + size'),('Energy','Electricity + fuel'),('Outcomes','Cost + CO2')])
heading('Build an annual ledger, not just a percentage chart')
text('Track BEV, FCEV and CNG year-end stock; new purchases; retirements; reserves; delivery timing; active service kilometres by technology and bus size. Year-end fleet shares need not equal whole-year kilometre shares. Enforce <b>BEV + FCEV + CNG = total fleet</b>.')
heading('Keep financial and carbon boundaries consistent')
text('<b>CAPEX:</b> all vehicle purchases and enabling infrastructure in constant 2025 euros, ex VAT, undiscounted. Discuss early retirement. OPEX or discounted lifecycle cost is supplementary.<br/><b>CO2:</b> apply a documented official 2025 electricity factor, held constant through 2035; include charging losses. Use a suitable CNG factor. Explain any hydrogen fuel and upstream assumptions.')
callout('Two avoided-emissions questions','<b>File 2:</b> full-BEV line operation versus CNG, using 365 equivalent service days.<br/><b>File 4:</b> scenario versus the prescribed fixed-2025 technology/service-share counterfactual at matching annual service and fleet assumptions. Do not reuse one baseline blindly for both.')
source('Prioritisation: rank feasible duties and depots using transparent criteria; then review passenger exposure, investment and CO2. Keep unique line ranks and conversion years consistent. Only evidenced fully-ZE baseline lines may use 2025.')

start('11 / Research and comparison','Learn from other cities fairly','T5 builds context for decisions. The benchmark must compare like with like before drawing lessons.')
heading('Select peers for evidence quality')
text('Choose at least three from London, Paris, Berlin, Brussels, Helsinki and Copenhagen. Audit source access early; fully reproduce GTFS calculations for at least one peer. Use the brief’s prescribed operator perimeter rather than whatever a convenient feed contains.')
table(['Research question','Method','Decision it informs'],[
 ('Are the networks comparable?','Match operator/geography, dates, route inclusion and fleet definitions. Separate urban from regional service.','Whether a fleet or activity comparison is meaningful.'),
 ('How much service is delivered?','Reproduce active-day trips and kilometres from GTFS; document any permitted fallback.','Normalised activity and comparable electric energy demand.'),
 ('How far has transition progressed?','Cross-check fleet and technology totals against dated operator reports.','A defensible adoption comparison.'),
 ('What enabled deployment?','Look for depot works, charging strategy, procurement timing and delivery constraints.','A transferable lesson, with limits, for Madrid.')],[137,230,CW-367])
heading('Avoid misleading rankings')
text('Use the required <b>1.30 kWh/km benchmark factor across cities</b>. Record source years and boundary mismatches beside the table. A larger electric fleet is not automatically a better transition plan; network size, service intensity and infrastructure context differ.')
heading('Research beyond the benchmark')
text('T3: depot connection evidence, charger operation and battery constraints.<br/>T4: procurement, delivery lead times, retirement and enabling costs.<br/>T2: demand definitions, access measures and survey limitations.<br/>T1: service calendars, route variants and vehicle scheduling.<br/>T6: readable map design, accessibility and offline delivery.')
callout('Every research note ends with a decision','Record: claim → source/date → network boundary → confidence → implication for our model. If a source cannot support a numeric input, use it as context rather than presenting it as a measured parameter.')

start('12 / Team ownership','Six teams, concrete outputs','Assign one accountable lead per workstream. Everyone reads pages 1-5; each team then owns its model, evidence and tests.')
table(['Team','Small tasks to complete','Handoff / acceptance'],[
 ('<b>T1 Operations</b>','Freeze GTFS and supply; choose date; map IDs; calculate trips/km/peaks; retain exceptions; build playback; infer duties; test alternative chaining.','Line-day + trip/duty tables; geometry; File 2 assembly. No lost active lines or overlapping duties.'),
 ('<b>T2 Passengers</b>','Inspect demand meaning; clean and join IDs; quantify coverage; chart patterns; define pressure; label synthetic loads; assess affected passengers; optionally model access.','Demand layer + limitations. No passenger count presented as occupancy without support.'),
 ('<b>T3 Energy / depots</b>','Fix parameters; locate depots; audit connection evidence; allocate lines; compute energy/strategy; screen readiness; simulate queues; test power and allocation.','File 3 + charging events + feasibility flags. Energy balance and connection limits checked.'),
 ('<b>T4 Transition</b>','Audit baseline/history; collect orders/costs/factors; derive S0; construct S1 ledger; allocate service; calculate CAPEX/CO2; set priorities; test credible timing.','File 4 + line ranks/years. Stocks reconcile; S1 meets required target; constraints disclosed.'),
 ('<b>T5 Benchmark</b>','Audit peer access; define perimeter; select cities; reproduce peer GTFS; normalise metrics; document mismatches; extract useful lessons.','File 1 + source notes. Madrid totals agree with T1 and baseline fleet evidence.'),
 ('<b>T6 Integration</b>','Set shared keys; join small example; automate checks; build four views; add playback; assemble notebook/HTML; capture static views; coordinate report/pitch.','One coherent, double-click HTML and saved notebook outputs; no unexplained mismatches.')],[100,256,CW-356])
callout('What everyone sends with a handoff','Data + field dictionary + source list + assumptions + validation result + unresolved issues. Use the existing workbook’s task tracker for owners and status; this report explains why those tasks exist.')

start('13 / Parallel work','Connect early, then scale','Work in parallel against agreed sample tables. Do not wait for every dataset to be finished before testing a complete example.')
table(['Gate','Work happening in parallel','Exit condition'],[
 ('<b>A / Agree</b>','All: scope, dates, definitions and missing-data rules. T6 defines keys/schema; T1/T2 audit service/demand; T3/T4 audit depots/fleet; T5 tests peer access.','Frozen brief checklist, source register and tiny sample handoffs.'),
 ('<b>B / Foundations</b>','T1 builds service; T2 builds observed demand; T3 implements fixed energy equations; T4 builds fleet ledger; T5 computes a peer; T6 builds views on labelled mock data.','Each workstream has a tested independent output.'),
 ('<b>C / Connect</b>','Join a few contrasting lines and one depot through service → energy → charging → rollout → map. T2 adds demand; T5 contributes benchmark.','One end-to-end example reconciles; assumptions remain visible.'),
 ('<b>D / Scale</b>','Extend to all active lines and depots. T4 revises sequence against T3 constraints. T1 resolves scheduling issues; T2 assesses exposure; T6 runs cross-file checks.','Complete required outputs with a documented exceptions list.'),
 ('<b>E / Stress</b>','Test alternate allocation, connection and duty assumptions; at least two required sensitivities. Compare immediate and managed charging if implemented.','Main conclusions separated into robust and assumption-sensitive.'),
 ('<b>F / Freeze</b>','Read back CSVs; execute notebook; test HTML; capture four static views; compress findings into report and pitch.','A fresh reviewer can follow evidence to recommendation.')],[81,310,CW-391])
heading('Resolve the feedback loop together')
flow([('T4 proposes','Rollout order'),('T3 checks','Charging + grid'),('T1 / T2','Service + people'),('T4 revises','T6 shows result')])
source('At each integration check, discuss only changed outputs, failed checks and decisions needed. Assign one owner and due point to each blocker. Freeze interfaces early; revise them deliberately rather than silently.')

start('14 / Architecture and quality','Make every view traceable','Keep the calculation engine separate from the map. The browser should display validated results, not maintain a second competing model.')
table(['Shared object','Minimum content','Consumers'],[
 ('Line-day','route_id, service_date, distance_km, peak_buses, bus_size, evidence tag','T2/T3/T4/T5/T6'),
 ('Trip / duty events','trip_id, duty_id, route_id, stop/shape reference, service-day times, depot_id; inferred flag','T3 / T6'),
 ('Demand','route/stop key, date/time band, metric definition, value, observed/modelled flag','T1 / T4 / T6'),
 ('Depot / charging','depot_id, connection evidence, time, buses present, battery/grid kWh, grid kW, failure flags','T4 / T6'),
 ('Scenario-year','scenario_id, year, fleet stocks/purchases, service km, energy, CAPEX, CO2; assumption version','T6 / submission')],[112,289,CW-401])
source('These are internal handoff concepts, not replacement CSV schemas. Use the exact official File_1-File_4 column names and types from the brief/workbook.')
heading('Validation happens at three levels')
text('<b>Data:</b> unique keys, sensible units, valid geometry, join coverage and no silent losses.<br/><b>Model:</b> feasible timing, conserved energy, bounded battery, charger/connection limits, fleet identities and explicit failures.<br/><b>Cross-file:</b> File 1 Madrid distance/line count equals File 2; File 3 aggregates assigned File 2 lines; depots exist; rank/year order agrees; File 4 stocks and S1 target reconcile.')
heading('Visual rules')
text('Keep real geometry for distance calculations even if the display becomes schematic. Provide separate day-time and year controls. Use legends and text alongside colour. Show units, source date and evidence status on selection. Keep bus animation light enough to run on a normal laptop.')
callout('A demonstration is complete when it explains a decision','A reader should be able to select a line, understand its energy demand, inspect its depot constraint and see why it transitions in a particular year. Motion alone does not answer the competition question.')

start('15 / Finish line','What must be submitted','The visual simulation supports the required outputs. Freeze the required analytical package before adding optional realism.')
table(['Deliverable [B]','Acceptance check'],[
 ('<b>File_1.csv</b> / benchmark','Madrid + at least three eligible peers; required scope and reproducible peer GTFS evidence.'),
 ('<b>File_2.csv</b> / lines','Every active reference-day EMT line; required work, strategy, ranks and conversion years.'),
 ('<b>File_3.csv</b> / depots','Full-BEV assigned-service energy/power/readiness; assignment totals reconcile.'),
 ('<b>File_4.csv</b> / scenarios','Exactly 20 rows: 2026-2035 × S0/S1. Whole-year activity and year-end stock clearly distinguished.'),
 ('<b>Executed Colab notebook</b>','Narrative, code and saved outputs; judges do not rerun. Read saved CSVs back and print columns, types, counts, first 10 rows and cross-checks.'),
 ('<b>One interactive HTML</b>','Embedded data; opens directly without installation, account or local server. Required route map, depot map, benchmark and scenario comparison.'),
 ('<b>Report + static evidence</b>','3-5 main pages; references/annexes excluded. Four required views also appear statically in notebook and report appendix.'),
 ('<b>Finalist pitch</b>','Five minutes: problem → evidence → bottleneck → credible recommendation.')],[180,CW-180])
text('Use exact CSV schemas, UTF-8, commas and decimal points. Internet-dependent chart libraries or basemaps are permitted by the brief; test the actual delivery conditions and explain connectivity needs. Technical/BI and report/pitch each account for 50% of evaluation.')
callout('Scope ladder','<b>Must:</b> correct files, defensible models, required views and a clear recommendation.<br/><b>Next:</b> scheduled playback, selection panels and linked year scenarios.<br/><b>Stretch:</b> duty-level charging, uncertain load profiles, accessibility or richer optimisation. Add these only when their inputs and validation are credible.')

start('16 / Reading and resources','Where to look next','Use the official brief for exact rules. Use these source entry points to locate and inspect evidence; availability and coverage must be checked in the downloaded files.')
source('<b>[B]</b> Local: IE_Datathon_Kearney_EMT_updated.pdf. <b>[W]</b> Local: outputs/six-team-worksheet/Madrid_Electric_Six_Team_Worksheet.xlsx. This guide transforms their requirements and workstreams; it does not replace the exact schema checklist.')
def link(label,url):return '<link href="'+url+'" color="'+TEAL+'"><u>'+label+'</u></link>'
table(['Start here','Read it to learn'],[
 ('[1] '+link('EMT GTFS','https://datos.emtmadrid.es/dataset/gtfs-de-emtmadrid')+'; '+link('GTFS reference','https://gtfs.org/documentation/schedule/reference/'),'Trips, calendars, exceptions, shape and time semantics.'),
 ('[2] '+link('Daily bus supply','https://datos.emtmadrid.es/dataset/oferta-de-autobuses-diaria'),'Official bus availability by line/time band; inspect field definitions.'),
 ('[3-4] '+link('Line identifiers','https://datos.emtmadrid.es/dataset/lineas-emt')+'; '+link('Operation calendar','https://datos.emtmadrid.es/dataset/calendario-de-operacion-de-lineas-de-autobuses-de-emtmadrid'),'Crosswalks and service-day selection.'),
 ('[5] '+link('Passenger demand','https://datos.emtmadrid.es/dataset/demanda-diaria-viajeros-autobus')+'; '+link('Satisfaction surveys','https://datos.emtmadrid.es/dataset/encuestas-de-satisfaccion'),'Observed demand resolution and passenger experience evidence.'),
 ('[6-7] '+link('Fleet history','https://datos.emtmadrid.es/es/dataset/historico-de-flota-de-autobuses')+'; '+link('Procurement','https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Perfil-de-contratante.aspx'),'Fleet baseline, historical pace and documented orders.'),
 ('[8] '+link('EMT key figures / facilities','https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Somos/Principales-cifras.aspx?lang=es-ES'),'Depot context; follow supporting technical evidence for connections.'),
 ('[9-10] '+link('REE generation emissions','https://www.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2')+'; '+link('MITECO carbon footprint resources','https://www.miteco.gob.es/es/cambio-climatico/temas/registro-huella/huella-de-carbonoinscripcion.html'),'Official electricity and combustion factors; document year and boundary.'),
 ('[11-13] '+link('HSL open data','https://www.hsl.fi/en/opendata')+'; '+link('VBB datasets','https://unternehmen.vbb.de/digitale-services/datensaetze/')+'; '+link('STIB/MIVB feed entry','https://data.belgianmobility.io/en/data.html?agency=stibmivb'),'Peer feed access; filter to the required operator perimeter.'),
 (link('Madrid population data','https://datos.madrid.es/en/dataset/200076-0-padron')+'; '+link('School calendar','https://www.comunidad.madrid/educacion/calendario-escolar?language=es'),'Optional access context and reference-day eligibility.')],[247,CW-247])
heading('Terms everyone should know')
text('<b>GTFS:</b> scheduled transit data. <b>Headway:</b> time between services. <b>Duty:</b> one vehicle’s sequence of work. <b>Deadheading:</b> travel without passengers. <b>SOC:</b> battery state of charge. <b>kWh/MWh:</b> energy. <b>kW/MW:</b> power. <b>CAPEX:</b> upfront investment. <b>Counterfactual:</b> the comparison world used to measure a scenario’s effect.','small')

assert y>=54,(page,y)
c.save()
# Reader checks supplement visual QA; they do not replace it.
r=PdfReader(str(pdf)); assert len(r.pages)==16
for i,p in enumerate(r.pages):
    assert len(p.extract_text())>300,(i,'unexpected empty page')
(ROOT/'tmp/pdfs/report_text.txt').write_text('\n\n'.join(transcript),encoding='utf-8')
print(json.dumps({'pdf':str(pdf),'pages':len(r.pages),'bytes':pdf.stat().st_size}))
