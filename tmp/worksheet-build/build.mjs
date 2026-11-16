import fs from 'node:fs/promises';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const out = 'C:/Users/User/Desktop/Datathon/outputs/six-team-worksheet';
const scratch = 'C:/Users/User/Desktop/Datathon/tmp/worksheet-build';
await fs.mkdir(out,{recursive:true});
const wb = Workbook.create();
if(process.argv.includes('--help-links')){console.log(wb.help('range.hyperlink',{include:'index,examples,notes',maxChars:3500}).ndjson);process.exit(0);}
const ink='#24364B', blue='#355977', light='#EDF2F6', amber='#FFF3D4', muted='#526273';
const names=['Start here','Team roles','Task tracker','Parallel plan','Data handoffs','Requirements','Sources','Decisions','Submission'];
const sheets=Object.fromEntries(names.map(n=>[n,wb.worksheets.add(n)]));
const meta=[];
const col=n=>{let s='';for(;n;n=Math.floor((n-1)/26))s=String.fromCharCode(65+(n-1)%26)+s;return s;};
function base(name,title,subtitle,widths){
 const s=sheets[name];s.showGridLines=false;
 const last=col(widths.length);
 s.getRange(`A1:${last}4`).format.font={name:'Arial',size:11,color:ink};
 s.getRange('A2').values=[[title]];s.getRange('A2').format.font={name:'Arial',size:16,bold:true,color:ink};
 s.getRange(`A2:${last}2`).format.rowHeight=27;
 s.getRange(`A3:${last}3`).format.borders={bottom:{style:'thin',color:blue}};
 s.getRange('A4').values=[[subtitle]];s.getRange('A4').format.font={name:'Arial',size:10,color:muted};
 widths.forEach((w,i)=>s.getRange(`${col(i+1)}1:${col(i+1)}300`).format.columnWidthPx=w);
 return s;
}
function table(name,start,headers,rows,widths,options={}){
 const s=sheets[name],last=col(headers.length),end=start+rows.length;
 s.getRange(`A${start}:${last}${end}`).values=[headers,...rows];
 const all=s.getRange(`A${start}:${last}${end}`);
 all.format.font={name:'Arial',size:11,color:ink};all.format.wrapText=true;all.format.verticalAlignment='top';
 const h=s.getRange(`A${start}:${last}${start}`);h.format.fill=ink;h.format.font={name:'Arial',size:11,color:'#FFFFFF',bold:true};h.format.rowHeight=34;h.format.horizontalAlignment='center';
 const t=s.tables.add(`A${start}:${last}${end}`,true,options.tableName||name.replace(/\W/g,'')+'Table'+start);t.style='TableStyleLight1';t.showFilterButton=true;
 for(let i=0;i<rows.length;i++){
   const r=start+i+1;
   if(i%2===1)s.getRange(`A${r}:${last}${r}`).format.fill='#F4F7FA';
   let lines=1;
   rows[i].forEach((v,j)=>{const cpl=Math.max(7,Math.floor((widths[j]-14)/6.0));lines=Math.max(lines,...String(v??'').split('\n').map(x=>Math.ceil(x.length/cpl)));});
   s.getRange(`A${r}:${last}${r}`).format.rowHeight=Math.max(options.minHeight||38,lines*15+14);
 }
 if(options.edit)for(const c of options.edit)s.getRange(`${c}${start+1}:${c}${end}`).format.fill=amber;
 if(!meta.some(m=>m.name===name))s.freezePanes.freezeRows(start);
 if(options.freeze)s.freezePanes.freezeColumns(options.freeze);
 meta.push({name,start,end,headers:headers.length,rows:rows.length});
 return {s,start,end};
}
function statuses(s,range,values=['Not started','In progress','Waiting','In review','Done']){
 s.getRange(range).dataValidation={rule:{type:'list',values}};
 s.getRange(range).conditionalFormats.add('containsText',{text:'Waiting',format:{fill:'#FCE4E1',font:{color:'#9C3026'}}});
 s.getRange(range).conditionalFormats.add('containsText',{text:'In progress',format:{fill:'#E5EFFA',font:{color:'#244C79'}}});
}

// Shared onboarding: context, boundaries and the first discussion.
const intro=[
 ['Project purpose','Explain how Madrid can electrify EMT buses while preserving service, and identify the infrastructure, sequence, investment and emissions consequences.','Everyone','Read before selecting a workstream.'],
 ['The experience','A simplified city map with scheduled moving services, selectable lines and depots, demand layers and annual transition comparisons.','T6 integrates','Keep geographic calculations accurate even if the illustration is schematic.'],
 ['Two clocks','Time of day shows operation and charging. Transition year shows fleet and infrastructure changes from 2026 to 2035.','T1 / T3 / T4 / T6','Do not combine these into one unexplained slider.'],
 ['Decision chain','Service requirements feed energy and depot needs. Infrastructure constrains the transition. The transition produces investment and emissions outcomes. Passenger evidence helps explain service importance.','All teams','The map displays one consistent chain of calculations.'],
 ['Geographic scope','Detailed model: EMT Madrid urban buses only. Include every EMT line with a trip on the reference day, including night, airport and special services.','T1','Exclude CRTM interurban buses, Metro, rail and tram from the mandatory model.'],
 ['Dates','Fleet baseline: 31 December 2025. Model years: 2026–2035. Select a suitable Tuesday or Wednesday within GTFS validity, outside holidays and seasonal summer service.','T1 / T4','Document differences between the service reference day and the fleet baseline.'],
 ['Required S0','Plan-based continuation. Begin with (zero-emission fleet end-2025 minus end-2020) / 5, then justify adjustments for orders and renewal needs.','T4','Show both historical and adjusted pace. S0 need not reach 100% by 2035.'],
 ['Required S1','Target-consistent scenario: 100% zero-tailpipe-emission fleet by end-2030, maintained through 2035.','T4','If unrealistic, retain this required case and explain earliest credible completion separately.'],
 ['Zero emission','Battery-electric and hydrogen fuel-cell buses qualify as zero tailpipe emissions. CNG and biomethane do not.','T4 / T5','Zero tailpipe emissions do not mean zero electricity-generation or lifecycle emissions.'],
 ['Three levels','First build compliant datasets and calculations. Then add trip playback and charging simulation. Add crowding or detailed accessibility only when evidence and time support them.','All teams','Required work must not depend on optional passenger modelling.'],
 ['Scheduled vs observed','Timetable animation shows where services are scheduled to be. Observed vehicle movement requires recorded location data.','T1 / T6','Do not label timetable interpolation as live GPS.'],
 ['Trip vs bus','A scheduled trip is not a physical vehicle. Vehicle blocks or defensible trip chains are needed to follow one bus across its day.','T1','Mark estimated duties explicitly.'],
 ['Demand vs occupancy','Line/time-band passenger totals describe aggregate demand. They do not identify exact passengers onboard each bus or each route segment.','T2','Use demand heat maps first. Label any synthetic crowding.'],
 ['Service preservation','Electrification alone does not improve frequency or travel time. First test that scheduled service remains deliverable.','T2 / T3 / T4','Claim service improvements only for explicit, modelled interventions.'],
 ['Required submission','Executed Colab notebooks, four exact CSVs, one interactive HTML, a 3–5-page report plus appendices, and a five-minute finalist pitch.','T6 coordinates','Judges review saved results without running code or installing software.'],
 ['Assessment','50% technical analysis and BI; 50% analytical report and final presentation.','Everyone','Credible evidence and clear decisions matter more than model complexity.'],
 ['How to use this workbook','Read this sheet, Team roles and Parallel plan. Assign leads. Filter Task tracker by team and update status, owner, due date and evidence.','Everyone','Amber cells are editable working fields. Dates and named owners start blank.'],
 ['First session','Assign six leads, inspect source samples, agree identifiers and output tables, and choose a small end-to-end example after checking available data.','All teams','Each team brings sample data, definitions, gaps and its next handoff.'],
 ['Daily check-in','Report the usable output finished, the named input needed next, and any assumption that could change the recommendation.','All teams','A handoff includes data, field definitions, validation and limitations.'],
 ['Evidence labels','V: directly verified. D: derived from source data. P: indirect proxy. A: explicit judgement or assumption.','Everyone','Record source period, download date, units, scope and uncertainty.'],
 ['Work status','Done means the output exists, its checks pass, and the receiving team can use it. Progress counts are based on status entries.','All teams','Status totals do not automatically verify external deliverables.'],
 ['Core vocabulary: GTFS','A standard set of timetable tables for routes, trips, stops, times, calendars and geometry.','T1 / T5','Read the GTFS reference in Sources.'],
 ['Core vocabulary: duty','The sequence of work assigned to one bus, including connections and depot travel where modelled.','T1 / T3','A line average can hide long individual duties.'],
 ['Core vocabulary: deadheading','Empty travel between a depot and passenger service or between trips.','T1 / T3','Keep separate from mandatory scheduled in-service kilometres.'],
 ['Core vocabulary: energy and power','kWh/MWh measures energy. kW/MW measures its rate of supply or use. 1 MWh = 1,000 kWh; 1 MW = 1,000 kW.','T3','Battery energy divided by charging efficiency gives grid energy.'],
 ['Core vocabulary: active and fleet','Active bus requirements describe service allocation. Physical fleet also includes reserve and maintenance vehicles.','T1 / T4','Summed line peaks are not automatically the total fleet stock.'],
 ['Core vocabulary: capex','Capital investment in vehicles, chargers, depot works and grid enabling infrastructure.','T4','Mandatory annual capex is different from discounted NPV or operating costs.'],
 ['Core vocabulary: counterfactual','The comparison case used to calculate avoided emissions. Files 2 and 4 use different counterfactuals.','T4','Do not add their avoided-emissions fields together.']
];
base('Start here','Madrid Electric: shared project worksheet','Six workstreams. Prepared 7 November 2026. Assign people and deadlines during kickoff.',[210,560,145,365]);
table('Start here',7,['Topic','What everyone needs to understand','Lead / audience','Practical implication'],intro,[210,560,145,365],{minHeight:54});
sheets['Start here'].tabColor=ink;

const roleRows=[
 ['T1','Network and operations','Where, when and how much service must be delivered?','Routes, timetables, official bus allocation, distances, duties and playback inputs.','GTFS, supply, IDs and calendars; can start immediately.','Line service to T3/T4; IDs to T2; geometry and playback to T6.','T3 reviews duties; T2 reviews joins.','',''],
 ['T2','Passengers and accessibility','Where and when does service matter, and what would disruption affect?','Demand, service pressure, selected accessibility measures and passenger interpretation.','Inspect demand immediately; joined metrics wait for T1 IDs/service.','Demand layers to T6; optional prioritisation and service exposure to T3/T4.','T1 reviews date/ID matching; T6 reviews labels.','',''],
 ['T3','Energy and depots','Can service operate electrically and can buses charge before departure?','Line screening, depot allocation, power evidence, charging simulation and infrastructure constraints.','Research depot evidence immediately; final engineering needs T1 service.','Line/depot results to T4/T6; operating constraints back to T1.','T1 reviews windows; T4 reviews infrastructure sequence.','',''],
 ['T4','Fleet, finance and transition','What changes each year, what does it cost, and what emissions are avoided?','2025 baseline, historical growth, orders, S0/S1, purchases, retirements, capex and emissions.','Fleet history, cost and factor research start immediately.','Priority/year to T3; scenarios to T6; baseline and fleet definitions to T5.','T3 reviews constraints; T5 reviews scope and dates.','',''],
 ['T5','European benchmark and evidence','What can Madrid learn from comparable cities?','Peer access checks, network boundaries, common KPIs, citations and transferable lessons.','Begin three-peer source audit immediately; use T1 method when ready.','File 1 and peer lessons to T6; engineering lessons to T3 and roadmap lessons to T4.','T1 reviews timetable method; T4 reviews fleet definitions.','',''],
 ['T6','Simulation, integration and story','Can a viewer follow the evidence from one service to citywide decisions?','Shared contracts, validation, HTML map, controls, packaging, report and pitch coordination.','Requirements, contracts and labelled test-data shell start immediately.','One integrated experience and submission package; integration failures back to owners.','Every team signs off its own layer and claims.','','']
];
base('Team roles','Six teams and accountable leads','Assign one accountable lead per workstream; a team may contain one or several people.',[65,195,270,340,285,330,250,150,200]);
table('Team roles',7,['Team','Workstream','Question to answer','Owns','Can start with','Handoff','Review partner','Lead name','Members'],roleRows,[65,195,270,340,285,330,250,150,200],{edit:['H','I'],minHeight:95,freeze:2});
const role=sheets['Team roles'];
role.getRange('A16').values=[['Task progress by team']];role.getRange('A16').format.font={name:'Arial',size:14,bold:true,color:ink};
role.getRange('A18:F18').values=[['Team','Tasks','Done','Waiting','Completion','Interpretation']];role.getRange('A18:F18').format.fill=ink;role.getRange('A18:F18').format.font={name:'Arial',size:11,bold:true,color:'#FFFFFF'};
role.getRange('A19:A24').values=roleRows.map(r=>[r[0]]);role.getRange('F19:F24').values=[['Based on all assigned tasks, including optional extensions.']];role.getRange('A19:F24').format.font={name:'Arial',size:11,color:ink};role.getRange('F19:F24').format.wrapText=true;role.getRange('A19:F24').format.rowHeight=36;

// Task rows: ID, team, phase, scope, action, tangible output, prerequisites, acceptance.
const task=[];
function add(team,phase,scope,id,action,output,needs,done){task.push([id,team,phase,scope,action,output,needs,done,'Not started',null,null,null]);}
const req='Required', sim='Simulation', opt='Optional';
add('T1','A',req,'N01','Freeze GTFS, official supply, line reference and calendars. Log file version, period and units.','Source samples and data dictionary','None','Source files preserved and coverage recorded');
add('T1','A',req,'N02','Choose the reference day using feed validity, calendar, holidays and disruption checks.','Reference-day justification','N01','Suitable Tuesday/Wednesday and exceptions documented');
add('T1','B',req,'N03','Map GTFS route IDs, internal EMT codes and public line labels. Preserve alphanumeric codes.','Shared line-ID lookup','N01','Unique mappings or documented ambiguities');
add('T1','B',req,'N04','Apply calendar exceptions and select every active EMT bus line and trip.','Active network and trip list','N02','Night, express and special lines retained');
add('T1','B',req,'N05','Join trips, stop times and shapes. Verify distance units and geometry gaps.','Trip distances and geometry','N04','Ordered times, valid geometry and missing-data report');
add('T1','B',req,'N06','Aggregate scheduled trip distance to line-day service kilometres.','Line-service table','N05','Line totals reproduce trip totals');
add('T1','B',req,'N07','Join official supply and take maximum allocation across time bands. Keep missing lines with justified proxies.','Peak buses and supply exceptions','N03; N04','No unexplained missing active line; max not sum');
add('T1','C',req,'N08','Deliver a few contrasting lines with kilometres, peaks, shapes and timestamps.','Small operations handoff','N06; N07','T2/T3/T6 can consume the same identifiers');
add('T1','D',req,'N09','Scale service calculations to every eligible line. Publish reference-date and coverage checks.','Full line-service dataset','N08','Every eligible line once in final line output');
add('T1','C',sim,'N10','Build scheduled trip playback from shapes and stop timestamps.','Playback data','N05','Positions labelled scheduled, no false physical bus identity');
add('T1','D',sim,'N11','Inspect block IDs; otherwise estimate duties with layover and spatial continuity.','Vehicle duties with estimation flags','N08','No overlapping trips or impossible connections');
add('T1','E',sim,'N12','Add modelled depot travel and agree daily operating windows with T3.','Duty and depot-time handoff','N11; E08','Deadheading separate from mandatory service kilometres');
add('T1','E',req,'N13','Test longer individual-duty proxies against average-distance screening.','Lines exceeding range under alternative proxy','N09; E07','Report identifies affected lines and assumptions');
add('T1','F',req,'N14','Assemble File 2 with T3 engineering and T4 priority/year/emissions fields. Write operations methods.','File_2.csv and executed notebook section','N09; E14; T12','Exact schema, unique lines, read-back checks visible');

add('T2','A',sim,'P01','Inspect demand count meaning, time-band resolution, IDs and date coverage.','Demand dictionary and sample','None','Count definition recorded without assuming occupancy');
add('T2','B',sim,'P02','Build demand profiles in source IDs; flag missing records and unusual periods.','Source-level demand profiles','P01','Aggregation reproduces source totals');
add('T2','B',sim,'P03','Align demand date or equivalent-day sample and join the shared line lookup.','Demand baseline and matching report','P02; N03; N02','Unmatched IDs and date differences quantified');
add('T2','C',sim,'P04','Build line/time-band demand layer for the small example.','Demand heat-map sample','P03; N08','No unsupported stop-level or individual occupancy claim');
add('T2','D',sim,'P05','Join service within equal time windows and define demand-per-departure or similar pressure measure.','Service-pressure table','P03; N09','Denominator and time windows match');
add('T2','B',opt,'P06','Choose two convenience measures and investigate population, destinations and walking data.','Accessibility method and source audit','P01','Measures have definitions, units and feasible sources');
add('T2','D',opt,'P07','Calculate selected accessibility measures and test sensitivity to walking assumptions.','Accessibility layer','P06; N09','Proximity is not mislabelled as walking access');
add('T2','B',opt,'P08','Investigate occupancy evidence: counts, origin-destination data, surveys or small observations.','Crowding evidence decision','P01','Explicit proceed/defer decision with rationale');
add('T2','E',opt,'P09','If justified, model boarding/alighting and capacity with alternative assumptions.','Labelled load scenarios','P08; N11','Loads conserve passengers; no negative onboard counts');
add('T2','E',sim,'P10','Link charging-related departure risks to demand in corresponding line/time bands.','Service exposure under stress','P05; E12','Avoid claiming exact stranded people without evidence');
add('T2','F',sim,'P11','Export demand and passenger layers with units, limitations and notebook figures.','Passenger layers and report appendix','P04; P05','T6 renders layers; source/estimated labels clear');

add('T3','A',req,'E01','Record mandatory energy, range, charging and efficiency parameters from the brief.','Versioned engineering constants','None','Matches Requirements sheet and brief');
add('T3','A',req,'E02','Create evidence records for five established depots; examine Las Tablas separately.','Depot inventory and verified locations','None','Current and future sites distinguished');
add('T3','B',req,'E03','Classify power evidence as connection, charger nameplate, planned works or node capacity.','Power evidence table','E02','No node capacity presented as confirmed depot connection');
add('T3','B',req,'E04','Define justified connection hypotheses and infrastructure lead times with T4.','Base and alternative capacity cases','E03','Evidence, range and uncertainty recorded');
add('T3','B',req,'E05','Prepare engineering formulas on illustrative inputs while awaiting service data.','Checked screening calculations','E01','Sample values labelled illustrative');
add('T3','C',req,'E06','Join kilometres, peaks and vehicle-type evidence for the small example.','Line engineering input','N08; E05','Vehicle-type assumptions visible');
add('T3','D',req,'E07','Calculate average distance, energy and Depot/Opportunity/Not_feasible strategy for all lines.','File 2 engineering columns','N09; E06','Fixed ranges enforced; above-range treatment justified');
add('T3','C',req,'E08','Assign primary depots using evidence, distance and capacity; document the method.','Line-to-depot allocation','E02; N08','Every line has one primary depot in standard output');
add('T3','D',req,'E09','Complete the full-network allocation, then aggregate all lines to full-BEV depot energy and managed/unmanaged power.','File 3 base calculations','E07; E08','All strategies included; active buses exclude reserves');
add('T3','D',req,'E10','Classify readiness and test alternative connection and allocation assumptions.','Readiness and sensitivity results','E04; E09','Ready/Upgrade/Critical thresholds correct');
add('T3','D',req,'E11','Send enabling works, quantities, lead times and constraints to T4.','Infrastructure prerequisites','E09; E10','Costs and timing can be linked to the rollout');
add('T3','E',sim,'E12','Simulate duty energy, depot arrivals, chargers, power limits and next departures.','Charging traces and departure-risk events','N12; E04','Duty shortfalls and charging shortfalls shown separately');
add('T3','E',sim,'E13','Test charger outages and other operational uncertainties.','Supplementary stress cases','E12','Mandatory reference outputs remain fixed');
add('T3','F',req,'E14','Receive conversion years; finalise File 3 and engineering methods.','File_3.csv and engineering notebook section','E10; T12','Depot year equals latest assigned-line year; read-back checks');

add('T4','A',req,'T01','Inspect fleet history fields and define end-of-year active-vehicle counting.','Fleet source sample and counting rule','None','Service-entry/retirement boundaries stated');
add('T4','B',req,'T02','Reconstruct end-2020 and end-2025 zero-emission fleet, then reconcile official totals.','Baseline and historical pace evidence','T01','Dates, technologies and differing counts explained');
add('T4','B',req,'T03','Build orders ledger separating announcements, awards, optional quantities and deliveries.','Procurement ledger','None','Evidence status and delivery dates explicit');
add('T4','B',req,'T04','Research vehicle life, early retirement, reserves and hydrogen/other-technology treatment.','Fleet assumptions','T01','All propulsion categories reconciled to required fields');
add('T4','B',req,'T05','Build cost evidence for buses, chargers, civil works and grid reinforcement.','Cost register with price-year/tax scope','None','Fixed bus prices retained for mandatory outputs');
add('T4','B',req,'T06','Choose CNG and official 2025 electricity generation factors and document units/boundary.','Emissions-factor register','None','Factor compatible with activity units and required boundary');
add('T4','C',req,'T07','Define S0 historical pace and justified adjustments.','S0 rules and small example','T02; T03','Original and adjusted pace both reported');
add('T4','C',req,'T08','Demonstrate one conversion through purchase, infrastructure, energy and emissions.','Small integrated financial example','N08; E06; T05; T06','T6 can display traceable quantities');
add('T4','D',req,'T09','Create purchase/retirement ledger for S0 and S1, including reserves and replacement purchases.','Annual stock roll-forward','T02; T04; T07','Purchases not inferred only from net fleet growth');
add('T4','D',req,'T10','Allocate annual service-km across propulsion and standard/articulated types.','Annual service allocation','N09; T09','Within-year commissioning convention disclosed');
add('T4','D',req,'T11','Calculate annual electricity, CNG, emissions, avoided emissions and capex.','File 4 calculations','T05; T06; T10; E11','365 days, 90% efficiency and correct counterfactual');
add('T4','D',req,'T12','Rank line conversions and assign target-consistent years; iterate with T3 constraints.','File 2 priority/year/emissions fields','T09; E11','Unique ranks, ordered years, 2025 only with line evidence');
add('T4','E',req,'T13','Assess credibility of 2030; identify limiting constraints and earliest credible alternative if needed.','Feasibility diagnosis and alternative date','T11; T12','Required S1 still reaches 100% from 2030');
add('T4','E',req,'T14','Run material uncertainty tests and explain whether recommendations change.','Sensitivity findings','T11; T13','At least two material uncertainties covered across team');
add('T4','F',req,'T15','Export File 4 and write roadmap, investment, emissions and retirement discussion.','File_4.csv and scenario/report sections','T11; T13; T14','20 rows; stock identities; S1 checks and saved printouts');

add('T5','A',req,'B01','Check access for at least three eligible peer cities before committing.','Peer shortlist and access log','None','Actual source samples or documented access barriers');
add('T5','B',req,'B02','Record required bus-network boundary, reference day and fleet date for each peer.','Peer harmonisation sheets','B01','Scope matches brief, not convenient geography');
add('T5','B',req,'B03','Collect peer fleet, zero-emission stock, targets and charging evidence.','Peer evidence register','B02','Clean-fleet targets not confused with zero-tailpipe targets');
add('T5','C',req,'B04','Use T1 timetable method for at least one fully reproducible GTFS peer.','Peer timetable notebook','B02; N05','Bus-only filter and reference calendar visible');
add('T5','D',req,'B05','Complete service KPIs for remaining peers with reproducible methods or justified fallback.','Complete peer KPI rows','B03; B04','Every required field present; missing values explained');
add('T5','D',req,'B06','Combine Madrid totals and baseline with peer rows in File 1.','File 1 draft','B05; N09; T02','Madrid values reconcile with line model and baseline');
add('T5','E',req,'B07','Extract one transferable lesson per peer with limits and an implication for Madrid.','Lessons for Madrid','B05','Lesson changes or tests an implementation choice');
add('T5','E',opt,'B08','Extend to additional cities or day types only after minimum benchmark passes.','Additional comparison','B06','Additional scope deepens interpretation');
add('T5','F',req,'B09','Export File 1 and benchmark views, methods and citations.','File_1.csv and comparison section','B06; B07','URLs per row; calculations and read-back visible');

add('T6','A',req,'I01','Publish requirements checklist, shared schemas, evidence labels and handoff conventions.','Shared contracts and registers','None','All teams agree meanings, units and identifiers');
add('T6','A',req,'I02','Assign leads, reviewers and next handoffs; set deadlines together.','Owned task plan','I01','Every team has a lead and first deliverable');
add('T6','B',sim,'I03','Build a simple HTML layout with labelled test data and separate day/year controls.','Integration shell','I01','Test values cannot be mistaken for findings');
add('T6','C',sim,'I04','Connect small operations, demand, depot and conversion samples.','End-to-end preview','I03; N10; P04; E06; T08','One line can be traced through every analytical layer');
add('T6','D',req,'I05','Implement exact CSV schema and cross-file validation with owning teams.','Automated consistency report','I01; N09; E09; T11; B06','Failures identify the source table and owner');
add('T6','D',req,'I06','Integrate required route/depot maps and benchmark/scenario charts from shared outputs.','Four required HTML views','I05; E10; T11; B06','Required KPI data agree with final CSVs');
add('T6','E',sim,'I07','Connect playback and charging traces with clear observed/scheduled/simulated labels.','Operational simulation layers','I04; N12; E12; P11','No independent conflicting calculations in browser');
add('T6','E',sim,'I08','Add only controls backed by implemented scenario results and explanations.','Interactive supplementary cases','E13; T14; I07','Uncomputed combinations are disabled or explicitly unavailable');
add('T6','F',req,'I09','Collect executed notebooks; read back CSVs and show columns, types, counts, head(10), checks.','Reviewable notebook package','N14; E14; T15; B09','All relevant outputs saved and visible');
add('T6','F',req,'I10','Test single HTML by double-click without server, account or credentials.','Submission HTML','I06','Data embedded; libraries/base-map network needs disclosed');
add('T6','F',req,'I11','Capture all four required views including readable readiness and evidence legends.','Notebook and report appendix images','I06; I10','Static views match final data');
add('T6','F',req,'I12','Assemble 3–5-page main report with team methods, sources, assumptions and appendices. Include passenger extension if complete.','Analytical report','N14; E14; T15; B09; I11','Main body within limit; all required detail covered');
add('T6','F',req,'I13','Rehearse five-minute story: service, bottleneck, intervention, cost, emissions and conditions.','Pitch and timing notes','I12','Recommendation and critical assumptions clear');
add('T6','F',req,'I14','Freeze one final run and verify names, files, data versions and submission checklist.','Final submission package','I09; I10; I11; I12; I13','No placeholders, mismatched results or missing mandatory deliverables');

const tw=[75,60,65,95,390,245,190,300,120,140,110,255];
base('Task tracker','Detailed team work plan','Filter by team, phase or scope. Update amber fields. A–F are stages, not calendar-day commitments.',tw);
const tt=table('Task tracker',7,['Task ID','Team','Phase','Scope','Action / investigation','Output to hand over','Needs task(s)','Done when','Status','Assigned person','Due date','Evidence / blocker'],task,tw,{edit:['I','J','K','L'],freeze:2,minHeight:64});
statuses(tt.s,`I8:I${tt.end}`);tt.s.getRange(`K8:K${tt.end}`).setNumberFormat('dd mmm yyyy');
tt.s.getRange(`B8:B${tt.end}`).dataValidation={rule:{type:'list',values:roleRows.map(r=>r[0])}};
for(let r=19;r<=24;r++)role.getRange(`B${r}:E${r}`).formulas=[[
 `=COUNTIFS('Task tracker'!$B$8:$B$${tt.end},A${r})`,
 `=COUNTIFS('Task tracker'!$B$8:$B$${tt.end},A${r},'Task tracker'!$I$8:$I$${tt.end},"Done")`,
 `=COUNTIFS('Task tracker'!$B$8:$B$${tt.end},A${r},'Task tracker'!$I$8:$I$${tt.end},"Waiting")`,
 `=IF(B${r}=0,0,C${r}/B${r})`]];
role.getRange('E19:E24').setNumberFormat('0%');

const phases=[
 ['A','Source audit','Inspect GTFS, supply and calendar samples.','Inspect demand meaning and coverage.','Inspect depot evidence and fixed parameters.','Inspect fleet history, orders and factors.','Check peer access and required scopes.','Agree schemas, owners and contracts.','Each team has inspected a real sample and recorded gaps.'],
 ['B','Independent foundations','Build ID lookup, active services and distances.','Build source-ID demand profiles; investigate optional access data.','Geocode depots and define power hypotheses.','Reconcile baseline, historical pace and cost/factor tables.','Collect comparable peer stock and charging evidence.','Build validation structure and labelled test-data shell.','Shared identifiers, reference dates and baseline definitions agreed.'],
 ['C','Small connected example','Hand over contrasting lines and playback.','Join sample demand to the same lines.','Calculate sample energy and depot allocation.','Cost a sample conversion and define S0.','Prove at least one peer GTFS method.','Connect the small example end to end.','One service can be traced through demand, energy, infrastructure and cost.'],
 ['D','Full required analysis','Complete all eligible lines and supply exceptions.','Complete demand/service matching.','Complete all-line screening and depot requirements.','Complete S0/S1 and annual calculations.','Complete Madrid plus at least three peer rows.','Integrate required views and cross-file checks.','Mandatory datasets complete and mutually consistent.'],
 ['E','Simulation and uncertainty','Refine duties and alternative duty proxy.','Estimate service exposure and selected access measures.','Simulate charging and test infrastructure assumptions.','Diagnose credible completion and sensitivity.','Explain transferable lessons and limits.','Integrate computed controls and evidence labels.','Failures visible; conclusions revised where assumptions change.'],
 ['F','Submission','Save methods, tables and operations checks.','Save passenger figures, labels and limitations.','Save engineering tables, checks and methods.','Save roadmap, investment and emissions sections.','Save benchmark methods and source register.','Freeze, capture, package and rehearse.','All deliverables readable without running code; one final data version.']
];
const pw=[55,170,245,245,245,245,245,245,310];
base('Parallel plan','Parallel work and integration gates','Teams work across the same stages; advance when handoffs pass, not simply when time has elapsed.',pw);
table('Parallel plan',7,['Phase','Stage','T1 Operations','T2 Passengers','T3 Energy','T4 Transition','T5 Benchmark','T6 Integration','Exit condition'],phases,pw,{minHeight:85,freeze:2});
table('Parallel plan',17,['Step','Meeting / loop','T1 contribution','T2 contribution','T3 contribution','T4 contribution','T5 contribution','T6 contribution','Decision / record'],[
 ['1','Kickoff','Identify source/feed options.','Identify demand resolution.','List evidence gaps.','Identify baseline questions.','Identify peer options.','Assign leads and contracts.','Record date, owners and first sample handoff in Decisions.'],
 ['2','Daily check-in','Usable output; next input.','Usable output; next input.','Usable output; next input.','Usable output; next input.','Usable output; next input.','Record blocker owner and next action.','Update Task tracker, not a separate competing task list.'],
 ['3','Roadmap iteration','Check operating plausibility.','Explain passenger exposure.','Test energy and infrastructure.','Propose/revise sequence.','Add relevant peer lesson.','Display the consequence.','Preserve required S1 while documenting credible feasibility.'],
 ['4','Peer review','Review joins with T2.','Review passenger labels with T6.','Review duties with T1.','Review infrastructure with T3.','Review stock definitions with T4.','Review final output consistency.','Accept only outputs with evidence and passing checks.']
],pw,{minHeight:70,tableName:'MeetingPlan'});

const handoffs=[
 ['H01','Line lookup','T1','T2/T3/T4/T5/T6','One source-to-public-line mapping','Source ID, GTFS route ID, public line, validity dates','N03','Preserve text codes and report ambiguous mappings.'],
 ['H02','Line service','T1','T3/T4/T5','One line on reference day','Line ID, date, daily service km, official peak buses, supply date, proxy flag','N09','All eligible lines; source km and trip totals reconcile.'],
 ['H03','Trip playback','T1','T6','One trip with separate ordered stop events','Trip ID, line ID, shape ID, stop sequence, service-day seconds','N10','Schedule interpolation; times may exceed 24:00.'],
 ['H04','Vehicle duties','T1','T3/T6','One trip within a physical or estimated duty','Duty ID, trip ID, depot, departure/arrival, service/deadhead km, estimate flag','N12','Nonoverlapping trips and physically plausible transfers.'],
 ['H05','Demand profiles','T2','T4/T6','One line, date and time band','Line ID, band start/end, count, count definition, source date','P11','Demand is aggregate; dates and IDs reconcile.'],
 ['H06','Line engineering','T3','T1/T4/T6','One active line','Bus type, average km, battery kWh, strategy, primary depot','E07; E08','Use fixed screening values; explain above-range strategy.'],
 ['H07','Depot requirements','T3','T4/T6','One depot','Location, active buses, energy, managed/unmanaged MW, connection, evidence, readiness','E10','All line strategies included in full-BEV benchmark.'],
 ['H08','Infrastructure prerequisites','T3','T4','One enabling intervention','Depot, intervention, quantity, unit, earliest year, lead time, evidence','E11','Separate physical requirement from assumed cost.'],
 ['H09','Baseline and fleet ledger','T4','T3/T5/T6','One stock group or annual purchase/retirement','Date, propulsion, size, fleet count; scenario/year purchases and retirements','T02; T09','Baseline common to scenarios; stock reconciled to transactions.'],
 ['H10','Annual scenarios','T4','T6','One scenario and year','Exactly File 4 fields; supporting service-km allocation','T15','20 rows; annual activity distinct from year-end stock.'],
 ['H11','Conversion order','T4','T1/T3/T6','One active line','Line ID, unique rank, conversion year, rationale','T12','Better rank cannot imply later conversion year.'],
 ['H12','European benchmark','T5','T6','One selected city/network','Exactly File 1 fields plus supporting harmonisation notes','B09','Madrid plus at least three eligible capitals; required perimeters.'],
 ['H13','Simulation states','T3','T2/T6','One duty or depot at a simulation timestamp','Entity ID, scenario/year, time, energy, charge state, load, risk event','E12','Metric unit and scheduled/simulated status explicit.'],
 ['H14','Final result bundle','T6','Everyone','One immutable submitted run','Four CSVs, playback/layers, assumptions version, sources, checks','I14','Report, HTML and notebooks refer to the same run.']
];
const hw=[65,195,70,150,245,390,150,320];
base('Data handoffs','Data contracts and output schemas','Agree table meanings before coding. Every handoff includes dictionary, sources, exceptions and validation.',hw);
table('Data handoffs',7,['ID','Table / handoff','Producer','Consumers','One row represents','Key content','Ready after','Acceptance rule'],handoffs,hw,{freeze:2,minHeight:65});
const schemaRows=[
 ['File 1','European benchmark','T5','T6','One row per city','city, operator, reference_date, n_bus_lines, daily_bus_km, fleet_total, ze_fleet, ze_share_pct, fleet_data_year, ze_target_year, charging_model, energy_full_bev_mwh_day, grid_co2_g_kwh, source_urls','Brief pp.13–14','Madrid + at least three peers. Empty only when no defensible estimate; explain.'],
 ['File 2','Line electrification','T1','T3/T4/T6','One active EMT line','line_id, daily_km, peak_buses, km_per_bus_day, bus_type, energy_kwh_bus_day, charging_strategy, depot_name, priority_rank, electrification_year, co2_avoided_t_year','Brief pp.14–15','All eligible lines; official supply mandatory; preserve string identifiers.'],
 ['File 3','Depot electrification','T3','T4/T6','One modelled depot','depot_name, latitude, longitude, n_lines_assigned, buses_assigned, night_energy_mwh, peak_mw_unmanaged, peak_mw_managed, connection_mw_estimate, connection_evidence, readiness_status, conversion_year','Brief pp.15–16','Full-BEV standard case; all assigned lines included, independent of File 4 hydrogen.'],
 ['File 4','Transition trajectory','T4','T6','One scenario-year','year, scenario, fleet_total, n_bev, n_h2, n_cng, ze_share_pct, electricity_mwh, cng_t, co2_t, co2_avoided_t, capex_meur','Brief pp.16–17','Exactly 20 rows: years 2026–2035 and integer scenarios 0/1.']
];
table('Data handoffs',25,['File','Content','Owner','Consumers','Row definition','Exact column names','Specification','Key rule'],schemaRows,hw,{minHeight:125,tableName:'MandatorySchemas'});

const requirementRows=[
 ['R01','Scope','Use all EMT lines active on the selected reference day, including night and special services.','T1','File 2 / notebook','Brief §2','Not checked',null],
 ['R02','Reference day','Tuesday/Wednesday, working day outside school/public holidays and summer schedule; valid feed and no known major disruption.','T1/T5','Dates and rationale','Brief §2, §4.5','Not checked',null],
 ['R03','Baseline','Use evidenced end-2025 fleet; reconcile publications and differences from service date.','T4','Baseline printed in notebook','Brief §2, §4.1','Not checked',null],
 ['R04','Official supply','Peak buses must use official daily line/time-band supply. Keep unmatched active lines with documented proxies.','T1','File 2 and exceptions','Brief §5.2','Not checked',null],
 ['R05','S0','Historical pace = (ZE end-2025 minus ZE end-2020)/5, then documented procurement/renewal adjustment.','T4','Report original and adjusted pace','Brief Objective 3','Not checked',null],
 ['R06','S1','100% zero-tailpipe fleet by end-2030, maintained through 2035; diagnose realistic constraints separately.','T4','File 4 and credible-year discussion','Brief Objective 3','Not checked',null],
 ['R07','Benchmark','Madrid plus at least three of London, Paris, Berlin, Brussels, Helsinki, Copenhagen. One peer fully reproducible from GTFS.','T5','File 1 and peer notebook','Brief §4.4','Not checked',null],
 ['R08','Peer boundaries','London TfL; Paris former end-2025 RATP network; Berlin BVG; Brussels STIB/MIVB; whole HSL; Copenhagen/ Frederiksberg Movia lines.','T5','Peer scope notes','Brief §4.4','Not checked',null],
 ['R09','Depot names','Five established centres. Las Tablas only as a substantiated future scenario; no automatic baseline allocation.','T3','Depot evidence','Brief §4.2','Not checked',null],
 ['R10','Allocation uncertainty','Test an alternative line-to-depot allocation and alternative connection hypothesis. Reconcile reserves separately.','T3/T4','Sensitivity and fleet reconciliation','Brief §4.2, Rule 4','Not checked',null],
 ['R11','Duty uncertainty','Identify lines exceeding range under an alternative vehicle-duty proxy, beyond average line screening.','T1/T3','Duty sensitivity','Brief Rule 2','Not checked',null],
 ['R12','Assumptions','Document variables, values/ranges, V/D/P/A class, evidence, impact and sensitivity. Test at least two material uncertainties.','All','Report annex and notebooks','Brief §4.6','Not checked',null],
 ['R13','Mandatory CSV format','Exact filenames File_1.csv to File_4.csv. UTF-8, comma separated, decimal point, header and exact schemas.','T6','Four CSV files','Brief §5.2','Not checked',null],
 ['R14','HTML','One interactive HTML with embedded data, opening without server, installation, licence or login. Online map/library dependencies permitted.','T6','HTML double-click test','Brief §5.3','Not checked',null],
 ['R15','Four views','Route map; depot map with readiness/evidence; benchmark; S0/S1 comparison. Same required data as CSVs.','T6','Interactive and static views','Brief §5.3','Not checked',null],
 ['R16','Notebooks','Executed Colab .ipynb with narrative and saved outputs. Read saved CSVs back and print columns, types, rows, head(10), cross-file checks.','All/T6','Visible final notebook cells','Brief §5.1','Not checked',null],
 ['R17','Report and pitch','3–5 main pages excluding references/annexes; include assumptions, limitations, reconciliation, lessons and credible roadmap. Five-minute finalist pitch.','All/T6','Report and presentation','Brief §5.4–5.5','Not checked',null],
 ['R18','Snapshots','All four required views appear in executed notebooks and report appendix. Readiness colours and evidence labels readable.','T6','Static captures','Brief §5.3','Not checked',null],
 ['R19','Cross-file consistency','Madrid File 1 km/count equal File 2; baseline matches File 4 starting point; File 3 aggregates lines; rank/year consistent.','T6 + owners','Computed checks','Brief Rule 3','Not checked',null],
 ['R20','Annual accounting','Document BEV/H2/CNG and size-class service-km shares, annual commissioning and purchases/retirements.','T4','Activity and stock ledger','Brief File 4','Not checked',null],
 ['R21','Emissions boundaries','State CNG combustion, electricity generation and any separately identified upstream H2 treatment consistently.','T4','Factor notes and formulas','Brief §4.3, File 4','Not checked',null],
 ['R22','Cost basis','Annual capex in constant 2025 EUR, excluding VAT and undiscounted. Include every bus purchased and enabling works. Discuss early retirement.','T4','Investment schedule','Brief File 4','Not checked',null],
 ['R23','Readiness thresholds','Ready: managed MW <= connection. Upgrade: connection < managed MW <= 1.5 × connection. Critical: managed MW > 1.5 × connection.','T3','Conditional, indicative readiness','Brief Rule 4','Not checked',null],
 ['R24','Depot formulas','Battery MWh = sum(peak_buses × energy_kwh_bus_day)/1000. Unmanaged MW = buses_assigned × 100/1000. Managed MW = battery MWh/(7 × 0.90).','T3','Reproducible File 3 aggregation','Brief File 3','Not checked',null],
 ['R25','Line avoided CO2','Compare full BEV operation against CNG over daily_km × 365, by bus type. Include electricity charging losses and compatible fuel/electricity factors.','T4','File 2 annual avoided tonnes','Brief File 2','Not checked',null],
 ['R26','Scenario counterfactual','File 4 avoided emissions compare against fixed end-2025 zero-emission fleet and service-km shares, with the same annual fleet, service and emission boundary as that scenario.','T4','Counterfactual calculation','Brief File 4','Not checked',null],
 ['R27','Line conversion rules','Unique ranks 1…N, consistent with years 2025–2030. Use 2025 only with evidence a line was fully zero-tailpipe at baseline. Not_feasible still needs a target-consistent S1 year.','T4','Line ranking and assumptions','Brief File 2 / Rule 2','Not checked',null],
 ['R28','Tools and working mediums','Shared repository for reusable code; Colab for executed explanation; tables/geography for model exchange; one HTML for the map; report and slides for decisions.','All / T6','Agreed tool access and handoffs','Team working plan','Not checked',null]
];
const rw=[70,170,570,125,285,175,135,280];
base('Requirements','Competition requirements and fixed inputs','Required rules come from the supplied updated brief. Supplementary simulations must be labelled separately.',rw);
const rr=table('Requirements',7,['ID','Topic','Requirement','Owner','Evidence to show','Brief location','Review status','Review note'],requirementRows,rw,{edit:['G','H'],freeze:2,minHeight:62});
statuses(rr.s,`G8:G${rr.end}`,['Not checked','Pass','Needs work']);
const constants=[
 ['C01','Standard consumption',1.30,'kWh/km','Annual average, inclusive of HVAC; battery energy','T3','Brief §4.5','Sensitivity alternatives separate'],
 ['C02','Articulated consumption',1.85,'kWh/km','Annual average, inclusive of HVAC; battery energy','T3','Brief §4.5','No extra heat uplift in mandatory case'],
 ['C03','Standard effective range',300,'km/day','Depot classification iff average distance <= range','T3','Brief §4.5 / Rule 2','Above range justify Opportunity or Not_feasible'],
 ['C04','Articulated effective range',240,'km/day','Depot classification iff average distance <= range','T3','Brief §4.5 / Rule 2','Average screening is not full-duty proof'],
 ['C05','Charger nameplate',100,'kW','Nominally one position per active electric bus','T3','Brief §4.5','Mandatory unmanaged power reference'],
 ['C06','Overnight window',7,'hours','23:00–06:00','T3','Brief §4.5','Managed MW = battery MWh / (7 × 0.90)'],
 ['C07','Charging efficiency',0.90,'share','Grid input = battery energy / efficiency','T3/T4','Brief §4.5','Use 90%, not 0.90%'],
 ['C08','Standard CNG use',0.45,'kg/km','Use with compatible MITECO emissions factor','T4','Brief §4.5','Convert kg to tonnes for File 4'],
 ['C09','Articulated CNG use',0.65,'kg/km','Use with compatible MITECO emissions factor','T4','Brief §4.5','Keep size-class activity explicit'],
 ['C10','Standard bus price',615000,'EUR/bus','Excludes VAT','T4','Brief §4.5','Mandatory fixed purchase price'],
 ['C11','Articulated bus price',800000,'EUR/bus','Excludes VAT','T4','Brief §4.5','Mandatory fixed purchase price'],
 ['C12','Annualisation',365,'equivalent days','Files 2 and 4 annual energy/fuel/emissions','T4','Brief §4.5','Alternative real day mix supplementary'],
 ['C13','Benchmark energy factor',1.30,'kWh/km','All cities including Madrid, before charging losses','T5','Brief §4.5','File 1 energy need not match File 2 energy'],
 ['C14','Electricity emissions factor',null,'select and cite','Official 2025 generation factor held constant 2026–2035','T4','Brief §4.5','Unselected input; do not substitute zero'],
 ['C15','CNG emissions factor',null,'select and cite','Latest suitable MITECO factor and compatible unit','T4','Brief §4.5','Unselected input; do not substitute zero']
];
const constantsStart=rr.end+5;
table('Requirements',constantsStart,['ID','Parameter','Mandatory value','Unit','Meaning / formula','Owner','Source','Important distinction'],constants,[70,170,570,125,285,175,135,280],{minHeight:48,tableName:'FixedInputs'});
sheets['Requirements'].getRange(`C${constantsStart+1}:C${constantsStart+15}`).setNumberFormat('#,##0.00');sheets['Requirements'].getRange(`C${constantsStart+7}`).setNumberFormat('0%');

const sources=[
 ['S00','All','Updated datathon brief','Supplied PDF','IE_Datathon_Kearney_EMT_updated.pdf','Exact scope, fixed parameters and submission specification','Supplied competition specification','Use the supplied version as authority'],
 ['S01','T1','EMT GTFS','Official dataset','https://datos.emtmadrid.es/dataset/gtfs-de-emtmadrid','Timetables, shapes, trips, stops and calendars','Catalogue checked; files not audited','Inspect validity, shape distances and block IDs'],
 ['S02','T1','EMT daily bus supply','Official dataset','https://datos.emtmadrid.es/dataset/oferta-de-autobuses-diaria','Mandatory line/time-band peak bus allocations','Catalogue checked; files not audited','Check dates, time bands and internal codes'],
 ['S03','T1/T2','EMT lines','Official dataset','https://datos.emtmadrid.es/dataset/lineas-emt','ID lookup and supporting line geography','Catalogue checked; files not audited','Reconcile internal codes to GTFS/public labels'],
 ['S04','T1','Operating calendar','Official dataset','https://datos.emtmadrid.es/dataset/calendario-de-operacion-de-lineas-de-autobuses-de-emtmadrid','Operating day types','Catalogue checked; files not audited','Combine with GTFS calendar and holiday checks'],
 ['S05','T1','Madrid school calendar','Official calendar','https://www.comunidad.madrid/educacion/calendario-escolar?language=es','School-holiday screening','Page checked','Also verify public holidays and known disruptions'],
 ['S06','T2','EMT passenger demand','Official dataset','https://datos.emtmadrid.es/dataset/demanda-diaria-viajeros-autobus','Demand by day, line and time band','Catalogue checked; files not audited','Not individual bus occupancy; inspect count definition'],
 ['S07','T2','EMT satisfaction surveys','Official dataset','https://datos.emtmadrid.es/dataset/encuestas-de-satisfaccion','Optional passenger-experience context','Catalogue checked; files not audited','Inspect questionnaire, sample and weighting'],
 ['S08','T2','Madrid population register','Official dataset','https://datos.madrid.es/en/dataset/200076-0-padron','Optional population and accessibility context','Catalogue checked; files not audited','Match geography/date; population alone is not access'],
 ['S09','T1/T2','CRTM open data','Official portal','https://datos.crtm.es/','Supporting network geography and feeds','Portal checked','Filter EMT; other modes outside mandatory Madrid model'],
 ['S10','T1/T5','GTFS specification','Method documentation','https://gtfs.org/documentation/schedule/reference/','Calendars, IDs, shapes, times and blocks','Reference checked','Use service-day times beyond midnight correctly'],
 ['S11','T3/T4','EMT main figures','Official publication','https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Somos/Principales-cifras.aspx?lang=es-ES','Fleet/facility cross-checks','Page checked','Reconcile dates and scope against fleet history'],
 ['S12','T3/T4','EMT procurement','Official portal','https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Perfil-de-contratante.aspx','Tenders, awards, technical specifications and works','Entry point checked','Announcements are not delivered capacity'],
 ['S13','T3','Las Tablas project','Official project announcement','https://www.emtmadrid.es/getattachment/9bac36e2-56ef-4aa5-a8d4-6b904b237b5b/EMT-Madrid-adjudica-el-proyecto-para-construir-el.aspx','Evidence for a future depot option','Source checked','Not evidence of operating baseline capacity'],
 ['S14','T3','Distribution demand capacity','Official distributor page','https://www.edistribucion.com/es/red-electrica/nodos-capacidad-red/capacidad-demanda.html','Possible node-level capacity evidence','Page checked','First verify relevant distributor; node != depot connection'],
 ['S15','T4','EMT fleet history','Official dataset','https://datos.emtmadrid.es/es/dataset/historico-de-flota-de-autobuses','Baseline and historical zero-emission stock','Catalogue checked; files not audited','Inspect active/retired dates and technology categories'],
 ['S16','T4','Red Eléctrica emissions','Official data','https://www.ree.es/es/datos/generacion/no-renovables-detalle-emisiones-CO2?end_date=2025-12-31T23%3A59&start_date=2021-01-01T00%3A00&systemElectric=peninsular&time_trunc=year','2025 generation emissions factor','Page checked; factor not selected','Linked view is peninsular; choose/document boundary'],
 ['S17','T4','MITECO factors','Official factors','https://www.miteco.gob.es/es/cambio-climatico/temas/registro-huella/huella-de-carbonoinscripcion.html','Fuel emissions factors','Entry checked; factor not selected','Select correct CNG factor and unit'],
 ['S18','T5','HSL open data','Official portal','https://www.hsl.fi/en/opendata','Candidate Helsinki timetable source','Docs checked; feed not audited','Filter buses within whole HSL area; preserve feed version'],
 ['S19','T5','VBB datasets','Official portal','https://unternehmen.vbb.de/digitale-services/datensaetze/','Candidate Berlin timetable source','Docs checked; feed not audited','Regional multimodal feed; filter BVG buses'],
 ['S20','T5','STIB/MIVB catalogue','Mobility data catalogue','https://data.belgianmobility.io/en/data.html?agency=stibmivb','Candidate Brussels timetable source','Catalogue checked; access not tested','Check registration/download terms and bus-only scope'],
 ['S21','T5','BVG publications','Official publications','https://www.bvg.de/de/unternehmen/medienportal/publikationen','Fleet and transition evidence','Entry checked','Verify stock date and zero-emission definitions']
].map(r=>[...r,null,null,null]);
const sw=[65,80,210,180,490,285,255,310,125,130,210];
base('Sources','Research resources and acquisition log','Catalogue checks identify starting points; amber fields record the team’s actual download and validation.',sw);
const sr=table('Sources',7,['ID','Team','Resource','Source type','URL / supplied reference','Use','Current knowledge','Check before use','Download date','Data period','Local file / notes'],sources,sw,{edit:['I','J','K'],freeze:3,minHeight:64});
sr.s.getRange(`I8:I${sr.end}`).setNumberFormat('dd mmm yyyy');

const decisions=[
 ['D01','All','Named leads and members','Who owns each workstream and who reviews it?','Kickoff',null,null,'Open',null],
 ['D02','T1','Reference day','Which valid Tuesday/Wednesday meets all calendar and disruption conditions?','Before network totals',null,null,'Open',null],
 ['D03','T1/T2','Identifier rules','How do GTFS, internal EMT and public line codes map?','Before cross-source joins',null,null,'Open',null],
 ['D04','T4','2025 baseline','Which fleet count and technology breakdown are evidenced, and why do publications differ?','Before scenarios',null,null,'Open',null],
 ['D05','T3','Vehicle type','How is predominant standard/articulated type assigned per line?','Before line energy',null,null,'Open',null],
 ['D06','T3','Depot allocation','Which rule assigns primary depots, and which alternative will be tested?','Before depot aggregation',null,null,'Open',null],
 ['D07','T3','Connections','What is directly evidenced; what base/range must be estimated?','Before readiness',null,null,'Open',null],
 ['D08','T4','Reserves','How will active demand and reserve/maintenance fleet reconcile?','Before purchases',null,null,'Open',null],
 ['D09','T2','Passenger scope','Which demand/convenience measures can the evidence support?','Before passenger layers',null,null,'Open',null],
 ['D10','T2','Crowding decision','Is there sufficient evidence for onboard loads, or should we defer them?','Before optional crowding work',null,null,'Open',null],
 ['D11','T5','Peer selection','Which three eligible cities pass access and comparability checks?','Before full peer processing',null,null,'Open',null],
 ['D12','T4','S0 adjustment','What historical pace and evidenced adjustment will be used?','Before File 4',null,null,'Open',null],
 ['D13','T4','Annual activity','How are within-year deliveries and service-km shares handled?','Before annual energy/emissions',null,null,'Open',null],
 ['D14','T3/T4','Sensitivity choices','Which material uncertainties could change the recommendation?','Before stress tests',null,null,'Open',null],
 ['D15','T6','First integrated sample','Which contrasting lines and depot allocation demonstrate the full chain?','After source audit',null,null,'Open',null],
 ['D16','All','Dates and capacity','When is each gate due and what can each team realistically deliver?','Kickoff',null,null,'Open',null],
 ['D17','T6','Simulation controls','Which controls correspond to computed results and which should be deferred?','Before interactive release',null,null,'Open',null],
 ['D18','T6','Final run','Which data and assumption versions define the submitted run?','Before submission',null,null,'Open',null]
];
const dw=[65,85,185,420,230,330,160,125,290];
base('Decisions','Team discussion worksheet','Record the agreed answer, owner and evidence. Keep unresolved questions visible.',dw);
const dr=table('Decisions',7,['ID','Team','Topic','Question to resolve','Needed by','Agreed answer','Decision owner','Status','Evidence / next action'],decisions,dw,{edit:['F','G','H','I'],freeze:2,minHeight:68});
statuses(dr.s,`H8:H${dr.end}`,['Open','Investigating','Agreed','Revisit']);

const submission=[
 ['Q01','Executed Colab notebooks','All / T6','Saved narrative, tables, charts and intermediate checks. No need for judges to rerun.','Not checked',null,null],
 ['Q02','CSV read-back cells','All / T6','Read saved files. Print columns, data types, row counts, head(10) and consistency checks.','Not checked',null,null],
 ['Q03','File_1.csv','T5','Madrid + at least 3 eligible peers. Exact fields; sources in every row. One peer GTFS reproducible.','Not checked',null,null],
 ['Q04','File_2.csv','T1 + T3/T4','Every active line. Official supply or explained exception. Strategies, ranks and years valid.','Not checked',null,null],
 ['Q05','File_3.csv','T3','Every modelled depot. Reproducible aggregation, evidence labels and correct readiness thresholds.','Not checked',null,null],
 ['Q06','File_4.csv','T4','Exactly 20 rows. Fleet identities correct. S1 100% ZE and zero CNG in 2030–2035.','Not checked',null,null],
 ['Q07','Single interactive HTML','T6','Double-click opens without server, installation, account or credentials. Data embedded.','Not checked',null,null],
 ['Q08','Route map','T6 / T1','Routes coloured by strategy or electrification year. Supporting data from File 2.','Not checked',null,null],
 ['Q09','Depot map','T6 / T3','Assigned lines/buses, managed MW, connection estimate, readiness and evidence visible.','Not checked',null,null],
 ['Q10','Benchmark and scenarios','T6 / T4/T5','Comparison views use submitted Files 1 and 4; periods and definitions clear.','Not checked',null,null],
 ['Q11','Static captures','T6','All four required views in notebook and report appendix; legends readable.','Not checked',null,null],
 ['Q12','Analytical report','All / T6','3–5 main pages, sources/annexes additional. Methods, baseline, assumptions, sensitivities and roadmap covered.','Not checked',null,null],
 ['Q13','Lessons for Madrid','T5 / T4','Explain transferable peer lessons and limits; link to investment/implementation choices.','Not checked',null,null],
 ['Q14','Feasibility conclusion','T4 / T3','State whether 2030 is credible, constraints, earliest credible year if not, and required changes.','Not checked',null,null],
 ['Q15','Pitch','All / T6','Five-minute finalist presentation with recommendation, trade-offs and critical conditions.','Not checked',null,null],
 ['Q16','Sources and access','All','Download dates, versions and public access documented. Restricted-source acquisition explained; no credentials included.','Not checked',null,null],
 ['Q17','Final consistency','All / T6','CSV, notebook, HTML, report and pitch agree with the same final model run.','Not checked',null,null],
 ['Q18','Submission form','T6','Confirm organiser instructions, team name and actual deadline. Deliver mandatory files in requested form.','Not checked',null,null]
];
const qw=[65,235,135,570,140,170,360];
base('Submission','Final review worksheet','These are manual acceptance records; evidence links must support any Pass status.',qw);
const qr=table('Submission',7,['ID','Deliverable / check','Accountable team','Acceptance criteria','Review status','Reviewer','Evidence / unresolved issue'],submission,qw,{edit:['E','F','G'],freeze:2,minHeight:60});
statuses(qr.s,`E8:E${qr.end}`,['Not checked','Pass','Needs work']);

// Cross-check task links and formulas. Temporary edits are restored before export.
const ids=new Set(task.map(r=>r[0]));
for(const r of task)if(r[6]!=='None')for(const dep of r[6].split('; ').map(x=>x.trim()))if(!ids.has(dep))throw new Error(`Unknown task dependency ${r[0]} -> ${dep}`);
if(ids.size!==task.length)throw new Error('Duplicate task ID');
const visited=new Set(),visiting=new Set();
function visit(id){if(visiting.has(id))throw new Error('Dependency cycle at '+id);if(visited.has(id))return;visiting.add(id);const r=task.find(t=>t[0]===id);if(r[6]!=='None')r[6].split('; ').forEach(visit);visiting.delete(id);visited.add(id);}
ids.forEach(visit);
for(const team of roleRows.map(r=>r[0]))if(!task.some(r=>r[1]===team))throw new Error('Missing team');
tt.s.getRange('I8').values=[['Done']];wb.recalculate();
if(role.getRange('C19').values[0][0]!==1)throw new Error('Status change did not update completion count');
tt.s.getRange('I8').values=[['Waiting']];wb.recalculate();
if(role.getRange('C19').values[0][0]!==0 || role.getRange('D19').values[0][0]!==1)throw new Error('Waiting count wrong');
tt.s.getRange('I8').values=[['Not started']];wb.recalculate();
const inspect=await wb.inspect({kind:'table',range:"'Team roles'!A18:F24",include:'values,formulas',tableMaxRows:7,tableMaxCols:6,maxChars:3000});
console.log(inspect.ndjson);
const errs=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:30},summary:'Formula error scan',maxChars:2000});
console.log(errs.ndjson);
const file=await SpreadsheetFile.exportXlsx(wb);await file.save(`${out}/Madrid_Electric_Six_Team_Worksheet.xlsx`);
await fs.writeFile(`${scratch}/manifest.json`,JSON.stringify({taskCount:task.length,teamCounts:Object.fromEntries(roleRows.map(r=>[r[0],task.filter(t=>t[1]===r[0]).length])),sheets:meta},null,2));
for(const name of names){
 const m=meta.find(x=>x.name===name);const end=Math.min(m.end,13);
 const preview=await wb.render({sheetName:name,range:`A1:${col(Math.min(m.headers,8))}${end}`,scale:1,format:'png'});
 await fs.writeFile(`${scratch}/${name.replaceAll(' ','_')}.png`,new Uint8Array(await preview.arrayBuffer()));
}
for(const [name,range,label] of [['Team roles','A16:F24','Progress'],['Data handoffs','A25:H29','Schemas'],['Requirements',`A${constantsStart}:H${constantsStart+15}`,'Constants'],['Task tracker','I7:L15','Editable_tasks'],['Start here','A22:D35','Glossary']]){
 const p=await wb.render({sheetName:name,range,scale:1,format:'png'});
 await fs.writeFile(`${scratch}/${label}.png`,new Uint8Array(await p.arrayBuffer()));
}
console.log(JSON.stringify({file:`${out}/Madrid_Electric_Six_Team_Worksheet.xlsx`,tasks:task.length,sheets:names.length}));
