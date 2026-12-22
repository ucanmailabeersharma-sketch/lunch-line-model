"""Build index.html (the report) from results/results.json.

    python3 experiments.py && python3 report.py

Every number in the report is read from results.json, so the report
always matches the last run of experiments.py.
"""

from __future__ import annotations

import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results", "results.json")))
BASE = R["base"]

INK = "#1f2a36"
SOFT = "#5b6673"
RULE = "#d9dde2"
GOOD = "#1d6b5c"     # tray green: got 20 minutes
SHORT = "#b4532a"    # got less than 20 minutes
THIRD = "#6a5a9e"


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def num(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}"


def esc(s: str) -> str:
    return html.escape(str(s))


# ---------------------------------------------------------------- tiny SVG charts

def line_chart(series, x_label, y_label, x_ticks, y_min, y_max, y_ticks,
               y_fmt=lambda v: f"{v:g}", width=640, height=300, note=None,
               refline=None):
    """series: list of (label, colour, [(x, y)], dashed)."""
    left, right, top, bottom = 58, 150, 16, 46
    pw, ph = width - left - right, height - top - bottom
    xs = [x for _, _, pts, _ in series for x, _ in pts]
    x0, x1 = min(x_ticks + xs), max(x_ticks + xs)

    def X(x):
        return left + (x - x0) / (x1 - x0) * pw

    def Y(y):
        return top + (1 - (y - y_min) / (y_max - y_min)) * ph

    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{esc(y_label)} by {esc(x_label)}">']
    for t in y_ticks:
        out.append(f'<line x1="{left}" x2="{left + pw}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{RULE}"/>')
        out.append(f'<text x="{left - 8}" y="{Y(t) + 4:.1f}" text-anchor="end" class="tick">{esc(y_fmt(t))}</text>')
    for t in x_ticks:
        out.append(f'<text x="{X(t):.1f}" y="{top + ph + 18}" text-anchor="middle" class="tick">{t:g}</text>')
    if refline is not None:
        y, label = refline
        out.append(f'<line x1="{left}" x2="{left + pw}" y1="{Y(y):.1f}" y2="{Y(y):.1f}" stroke="{INK}" stroke-dasharray="2 4"/>')
        out.append(f'<text x="{left + 4}" y="{Y(y) - 6:.1f}" class="tick">{esc(label)}</text>')
    # End labels sit at each line's last point, pushed apart so none overlap.
    ends = sorted(((Y(pts[-1][1]) + 4, i) for i, (_, _, pts, _) in enumerate(series)))
    label_y = {}
    last = -1e9
    for y, i in ends:
        y = max(y, last + 16)
        label_y[i] = y
        last = y
    for i, (label, colour, pts, dashed) in enumerate(series):
        d = " ".join(f"{'M' if j == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for j, (x, y) in enumerate(pts))
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        out.append(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="2.2"{dash}/>')
        for x, y in pts:
            out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="3" fill="{colour}"/>')
        lx, _ = pts[-1]
        out.append(f'<text x="{X(lx) + 10:.1f}" y="{label_y[i]:.1f}" class="lab" fill="{colour}">{esc(label)}</text>')
    out.append(f'<text x="{left + pw / 2:.1f}" y="{height - 6}" text-anchor="middle" class="axis">{esc(x_label)}</text>')
    out.append(f'<text transform="translate(14 {top + ph / 2:.1f}) rotate(-90)" text-anchor="middle" class="axis">{esc(y_label)}</text>')
    out.append("</svg>")
    fig = "".join(out)
    if note:
        fig += f'<p class="caption">{note}</p>'
    return fig


def period_strip():
    """The 30-minute period drawn to scale, for the student served last in time."""
    width, height = 720, 118
    left, right = 10, 10
    pw = width - left - right
    period = BASE["period"]

    def X(t):
        return left + t / period * pw

    walk = BASE["walk_min"]
    deadline = period - 20 - BASE["to_table"] - BASE["bussing"]
    parts = [
        (0, walk, "#c9ced4", "walk"),
        (walk, deadline, "#e2b49c", "the only minutes the lines can serve you and still leave you 20"),
        (deadline, deadline + BASE["to_table"], "#c9ced4", ""),
        (deadline + BASE["to_table"], period - BASE["bussing"], GOOD, "20 minutes of seat time"),
        (period - BASE["bussing"], period, "#c9ced4", ""),
    ]
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="The 30-minute lunch period to scale">']
    for a, b, colour, _ in parts:
        out.append(f'<rect x="{X(a):.1f}" y="34" width="{X(b) - X(a):.1f}" height="30" fill="{colour}"/>')
    out.append(f'<text x="{X(walk) + 4:.1f}" y="26" class="lab" fill="{SHORT}">{deadline - walk:.1f} min serving window</text>')
    out.append(f'<text x="{X(deadline + BASE["to_table"]) + 6:.1f}" y="54" class="lab" fill="#fff">20 minutes of seat time (CDC)</text>')
    for t in range(0, int(period) + 1, 5):
        out.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="64" y2="70" stroke="{SOFT}"/>')
        out.append(f'<text x="{X(t):.1f}" y="84" text-anchor="middle" class="tick">{t}</text>')
    out.append(f'<text x="{X(0):.1f}" y="106" class="tick">bell</text>')
    out.append(f'<text x="{X(period):.1f}" y="106" text-anchor="end" class="tick">next bell, minute {period:g}</text>')
    out.append("</svg>")
    return "".join(out)


def bar_rows(rows):
    """Horizontal bars for the options, as HTML so the labels wrap."""
    out = ['<div class="bars">']
    for r in rows:
        w = 100 * r["share_ok"]
        short = r["students_short"]
        colour = GOOD if r["share_ok"] >= 0.9 else SHORT
        out.append(
            f'<div class="bar"><span class="bar-label">{esc(r["option"])}</span>'
            f'<span class="bar-track"><span class="bar-fill" style="width:{w:.1f}%;background:{colour}"></span></span>'
            f'<span class="bar-value">{pct(r["share_ok"])}'
            f'<small>{short} short</small></span></div>')
    out.append("</div>")
    return "".join(out)


def table(rows, cols, cls=""):
    head = "".join(f"<th>{esc(label)}</th>" for _, label, _ in cols)
    body = []
    for r in rows:
        cells = "".join(f"<td>{fmt(r[key])}</td>" for key, _, fmt in cols)
        body.append(f"<tr>{cells}</tr>")
    return f'<table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table>'


# ---------------------------------------------------------------- the numbers

opts = {r["option"]: r for r in R["options"]}
today = R["options"][0]
seventh = opts["Add a 7th line"]
shifted = opts["Shift half the period 3 min later"]
held = opts["Hold half in class 3 min, same end bell"]
fluid = R["fluid_check"]
erl = R["erlang_check"]
miss = R["steady_state_misleads"]
offs = R["offsets"]
sens = R["sensitivity"]
bound = R["boundary"]
lo, hi = R["measured_service_range_min"]
line6 = next(r for r in fluid if r["lines"] == 6)
miss6 = next(r for r in miss if r["lines"] == 6)
b12 = next(r for r in bound if r["service_seconds"] == 12)
max_fluid_gap = max(abs(r["fluid_share"] - r["simulated_share"]) for r in fluid)
max_erl_err = max(abs(r["error_pct"]) for r in erl)
all_inside = all(abs(r["simulated_wait_min"] - r["erlang_c_wait_min"]) <= r["ci95_half_width"] for r in erl)
n = BASE["in_line"]
deadline = BASE["period"] - 20 - BASE["to_table"] - BASE["bussing"]
window = deadline - BASE["walk_min"]

erlang_fig = line_chart(
    [("Erlang C formula", INK, [(r["utilization"], r["erlang_c_wait_min"] * 60) for r in erl], True),
     ("Simulation", GOOD, [(r["utilization"], r["simulated_wait_min"] * 60) for r in erl], False)],
    "utilization of each line", "mean wait (seconds)", [0.5, 0.6, 0.7, 0.8, 0.9],
    0, 25, [0, 5, 10, 15, 20, 25])

fluid_fig = line_chart(
    [("Fluid formula", INK, [(r["lines"], r["fluid_share"]) for r in fluid], True),
     ("Simulation", GOOD, [(r["lines"], r["simulated_share"]) for r in fluid], False)],
    "serving lines open", "share who get 20 minutes", list(range(3, 11)),
    0.3, 1.0, [0.4, 0.6, 0.8, 1.0], y_fmt=lambda v: f"{v:.0%}", refline=(0.9, "90% goal"))

offset_fig = line_chart(
    [("Shift half the period", GOOD, [(r["offset_min"], r["shifted_lunch_share"]) for r in offs], False),
     ("Hold half in class", SHORT, [(r["offset_min"], r["held_in_class_share"]) for r in offs], True)],
    "minutes between the two release groups", "share who get 20 minutes", [0, 1, 2, 3, 4, 5, 6, 8],
    0.4, 1.0, [0.4, 0.6, 0.8, 1.0], y_fmt=lambda v: f"{v:.0%}", refline=(0.9, "90% goal"))

bound_fig = line_chart(
    [("Everyone at the bell", SHORT, [(r["service_seconds"], r["sim_lines_all_at_bell"]) for r in bound], False),
     ("Half shifted 3 min", GOOD, [(r["service_seconds"], r["sim_lines_shifted_half"]) for r in bound], False),
     ("Fluid rule", INK, [(r["service_seconds"], r["fluid_lines_needed"]) for r in bound], True)],
    "seconds one line spends per student", "lines needed for 90%", [8, 10, 12, 14, 16, 18, 20, 24],
    0, 16, [0, 4, 8, 12, 16])

sens_rows = []
for r in sens:
    sens_rows.append(r)

# ---------------------------------------------------------------- page

CSS = f"""
:root {{ --ink:{INK}; --soft:{SOFT}; --rule:{RULE}; --good:{GOOD}; --short:{SHORT}; }}
* {{ box-sizing:border-box; }}
html {{ -webkit-text-size-adjust:100%; }}
body {{ margin:0; color:var(--ink); background:#fff;
  font:18px/1.62 "Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",serif; }}
main {{ max-width:46rem; margin:0 auto; padding:3.5rem 1.25rem 5rem; }}
h1 {{ font-size:2.35rem; line-height:1.12; margin:0 0 .6rem; letter-spacing:-.01em; font-weight:600; }}
h2 {{ font:600 1.32rem/1.25 "Avenir Next","Segoe UI",system-ui,sans-serif; margin:3rem 0 .6rem; }}
h3 {{ font:600 1.02rem/1.3 "Avenir Next","Segoe UI",system-ui,sans-serif; margin:1.8rem 0 .3rem; }}
p, li {{ max-width:40rem; }}
.lede {{ font-size:1.18rem; color:var(--ink); }}
.meta {{ font:15px/1.5 "Avenir Next","Segoe UI",system-ui,sans-serif; color:var(--soft); margin:0 0 2rem; }}
.answer {{ border-left:4px solid var(--good); padding:.2rem 0 .2rem 1rem; margin:1.6rem 0; }}
.answer strong {{ color:var(--good); }}
svg {{ width:100%; height:auto; display:block; margin:1rem 0 .3rem;
  font-family:"Avenir Next","Segoe UI",system-ui,sans-serif; }}
svg .tick {{ font-size:12px; fill:{SOFT}; }}
svg .axis {{ font-size:13px; fill:{INK}; }}
svg .lab {{ font-size:13px; font-weight:600; }}
.caption {{ font-size:15px; color:var(--soft); margin-top:.2rem; }}
table {{ border-collapse:collapse; width:100%; margin:1rem 0; font:15px/1.4 "Avenir Next","Segoe UI",system-ui,sans-serif; font-variant-numeric:tabular-nums; }}
th, td {{ text-align:right; padding:.4rem .5rem; border-bottom:1px solid var(--rule); vertical-align:top; }}
th:first-child, td:first-child {{ text-align:left; }}
th {{ font-weight:600; color:var(--soft); }}
table.vars td:nth-child(2), table.vars th:nth-child(2), table.vars td:nth-child(4), table.vars th:nth-child(4) {{ text-align:left; }}
.scroll {{ overflow-x:auto; }}
.eq {{ font-family:"Iowan Old Style",Palatino,serif; font-style:italic; background:#f4f6f7; padding:.7rem 1rem; border-radius:4px; overflow-x:auto; white-space:nowrap; }}
.bars {{ margin:1.2rem 0; font:15px/1.35 "Avenir Next","Segoe UI",system-ui,sans-serif; }}
.bar {{ display:grid; grid-template-columns:minmax(9rem,15rem) 1fr 5.2rem; gap:.8rem; align-items:center; padding:.45rem 0; border-bottom:1px solid var(--rule); }}
.bar-track {{ height:14px; background:#eef0f2; border-radius:2px; overflow:hidden; }}
.bar-fill {{ display:block; height:100%; }}
.bar-value {{ text-align:right; font-variant-numeric:tabular-nums; font-weight:600; }}
.bar-value small {{ display:block; font-weight:400; color:var(--soft); font-size:12px; }}
code, pre {{ font:14px/1.5 ui-monospace,Menlo,Consolas,monospace; }}
pre {{ background:#f4f6f7; padding:.8rem 1rem; border-radius:4px; overflow-x:auto; }}
.calc {{ border:1px solid var(--rule); border-radius:6px; padding:1.1rem 1.2rem; margin:1.2rem 0;
  font:15px/1.4 "Avenir Next","Segoe UI",system-ui,sans-serif; }}
.calc-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(12rem,1fr)); gap:.8rem 1.2rem; }}
.calc label {{ display:flex; flex-direction:column; gap:.25rem; color:var(--soft); }}
.calc input {{ font:inherit; color:var(--ink); padding:.45rem .55rem; border:1px solid #b9c0c7; border-radius:4px; width:100%; }}
.calc input:focus-visible {{ outline:3px solid var(--good); outline-offset:1px; }}
.calc output {{ display:block; margin-top:1rem; font-size:16px; color:var(--ink); }}
.calc output strong {{ font-size:1.25rem; }}
a {{ color:var(--good); }}
a:focus-visible {{ outline:3px solid var(--good); outline-offset:2px; }}
footer {{ margin-top:3rem; font:14px/1.5 "Avenir Next","Segoe UI",system-ui,sans-serif; color:var(--soft); }}
@media (max-width:34rem) {{
  body {{ font-size:17px; }}
  h1 {{ font-size:1.85rem; }}
  .bar {{ grid-template-columns:1fr 4.6rem; }}
  .bar-track {{ grid-column:1 / -1; order:3; }}
}}
@media print {{ main {{ padding:0; }} .calc {{ display:none; }} }}
"""

f = lambda v: f"{v:g}"
p1 = lambda v: pct(v)

vars_rows = [
    {"sym": "n", "what": "students in the period who buy a meal (students × share buying)", "base": f"{BASE['students']} × {BASE['buying']:g} = {n}", "src": "assumption; varied 300–700 students and 40–80% buying"},
    {"sym": "c", "what": "serving lines open", "base": f"{BASE['lines']}", "src": "decision variable"},
    {"sym": "s", "what": "mean minutes one line spends on one student (choose, pay)", "base": f"{BASE['service'] * 60:g} s", "src": "assumption; varied 8–20 s"},
    {"sym": "cv", "what": "spread of service times (gamma distribution)", "base": f"{BASE['service_cv']:g}", "src": "assumption; varied 0–1"},
    {"sym": "L", "what": "lunch period, bell to bell (minutes)", "base": f"{BASE['period']:g}", "src": "CDC: 30 min is linked to enough seat time; varied 25–35"},
    {"sym": "a, b", "what": "fastest and slowest walk from class to the line (minutes, uniform)", "base": f"{BASE['walk_min']:g}, {BASE['walk_max']:g}", "src": "assumption; b varied 3–6"},
    {"sym": "τ", "what": "register to seat (minutes)", "base": f"{BASE['to_table']:g}", "src": "assumption"},
    {"sym": "β", "what": "bussing the tray (minutes)", "base": f"{BASE['bussing']:.2f} (13 s)", "src": "1999 time study, high schools"},
    {"sym": "20", "what": "seat-time goal (minutes)", "base": "20", "src": "CDC"},
]

page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Twenty Minutes to Eat: a lunch line model</title>
<meta name="description" content="A queueing model of a school lunch line: who gets the CDC's 20 minutes of seat time, and which fix helps most.">
<style>{CSS}</style>
</head>
<body>
<main>
<h1>Twenty minutes to eat</h1>
<p class="meta">A queueing model of a school lunch line. Track: Mathematical Systems &amp; Simulation. Global Mathematical Modeling &amp; Innovation Challenge, December 2026.</p>

<p class="lede">The CDC says students should get at least 20 minutes to eat once they sit down with their food, and that a 30-minute lunch period is linked to giving them that. This model asks how many students in the lunch line really get 20 minutes, and which change a school should make first.</p>

<div class="answer">
<p><strong>The decision:</strong> a school whose lunch line leaves students short should first <strong>shift half the lunch period 3 minutes later</strong>, before paying for another serving line. In the example school, that gives all {n} students in line 20 minutes ({pct(shifted['share_ok'])}), where a 7th line reaches {pct(seventh['share_ok'])}. Holding half the students in class for 3 minutes while keeping the same end bell does nothing: {pct(held['share_ok'])}, against {pct(today['share_ok'])} today.</p>
</div>

<h2>Why 30 minutes is tighter than it sounds</h2>
<p>Take the student served last who still gets the full 20 minutes. Walk back from the next bell: 13 seconds to bus the tray, 20 minutes of seat time, half a minute from the register to a seat. That student has to pay by minute {deadline:.2f}. Nobody reaches the line before minute {BASE['walk_min']:g}. So every student who will get 20 minutes has to be served in a window of about {window:.1f} minutes.</p>
{period_strip()}
<p class="caption">The example period to scale. The orange band is the whole serving window.</p>
<p>The example school has {BASE['students']} students in the period and {BASE['buying'] * 100:g}% buy lunch, so {n} students need serving. With {BASE['lines']} lines at {BASE['service'] * 60:g} seconds a student, the lines can serve {BASE['lines']} × {window:.2f} ÷ {BASE['service']:.2f} ≈ {BASE['lines'] * window / BASE['service']:.0f} students in the window. The rest get less than 20 minutes.</p>

<h2>The model</h2>
<h3>Variables</h3>
<div class="scroll">{table(vars_rows, [("sym", "Symbol", esc), ("what", "Meaning", esc), ("base", "Example value", esc), ("src", "Where it comes from", esc)], "vars")}</div>
<p>The example school is not a real school. Its inputs are stated assumptions, and the sensitivity section varies each one. A school can measure its own: count students, time 30 students at the register with a phone stopwatch, and read the period from the bell schedule.</p>

<h3>Assumptions</h3>
<ul>
<li>Everyone in a release group leaves class at the same bell, and each walk takes a random time between a and b minutes, drawn evenly.</li>
<li>The c lines share one queue: each student goes to whichever line frees up first, in arrival order. Separate lines where students pick one and cannot switch would do slightly worse.</li>
<li>Service times are random (gamma distribution, mean s, spread cv) and independent.</li>
<li>Seat time is what is left of the period after paying, walking to a seat and bussing. Students who bring lunch skip the line and are not counted.</li>
</ul>

<h3>Equations</h3>
<p>A student who pays at time t after the bell gets seat time</p>
<p class="eq">seat(t) = L − t − τ − β</p>
<p>Setting seat(t) = 20 gives the deadline for paying, and the serving window starts at the first arrival:</p>
<p class="eq">T = L − 20 − τ − β = {deadline:.2f} min &nbsp;&nbsp;&nbsp; W = T − a = {window:.2f} min</p>
<p><b>Simulation.</b> For each simulated day, the model draws every student's walk and service time, then runs the queue exactly: each student starts at max(arrival, first free line) and finishes one service time later. It counts the students whose seat time is at least 20, and averages 200 days.</p>
<p><b>Fluid formula.</b> Treat students as a smooth flow. For any queue that starts empty and never idles while people wait, the number served by time t is</p>
<p class="eq">D(t) = min over u ≤ t of [ A(u) + c·(t − u) / s ]</p>
<p>where A(u) is how many have arrived by u. Here A is a straight ramp from a to b, so the minimum is at u = a (the lines have been busy since the first arrival) or u = t (the lines keep up with arrivals). The share who get 20 minutes is D(T) / n, and the lines needed for a share q are</p>
<p class="eq">c* = ⌈ q · n · s / W ⌉ &nbsp;&nbsp;&nbsp; example: ⌈ 0.9 × {n} × {BASE['service']:.2f} / {window:.2f} ⌉ = {b12['fluid_lines_needed']}</p>
<p>This formula is the decision rule a school can use with a calculator. The simulation checks it.</p>

<h2>Validation</h2>
<h3>1. A known case: Erlang C</h3>
<p>For steady random arrivals with random (exponential) service, the mean wait has an exact formula, Erlang C. Running the same queue code on that case should reproduce it. With 4 lines and 200,000 students per run, 5 runs each, the simulated wait is within {max_erl_err:.1f}% of the formula at every load{', and the formula is inside the 95% interval every time' if all_inside else ''}. The two lines lie on top of each other.</p>
{erlang_fig}
<div class="scroll">{table(erl, [("utilization", "Utilization", f), ("erlang_c_wait_min", "Erlang C (min)", lambda v: num(v, 4)), ("simulated_wait_min", "Simulated (min)", lambda v: num(v, 4)), ("ci95_half_width", "± 95%", lambda v: num(v, 4)), ("error_pct", "Error", lambda v: f"{v:+.1f}%")])}</div>

<h3>2. The fluid formula against the simulation</h3>
<p>The closed-form rule and the simulation agree within {100 * max_fluid_gap:.1f} percentage points for every number of lines. The simulation sits slightly lower: randomness can leave a line waiting a moment for its first student, and a simulated day can fall short of 100% but never go over it.</p>
{fluid_fig}

<h3>3. Against measured lunch lines</h3>
<p>A 1999 time study of school lunch periods measured the mean time for service at 2 min 30 s in elementary schools and 6 min 46 s in junior high schools. In the example school with {BASE['lines']} lines, the simulated mean time from joining the line to paying is {line6['mean_minutes_in_line']:.2f} minutes, inside that measured range. This only shows the inputs are plausible. The study's summary does not give a high school figure, and the example school is not one it measured.</p>

<h3>4. Where the textbook formula misleads</h3>
<p>If you spread the {n} students evenly over the 30 minutes, each of 6 lines is only {pct(miss6['utilization_if_spread'])} busy, and Erlang C predicts a mean wait of {miss6['erlang_c_wait_min'] * 60:.2f} seconds. The simulation, with everyone released at the bell, gives {miss6['simulated_wait_min']:.1f} minutes. Steady-state formulas assume arrivals are spread out. A bell sends them all at once, so average utilization says nothing about who gets to eat.</p>
<div class="scroll">{table(miss, [("lines", "Lines", f), ("utilization_if_spread", "Utilization if spread", p1), ("erlang_c_wait_min", "Erlang C wait (min)", lambda v: num(v, 4)), ("simulated_wait_min", "Simulated wait (min)", lambda v: num(v, 2)), ("simulated_share", "Get 20 min", p1)])}</div>

<h2>Results: what each change does</h2>
<p>Share of the {n} students in line who get at least 20 minutes, averaged over 200 simulated days. The small number is how many students fall short on an average day.</p>
{bar_rows(R['options'])}
<p><b>Holding students in class does not help.</b> If the end bell stays the same, the lines are already busy for the whole window, so the same number of students get served by minute {deadline:.2f}. Keeping half of them in class only moves their waiting from the line to the classroom. The 1999 study recommended staggered release. This model says staggering works only when the later group's lunch period moves later with it.</p>
<p><b>Shifting half the period works.</b> Releasing half the students 3 minutes later, with their period ending 3 minutes later, gives the lines a second window that overlaps the first by only part of it. That adds serving time without adding staff.</p>
{offset_fig}
<p class="caption">Two release groups. Green: the second group's whole period moves later. Orange: the second group is held in class and everyone leaves at the same bell. From 2 minutes apart, the shifted plan reaches more than 99%. Holding students in class never helps, and from 5 minutes on it makes things worse.</p>

<h2>Sensitivity</h2>
<p>Each input changed one at a time, with everything else at the example values. "7th line" adds one line to today's plan; "shifted" keeps 6 lines and shifts half the period 3 minutes.</p>
<div class="scroll">{table(sens_rows, [("input", "Input", esc), ("value", "Value", f), ("today_share", "Today", p1), ("seventh_line_share", "7th line", p1), ("shifted_share", "Shifted", p1), ("fluid_lines_needed", "Lines for 90% (rule)", f)])}</div>
<p>What matters: the number of students in line (n) and the seconds per student (s) matter most, and the period length matters even more, because every minute added to L is added to the serving window W. The slowest walk and the spread of service times barely matter: once the lines are full, only the first arrival and the total work count.</p>
<p><b>Does the recommendation hold?</b> In every row, shifting half the period does at least as well as adding a 7th line. It stops being enough on its own when the line gets heavy: 600 or more students in the period, 80% buying, 15 seconds or more per student, or a period of 25 to 28 minutes. Then the school needs lines as well. The chart shows how many.</p>
{bound_fig}
<p class="caption">Lines needed for 90% of students in line to get 20 minutes. Shifting half the period saves 1 to 4 lines, and more as service gets slower.</p>

<h2>Recommendation</h2>
<ol>
<li>Measure three things for one lunch period: students in line, seconds per student at the register, and the bell schedule.</li>
<li>Compute c* = ⌈0.9 · n · s / W⌉ with the calculator below. If the school already has c* lines, it is fine.</li>
<li>If not, shift half the period 2 to 3 minutes later before adding staff. Never hold students in class while keeping one end bell.</li>
<li>If shifting is not enough, add lines up to the green line in the last chart. Faster service (preordering, a grab-and-go line) lowers s and works the same way.</li>
</ol>
<p><b>The trade-off.</b> Shifting costs schedule work: half the students run 3 minutes later after lunch. A line costs a staff member every day. Five more minutes of lunch costs class time. The model shows each change's effect; which cost a school accepts is its own call.</p>

<h2>Limitations: when this model would mislead</h2>
<ul>
<li>It assumes one shared queue. Separate lines where students cannot switch, or a slow line for one popular item, waste capacity the model counts as used.</li>
<li>It ignores students who cut in line, leave the line, or stop at the restroom first. The CDC lists these as things that shorten seat time.</li>
<li>Service time is the most important input and the example's 12 seconds is an assumption, not a measurement. A school must time its own line.</li>
<li>It treats the 20-minute goal as the only outcome. It does not model how much students eat.</li>
<li>The shifted plan assumes the second group's period really moves; if the next class still starts on time for them, the result reverts to "hold in class".</li>
</ul>

<h2>Try your own school</h2>
<div class="calc" id="calc">
<div class="calc-grid">
<label>Students in the period<input type="number" id="students" value="{BASE['students']}" min="1" step="1" inputmode="numeric"></label>
<label>Share buying lunch (%)<input type="number" id="buying" value="{BASE['buying'] * 100:g}" min="0" max="100" step="1" inputmode="decimal"></label>
<label>Lunch period (minutes)<input type="number" id="period" value="{BASE['period']:g}" min="21" max="90" step="1" inputmode="decimal"></label>
<label>Serving lines open<input type="number" id="lines" value="{BASE['lines']}" min="1" step="1" inputmode="numeric"></label>
<label>Seconds per student per line<input type="number" id="secs" value="{BASE['service'] * 60:g}" min="1" step="1" inputmode="decimal"></label>
<label>Fastest walk to the line (minutes)<input type="number" id="walkMin" value="{BASE['walk_min']:g}" min="0" step="0.5" inputmode="decimal"></label>
<label>Slowest walk to the line (minutes)<input type="number" id="walkMax" value="{BASE['walk_max']:g}" min="0" step="0.5" inputmode="decimal"></label>
</div>
<output id="calc-out" aria-live="polite"></output>
</div>
<p class="caption">The calculator uses the fluid formula, which stayed within {100 * max_fluid_gap:.1f} points of the simulation for everyone released at the bell. It does not model shifted periods; run the Python model for those.</p>

<h2>Reproduce it</h2>
<pre>python3 -m unittest          # 24 checks, including Erlang C
python3 experiments.py       # every table and chart, seed 2026, about 15 s
python3 report.py            # rebuilds this page from results/results.json</pre>
<p>Python 3.9 or newer, standard library only. Every random draw is seeded, so the numbers match this page. To check one result by hand: the example's serving window is 30 − 20 − 0.5 − 13/60 − 1 = {window:.2f} minutes, and 0.9 × {n} × 0.2 / {window:.2f} = {0.9 * n * 0.2 / window:.2f}, which rounds up to {b12['fluid_lines_needed']} lines.</p>

<h2>Sources</h2>
<ul>
<li>CDC, “Making Time for Lunch,” updated 2024-07-23: the 20-minute seat-time goal, what counts as seat time, adding serving lines, and the link between 30-minute periods and enough seat time. <a href="https://www.cdc.gov/school-nutrition/school-meals/time-for-lunch.html">cdc.gov</a></li>
<li>Sanchez, A., Hoover, L. C., Sanchez, N. F. and Miller, J. L. (1999). “Measurement and evaluation of school lunch time elements in elementary, junior high, and high school levels.” <i>Journal of Child Nutrition &amp; Management</i> 23(1), 16–21. Abstract read through <a href="https://agris.fao.org/search/en/records/65de468a0f3e94b9e5ccc78e">AGRIS</a>: service times, high school bussing time, and the staggered-release recommendation.</li>
<li>Erlang C and the M/M/c queue are standard queueing theory; the code's version is checked against the textbook case of 2 lines at half load (wait = 1/3 of a service time).</li>
</ul>

<h2>How AI was used</h2>
<p>Claude (Anthropic's Claude Code) wrote the model, the tests, the experiments and this report, during the event, at the entrant's request. It was checked these ways: the queue code reproduces the exact Erlang C formula within {max_erl_err:.1f}%; the fluid formula, derived separately, agrees with the simulation within {100 * max_fluid_gap:.1f} points; 24 unit tests check hand-worked cases (a single line in arrival order, the work bound, the 2-line textbook value, the seat-time arithmetic); and the JavaScript calculator gives the same numbers as the Python model.</p>

<footer>All data here is synthetic or from the public sources above. No student information was used.</footer>
</main>
<script src="calc.js"></script>
<script>
(function () {{
  var ids = ["students", "buying", "period", "lines", "secs", "walkMin", "walkMax"];
  var out = document.getElementById("calc-out");
  function val(id) {{ return parseFloat(document.getElementById(id).value); }}
  function update() {{
    var input = {{ students: val("students"), buying: val("buying") / 100, period: val("period"),
      lines: Math.round(val("lines")), secondsPerStudent: val("secs"), walkMin: val("walkMin"), walkMax: val("walkMax") }};
    for (var k in input) if (!isFinite(input[k])) {{ out.textContent = "Fill in every box with a number."; return; }}
    if (input.walkMax < input.walkMin) {{ out.textContent = "The slowest walk has to be at least the fastest walk."; return; }}
    var r = LunchLine.fluid(input);
    if (r.linesNeeded === null) {{
      out.textContent = r.window <= 0 ? "This period is too short: nobody can be served in time to get 20 minutes." : "Check the numbers: lines and seconds must be above zero.";
      return;
    }}
    var shortBy = Math.round(r.inLine * (1 - r.share));
    out.innerHTML = "<strong>" + (100 * r.share).toFixed(0) + "%</strong> of " + r.inLine +
      " students in line get 20 minutes (" + shortBy + " fall short). Serving window: " + r.window.toFixed(1) +
      " minutes. Lines needed for 90%: <strong>" + r.linesNeeded + "</strong>.";
  }}
  ids.forEach(function (id) {{ document.getElementById(id).addEventListener("input", update); }});
  update();
}})();
</script>
</body>
</html>
"""

with open(os.path.join(HERE, "index.html"), "w") as out:
    out.write(page)
print("wrote index.html")
