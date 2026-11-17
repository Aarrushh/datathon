"""Build the five-minute pitch deck as one self-contained HTML file.

Charts and tables are drawn from Files 1-4 and the handoff tables. Headline
numbers quoted in the slide text are checked against the files first, so the
build fails if a file changes and the text no longer matches.

Run: pipeline/.venv/Scripts/python.exe -I pipeline/deliverables/pitch/build_deck.py
"""

import base64
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPE = HERE.parents[1]


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


f1 = read(PIPE / "analysis" / "files" / "File_1.csv")
f2 = read(PIPE / "analysis" / "files" / "File_2.csv")
f3 = read(PIPE / "analysis" / "files" / "File_3.csv")
f4 = read(PIPE / "analysis" / "files" / "File_4.csv")
led = read(PIPE / "analysis" / "handoff" / "fleet_ledger_capex.csv")
sim = read(PIPE / "analysis" / "handoff" / "sim" / "sim_summary.csv")

# ---------- numbers ----------
n_lines = len(f2)
n_depot = sum(r["charging_strategy"] == "Depot" for r in f2)
peak_buses = sum(int(float(r["peak_buses"])) for r in f2)
daily_km = sum(float(r["daily_km"]) for r in f2)
unmanaged = sum(float(r["peak_mw_unmanaged"]) for r in f3)
managed = sum(float(r["peak_mw_managed"]) for r in f3)
TODAY_MW = {
    "Carabanchel": 17.3,
    "Fuencarral": 7.75,
    "La Elipa": 0.04,
    "Entrevías": 2.65,
    "Sanchinarro": 3.235,
}
contracted = sum(TODAY_MW.values())  # La Elipa has 0.04 MW today; its 20 MW is planned
capex = {s: sum(float(r["capex_meur"]) for r in f4 if r["scenario"] == s) for s in "01"}
avoided = {
    s: sum(float(r["co2_avoided_t"]) for r in f4 if r["scenario"] == s) / 1000
    for s in "01"
}
s1 = [r for r in led if r["scenario"] == "1"]
s1_buy = [int(float(r["ze_added"])) for r in s1 if int(r["year"]) <= 2030]
parts = {
    "Buses": sum(float(r["bus_eur"]) for r in s1) / 1e6,
    "Chargers": sum(float(r["charger_eur"]) for r in s1) / 1e6,
    "Depot works": sum(float(r["works_eur"]) for r in s1) / 1e6,
    "Grid": sum(float(r["grid_eur"]) for r in s1) / 1e6,
}
sim30 = [r for r in sim if r["scenario"] == "1" and r["year"] == "2030"]
duties = sum(int(float(r["electric_duties"])) for r in sim30)
short = sum(int(float(r["duties_short"])) for r in sim30)

# ---------- the slide text quotes these; stop if the files disagree ----------
checks = [
    (n_lines, 234),
    (n_depot, 228),
    (peak_buses, 2000),
    (round(daily_km, -3), 339000),
    (round(unmanaged), 200),
    (round(managed), 71),
    (round(contracted), 31),
    (round(capex["0"]), 924),
    (round(capex["1"]), 1273),
    (round(avoided["0"]), 354),
    (round(avoided["1"]), 843),
    (s1_buy, [159, 158, 485, 472, 474]),
    (duties, 2098),
    (short, 93),
    (round(100 * parts["Buses"] / capex["1"]), 89),
    (round(parts["Depot works"]), 69),
    (round(parts["Grid"], 1), 3.8),
]
bad = [c for c in checks if c[0] != c[1]]
if bad:
    raise SystemExit(f"Slide text no longer matches the files: {bad}")


def img(name, x, y, w, h, out_w):
    """A crop of a 1440x900 capture, shown out_w pixels wide."""
    data = base64.b64encode((HERE / "img" / name).read_bytes()).decode()
    k = out_w / w
    return (
        f'<div class="shot" style="width:{out_w}px;height:{h * k:.0f}px;'
        f"background-image:url(data:image/png;base64,{data});"
        f'background-size:{1440 * k:.0f}px {900 * k:.0f}px;background-position:-{x * k:.0f}px -{y * k:.0f}px"></div>'
    )


def hbar(label, value, vmax, cls, text):
    return (
        f'<div class="hb"><div class="hb-l">{label}</div>'
        f'<div class="hb-t"><div class="hb-f {cls}" style="width:{100 * value / vmax:.1f}%"></div></div>'
        f'<div class="hb-v">{text}</div></div>'
    )


# ---------- slide 3: depot table ----------
order = ["Carabanchel", "La Elipa", "Fuencarral", "Sanchinarro", "Entrevías"]
by = {r["depot_name"]: r for r in f3}
rows = ""
for d in order:
    r = by[d]
    need, conn = float(r["peak_mw_managed"]), float(r["connection_mw_estimate"])
    ratio = need / conn
    status = r["readiness_status"]
    mark = "✓" if status == "Ready" else "!"
    conn_txt = (
        f"{(conn if abs(conn - round(conn, 2)) < 1e-9 else round(conn, 1)):g}"
        + (" <small>planned</small>" if d == "La Elipa" else "")
    )
    rows += (
        f"<tr><td>{d}</td><td class='n'>{need:.1f}</td><td class='n'>{conn_txt}</td>"
        f"<td class='n'>{ratio:.1f}×</td>"
        f"<td><span class='chip {status.lower()}'>{mark} {status}</span></td></tr>"
    )

# ---------- slide 4: buses per year ----------
W, H, L, B, T = 620, 380, 50, 44, 26
ymax = 550
ys = lambda v: H - B - (H - B - T) * v / ymax
bw, gap = 66, 24
PR = L + 22 + 5 * bw + 4 * gap + 10  # right edge of the plot; labels sit beyond it
svg = [
    f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
    f'aria-label="Buses bought per year in S1: {", ".join(map(str, s1_buy))}; EMT best year 382">'
]
for v in (0, 100, 200, 300, 400, 500):
    svg.append(
        f'<line x1="{L}" x2="{PR}" y1="{ys(v):.1f}" y2="{ys(v):.1f}" class="grid"/>'
        f'<text x="{L - 8}" y="{ys(v) + 4:.1f}" class="tick" text-anchor="end">{v}</text>'
    )
for i, v in enumerate(s1_buy):
    x = L + 22 + i * (bw + gap)
    over = v > 382
    svg.append(
        f'<path d="M{x},{ys(0):.1f} V{ys(v) + 4:.1f} q0,-4 4,-4 H{x + bw - 4} q4,0 4,4 V{ys(0):.1f} Z" '
        f'class="{"bar over" if over else "bar"}"/>'
        f'<text x="{x + bw / 2}" y="{ys(v) - 8:.1f}" class="val" text-anchor="middle">{v}</text>'
        f'<text x="{x + bw / 2}" y="{H - B + 20}" class="tick" text-anchor="middle">{2026 + i}</text>'
    )
svg.append(
    f'<line x1="{L}" x2="{PR}" y1="{ys(382):.1f}" y2="{ys(382):.1f}" class="ref"/>'
    f'<text x="{PR + 8}" y="{ys(382) - 3:.1f}" class="reflab">EMT best</text>'
    f'<text x="{PR + 8}" y="{ys(382) + 15:.1f}" class="reflab">year: 382</text>'
    f'<line x1="{L}" x2="{PR}" y1="{ys(77):.1f}" y2="{ys(77):.1f}" class="ref2"/>'
    f'<text x="{PR + 8}" y="{ys(77) - 3:.1f}" class="reflab">2021-2025</text>'
    f'<text x="{PR + 8}" y="{ys(77) + 15:.1f}" class="reflab">pace: 77</text></svg>'
)
chart4 = "".join(svg)

peers = "".join(
    f"<tr><td>{r['city']}</td><td class='n'>{float(r['ze_share_pct']):.1f}%</td>"
    f"<td class='n'>{r['ze_target_year'] or 'none'}</td></tr>"
    for r in f1
)

# ---------- slide 5: cost ----------
cost_bars = hbar(
    "S0 trend",
    capex["0"],
    1400,
    "c0",
    f"<b>{capex['0']:,.0f} M€</b> · avoids {avoided['0']:,.0f} kt CO2",
) + hbar(
    "S1 by 2030",
    capex["1"],
    1400,
    "c1",
    f"<b>{capex['1']:,.0f} M€</b> · avoids {avoided['1']:,.0f} kt CO2",
)
tot = sum(parts.values())
split = "".join(
    f'<div class="seg s{i}" style="width:{max(100 * v / tot, 0.6):.2f}%"></div>'
    for i, v in enumerate(parts.values())
)
split_leg = "".join(
    f'<span><i class="s{i}"></i>{k} {v:,.0f} M€</span>'
    if v >= 10
    else f'<span><i class="s{i}"></i>{k} {v:.1f} M€</span>'
    for i, (k, v) in enumerate(parts.items())
)

MAP = dict(x=16, y=90, w=1054, h=628)

slides = [
    dict(
        time="0:00-0:35",
        kicker="The answer",
        cls="title",
        body=f"""
<h1>100% zero-emission by <em>2032</em>,<br>with managed charging from day one</h1>
<p class="lede">Madrid asked whether its buses can be fully zero-emission by 2030. Technically, yes. Credibly, 2032.</p>
<div class="tiles">
  <div class="tile"><b>228 <small>of 234</small></b><span>lines run a full day on one overnight charge</span></div>
  <div class="tile"><b>71 MW <small>vs 31 MW</small></b><span>needed at the depots with managed charging, against contracted power today</span></div>
  <div class="tile"><b>382 <small>a year</small></b><span>EMT's best delivery year; 2030 would need about 480</span></div>
</div>""",
        notes=[
            "Madrid asked whether its buses can be fully zero-emission by 2030. Technically yes. Credibly, 2032.",
            "The batteries are not the problem. The depots' electrical connections are.",
            "Three numbers explain it; we take them in turn.",
        ],
    ),
    dict(
        time="0:35-1:25",
        kicker="1 · Lines",
        cls="",
        body=f"""
<h2>Battery range is not the limit</h2>
<div class="cols">
  <div>{img("day.png", out_w=560, **MAP)}<p class="cap">Wednesday 18 November 2026, 08:30. Each dot is one bus on its timetabled duty.</p></div>
  <div class="stack">
    <div class="stat"><b>234</b><span>lines, 339,000 km and 2,000 buses at peak, rebuilt from EMT's timetable</span></div>
    <div class="stat"><b>228</b><span>lines run all day on one overnight depot charge</span></div>
    <div class="stat"><b>2,005 <small>of 2,098</small></b><span>electric bus duties finish the day with battery left (2030 plan)</span></div>
    <div class="stat warn"><b>93</b><span>duties run short: 1.6% of the day's energy, on about 30 lines. A top-up or a vehicle swap, not a barrier.</span></div>
  </div>
</div>""",
        notes=[
            "We rebuilt one real day from EMT's timetable: 234 lines, 339,000 km, 2,000 buses at peak.",
            "228 of 234 lines run the whole day on one overnight charge with the brief's buses.",
            "Averages can hide long days, so we followed every bus: 2,106 duties. In the 2030 plan 2,005 of 2,098 electric duties finish with battery left. 93 run short, 1.6% of the day's energy.",
            "That is a scheduling fix on about 30 lines. It does not block the plan.",
            "If asked: the six lines over range are labelled Opportunity on a 360 kW terminal charger, our assumption, not a brief value.",
        ],
    ),
    dict(
        time="1:25-2:35",
        kicker="2 · Depots · live demo",
        cls="",
        body=f"""
<h2>Depot power is the limit</h2>
<div class="cols c46">
  <div>
    <p class="sub">All five depots, a full electric fleet</p>
    {hbar("All buses at once", unmanaged, 200, "c2", f"<b>{unmanaged:.0f} MW</b>")}
    {hbar("Managed overnight", managed, 200, "c1", f"<b>{managed:.0f} MW</b>")}
    {hbar("Contracted today", contracted, 200, "c0", f"<b>{contracted:.0f} MW</b>")}
    <p class="note">Spreading the same energy across the night removes {unmanaged - managed:.0f} MW of demand. It is a software decision.</p>
  </div>
  <div>
    <table class="t">
      <thead><tr><th>Depot</th><th class="n">Managed need (MW)</th><th class="n">Connection (MW)</th><th class="n">Need / connection</th><th>Status</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
    <p class="note">Fuencarral stays Critical under all seven connection hypotheses and in all 1,000 random draws.</p>
  </div>
</div>""",
        notes=[
            "Switch to the live page: night, S1, 2030. Toggle All at once, then Managed.",
            "If 2,000 buses plug in when they come home, the five depots draw 200 MW. EMT has about 31 MW contracted today.",
            "Spread the same energy across the night and the need falls to 71 MW.",
            "That makes Carabanchel and La Elipa ready. It is not enough for the other three: Entrevías needs five times its connection.",
            "If asked: the connection is contracted power from EMT's February 2025 electricity tender, a billing limit, not cable capacity. La Elipa's 20 MW is planned, not in service.",
        ],
    ),
    dict(
        time="2:35-3:30",
        kicker="3 · City",
        cls="",
        body=f"""
<h2>Why 2032 and not 2030</h2>
<div class="cols c64">
  <div><p class="sub">Electric buses to buy each year for 100% by 2030</p>{chart4}</div>
  <div class="stack">
    <table class="t"><thead><tr><th>Deliveries a year from 2028</th><th class="n">Last CNG bus leaves</th></tr></thead>
      <tbody><tr><td><b>382</b> (best year)</td><td class="n"><b>2032</b></td></tr><tr><td>300</td><td class="n">2033</td></tr><tr><td>250</td><td class="n">2034</td></tr></tbody></table>
    <table class="t"><thead><tr><th>City</th><th class="n">Zero-emission share</th><th class="n">Target year</th></tr></thead><tbody>{peers}</tbody></table>
    <p class="note">Berlin's 2030 legal target slipped to 2035. Berlin and Paris now have clean-fleet goals, not zero-tailpipe ones.</p>
  </div>
</div>""",
        notes=[
            "Depot power lets only about 160 buses a year convert in 2026 and 2027. So 2030 needs about 480 a year for three years running.",
            "EMT's best year ever was 382. Its recent pace is 77.",
            "At 382 a year from 2028 the last gas bus leaves in 2032. At 300 a year it is 2033.",
            "No peer city with a zero-emission target aims before 2035. Berlin's 2030 target slipped to 2035.",
            "If asked: Madrid's own stated target is 2030 (2024 statements; a 2023 statement said 2033).",
        ],
    ),
    dict(
        time="3:30-4:20",
        kicker="Cost and assumptions",
        cls="",
        body=f"""
<h2>What it costs, and what could change our mind</h2>
<div class="cols">
  <div>
    <p class="sub">Capex 2026-2035</p>
    {cost_bars}
    <p class="sub" style="margin-top:26px">Where the S1 money goes</p>
    <div class="split">{split}</div>
    <div class="leg">{split_leg}</div>
    <p class="note">Buses are 89% of the bill. Making every depot ready costs about 73 M€. The cheap part is the part on the critical path.</p>
  </div>
  <div>
    <p class="sub">The 2032 date depends on</p>
    <ol class="dep">
      <li><b>Grid works at Fuencarral and Entrevías by 2028.</b> We found no published plan. A year's slip pushes most purchases into 2029-2030.</li>
      <li><b>382 electric buses a year.</b> EMT has done it once, mostly with gas buses. At 300 a year the date is 2033.</li>
      <li><b>A fix for 93 short duties.</b> Top-ups or vehicle swaps, not yet priced.</li>
    </ol>
    <div class="range"><span>Price of acceleration, per extra tonne of CO2</span><b>about 0 € to 1,275 €</b><span>for bus lives of 12 to 18 years. We report the range, not one number.</span></div>
  </div>
</div>""",
        notes=[
            "Accelerating costs 349 M€ more over ten years and avoids 489 kt more CO2.",
            "Buses are 89% of the bill. Making every depot ready is 69 M€ of works and under 4 M€ of grid reinforcement at our reference price.",
            "Three assumptions carry the date: grid works by 2028, 382 electric buses a year, and the top-ups for short duties.",
            "We do not quote a single price per tonne. It runs from about zero to 1,275 € depending on bus life.",
            "If asked: 134 M€ of depot works EMT has already committed is outside both totals. The x365 rule overstates absolute km and CO2 by about a fifth; the scenario comparison is unaffected.",
        ],
    ),
    dict(
        time="4:20-5:00",
        kicker="The roadmap",
        cls="",
        body="""
<h2>What EMT does on Monday</h2>
<div class="tl">
  <div class="ev now"><b>Now</b><span>Request grid reinforcement at Fuencarral and Entrevías. <em>This sets the date.</em></span></div>
  <div class="ev"><b>2027</b><span>Tender about 380 electric buses a year for 2028 onward. Sanchinarro's 8 MW in service; request the rest of the 12.7 MW it needs.</span></div>
  <div class="ev"><b>2028</b><span>Reinforced connections at Fuencarral and Entrevías. Deliveries rise to about 380 a year.</span></div>
  <div class="ev"><b>Mid-2029</b><span>La Elipa reopens as an all-electric depot with 20 MW.</span></div>
  <div class="ev end"><b>2032</b><span>The last CNG bus leaves service.</span></div>
</div>
<div class="three">
  <div><b>Kilowatts before buses</b><span>Helsinki reports grid lead times of six months to five years.</span></div>
  <div><b>Managed charging from the first bus</b><span>Carabanchel can start today.</span></div>
  <div><b>One depot at a time</b><span>As Brussels does, so each site is finished before the next starts.</span></div>
</div>""",
        notes=[
            "Order the kilowatts before the buses. Helsinki reports grid lead times of six months to five years.",
            "Install managed charging at every depot from the first electric bus. Carabanchel can start today.",
            "Convert depot by depot, as Brussels does.",
            "2032, three conditions, and one request to the grid operator this year.",
        ],
    ),
    dict(
        time="backup",
        kicker="Backup · if the live page is slow",
        cls="",
        body=f"""
<h2>Half past midnight, 2030: all at once, then managed</h2>
<div class="cols">
  <div>{img("night_unmanaged.png", out_w=560, **MAP)}<p class="cap">All at once: every depot draws more than its connection.</p></div>
  <div>{img("night_managed.png", out_w=560, **MAP)}<p class="cap">Managed: Carabanchel and La Elipa stay inside their connection.</p></div>
</div>""",
        notes=["Use only if the live demo on slide 3 fails."],
    ),
]

sections = ""
for i, s in enumerate(slides, 1):
    notes = "".join(f"<li>{n}</li>" for n in s["notes"])
    sections += (
        f'<section class="slide {s["cls"]}" data-n="{i}"><div class="kick">{s["kicker"]}</div>{s["body"]}'
        f"<footer><span>EMT Madrid · every line, every depot, every kilowatt</span><span>{s['time']} · {i} / {len(slides)}</span></footer>"
        f'<aside class="notes"><b>Say</b><ul>{notes}</ul></aside></section>'
    )

CSS = """
:root{--bg:#0b1420;--panel:#131f2e;--line:#26364a;--ink:#eef3f8;--soft:#a5b4c5;--mute:#7d8da0;
 --c1:#3987e5;--c2:#d95926;--c0:#8b98a8;--good:#0ca30c;--crit:#d03b3b;--warn:#fab219}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:#05090f;color:var(--ink);color-scheme:dark;
 font-family:"Segoe UI",system-ui,-apple-system,sans-serif;overflow:hidden}
#stage{position:absolute;left:50%;top:50%;width:1280px;height:720px;transform-origin:0 0}
.slide{position:absolute;inset:0;background:var(--bg);padding:44px 60px 54px;display:none;flex-direction:column}
.slide.on{display:flex}
h1,h2,.kick,.tile b,.stat b,.ev b{font-family:"Bahnschrift","Segoe UI",system-ui,sans-serif;font-stretch:condensed}
.kick{font-size:15px;letter-spacing:.14em;text-transform:uppercase;color:var(--mute);margin-bottom:10px}
h1{font-size:66px;line-height:1.04;margin:54px 0 20px;font-weight:700;text-wrap:balance}
h1 em{font-style:normal;color:var(--c1)}
h2{font-size:44px;line-height:1.08;margin:0 0 22px;font-weight:700}
.lede{font-size:24px;color:var(--soft);max-width:900px;margin:0 0 auto}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:28px}
.tile,.stat,.range,.three>div{background:var(--panel);border:1px solid var(--line);border-radius:10px}
.tile{padding:20px 22px}.tile b{display:block;font-size:46px;line-height:1.05}
.tile small,.stat small{font-size:.5em;color:var(--soft);font-weight:400}
.tile span{display:block;margin-top:8px;font-size:17px;color:var(--soft);line-height:1.35}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:38px;flex:1;min-height:0}
.cols.c46{grid-template-columns:.9fr 1.1fr}.cols.c64{grid-template-columns:620px 1fr}
.cols>div{min-width:0}.cols{align-items:center;padding-bottom:26px}
.shot{border-radius:10px;border:1px solid var(--line);background-repeat:no-repeat}
.cap,.note{font-size:15px;color:var(--soft);margin:10px 0 0;line-height:1.4}
.sub{font-size:16px;color:var(--soft);margin:0 0 12px;letter-spacing:.02em}
.stack{display:flex;flex-direction:column;gap:12px}
.stat{padding:13px 18px;display:grid;grid-template-columns:150px 1fr;gap:14px;align-items:center}
.stat b{font-size:38px;line-height:1}.stat span{font-size:17px;color:var(--soft);line-height:1.35}
.stat.warn{border-color:#6b4a22}.stat.warn b{color:var(--warn)}
.hb{display:grid;grid-template-columns:170px 1fr;gap:6px 12px;align-items:center;margin-bottom:20px}
.hb-l{font-size:19px}.hb-t{height:40px;border-radius:0 4px 4px 0;background:transparent}
.hb-f{height:100%;border-radius:0 4px 4px 0;min-width:3px}
.hb-v{grid-column:2;font-size:17px;color:var(--soft)}.hb-v b{color:var(--ink);font-size:20px}
.c1{background:var(--c1)}.c2{background:var(--c2)}.c0{background:var(--c0)}
table.t{border-collapse:collapse;width:100%;font-size:19px}
.t th{font-weight:600;color:var(--soft);font-size:14px;text-align:left;padding:6px 8px;border-bottom:1px solid var(--soft);vertical-align:bottom}
.t td{padding:11px 8px;border-bottom:1px solid var(--line)}
.t .n{text-align:right;font-variant-numeric:tabular-nums}.t small{color:var(--mute);font-size:12px}
.chip{display:inline-block;white-space:nowrap;padding:2px 10px;border-radius:99px;font-size:14px;font-weight:600;color:#fff}
.chip.ready{background:#0a7d0a}.chip.critical{background:var(--crit)}.chip.upgrade{background:#9a6a00}
svg .grid{stroke:var(--line);stroke-width:1}svg .tick{fill:var(--mute);font-size:13px}
svg .bar{fill:var(--c1)}svg .bar.over{fill:var(--c2)}
svg .val{fill:var(--ink);font-size:17px;font-weight:600}
svg .ref{stroke:var(--ink);stroke-width:2;stroke-dasharray:7 5}svg .ref2{stroke:var(--mute);stroke-width:1.5;stroke-dasharray:3 4}
svg .reflab{fill:var(--ink);font-size:14px}
.split{display:flex;gap:2px;height:26px}.seg{border-radius:3px}
.s0{background:var(--c1)}.s1{background:var(--c2)}.s2{background:#199e70}.s3{background:#c98500}
.leg{display:flex;flex-wrap:wrap;gap:6px 18px;margin-top:10px;font-size:15px;color:var(--soft)}
.leg i{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:6px}
.dep{margin:0 0 18px;padding-left:24px;font-size:18px;line-height:1.4;color:var(--soft)}
.dep li{margin-bottom:11px}.dep b{color:var(--ink)}
.range{padding:14px 18px}.range span{display:block;font-size:15px;color:var(--soft)}
.range b{display:block;font-size:30px;margin:3px 0;font-family:"Bahnschrift","Segoe UI",sans-serif}
.tl{display:grid;grid-template-columns:repeat(5,1fr);gap:0;margin:auto 0 40px;border-top:3px solid var(--line)}
.ev{padding:16px 16px 0 0;position:relative}
.ev:before{content:"";position:absolute;top:-9px;left:0;width:15px;height:15px;border-radius:50%;background:var(--c0)}
.ev.now:before{background:var(--c2)}.ev.end:before{background:var(--good)}
.ev b{display:block;font-size:34px;margin-bottom:8px}.ev span{font-size:18px;color:var(--soft);line-height:1.4;display:block}
.ev em{font-style:normal;color:var(--ink);font-weight:600}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:auto}
.three>div{padding:18px 20px}.three b{display:block;font-size:22px;margin-bottom:6px}.three span{font-size:17px;color:var(--soft);line-height:1.4}
footer{position:absolute;left:60px;right:60px;bottom:18px;display:flex;justify-content:space-between;font-size:13px;color:var(--mute)}
.notes{display:none;position:absolute;left:0;right:0;bottom:0;background:rgba(5,9,15,.96);border-top:2px solid var(--c1);
 padding:14px 60px 16px;font-size:16px;line-height:1.4;max-height:46%;overflow:auto}
.notes ul{margin:4px 0 0;padding-left:20px}.notes li{margin-bottom:3px}
body.shownotes .notes{display:block}
#help{position:fixed;right:12px;top:8px;font-size:12px;color:#5d6b7c}
@media print{
 @page{size:1280px 720px;margin:0}
 html,body{overflow:visible;height:auto;background:var(--bg)}
 #stage{position:static;transform:none!important;width:auto;height:auto}
 .slide{display:flex!important;position:relative;width:1280px;height:720px;break-after:page;
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
 .notes,#help{display:none!important}
}
"""

JS = """
const S=[...document.querySelectorAll('.slide')],stage=document.getElementById('stage');let i=0;
function fit(){const k=Math.min(innerWidth/1280,innerHeight/720);stage.style.transform='scale('+k+') translate(-50%,-50%)';}
function go(n){i=Math.max(0,Math.min(S.length-1,n));S.forEach((s,j)=>s.classList.toggle('on',j===i));
 try{history.replaceState(null,'','#'+(i+1));}catch(e){}}
addEventListener('resize',fit);
addEventListener('keydown',e=>{
 if(['ArrowRight','PageDown',' ','Enter'].includes(e.key)){e.preventDefault();go(i+1);}
 else if(['ArrowLeft','PageUp','Backspace'].includes(e.key)){e.preventDefault();go(i-1);}
 else if(e.key==='Home')go(0);else if(e.key==='End')go(S.length-1);
 else if(e.key==='n'||e.key==='N')document.body.classList.toggle('shownotes');});
stage.addEventListener('click',e=>{if(e.target.closest('.notes'))return;go(i+(e.clientX<innerWidth/3?-1:1));});
fit();go((parseInt(location.hash.slice(1))||1)-1);
if(new URLSearchParams(location.search).has('notes'))document.body.classList.add('shownotes');
"""

doc = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width, initial-scale=1">'
    f"<title>Madrid bus transition: pitch</title><style>{CSS}</style></head><body>"
    f'<div id="stage">{sections}</div>'
    '<div id="help">← → move · N speaker notes</div>'
    f"<script>{JS}</script></body></html>"
)
out = HERE / "pitch_deck.html"
out.write_text(doc, encoding="utf-8")
print(
    f"{len(slides)} slides, {len(checks)} number checks passed, {out.stat().st_size / 1e6:.2f} MB -> {out}"
)
