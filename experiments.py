"""Run every experiment in the report and save the numbers.

    python3 experiments.py

Writes results/*.csv and results/results.json, which report.py turns into
index.html, the report. Takes about a minute. Seeds are fixed, so the numbers match
the report exactly on any computer with Python 3.9 or newer.
"""

from __future__ import annotations

import csv
import json
import math
import os
import statistics

from model import (School, erlang_c_wait, fluid_share, lines_needed,
                   poisson_wait, run, with_)

BASE = School()
DAYS = 200
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")

# The 1999 time study (Sanchez et al.) measured mean time for service of
# 2 min 30 s at elementary schools and 6 min 46 s at junior high schools.
MEASURED_SERVICE_MIN = 2.5
MEASURED_SERVICE_MAX = 6 + 46 / 60


def save(name: str, rows: list[dict]) -> None:
    with open(os.path.join(OUT, name + ".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})


def share(school: School, days: int = DAYS) -> float:
    return run(school, days=days).share_ok


def erlang_check() -> list[dict]:
    """Validation 1: a known case. Steady Poisson arrivals, exponential service."""
    rows = []
    lines, service = 4, 0.2
    for rho in (0.5, 0.6, 0.7, 0.8, 0.85, 0.9):
        rate = rho * lines / service
        sims = [poisson_wait(rate, service, lines, 200_000, seed) for seed in range(5)]
        mean = statistics.fmean(sims)
        half = 2.776 * statistics.stdev(sims) / math.sqrt(len(sims))  # t, 4 df
        exact = erlang_c_wait(rate, service, lines)
        rows.append({"utilization": rho, "erlang_c_wait_min": exact,
                     "simulated_wait_min": mean, "ci95_half_width": half,
                     "error_pct": 100 * (mean - exact) / exact})
    return rows


def fluid_check() -> list[dict]:
    """Validation 2: the closed-form fluid model against the simulation."""
    rows = []
    for lines in range(3, 11):
        s = with_(BASE, lines=lines)
        r = run(s, days=DAYS)
        rows.append({"lines": lines, "fluid_share": fluid_share(s),
                     "simulated_share": r.share_ok, "sim_lo": r.share_ok_lo,
                     "sim_hi": r.share_ok_hi, "mean_minutes_in_line": r.line_mean})
    return rows


def steady_state_misleads() -> list[dict]:
    """Why the textbook formula fails here: the bell sends everyone at once."""
    rows = []
    for lines in range(5, 10):
        s = with_(BASE, lines=lines)
        average_rate = s.in_line / s.period          # students per minute, spread evenly
        r = run(s, days=DAYS)
        rows.append({"lines": lines,
                     "utilization_if_spread": average_rate * s.service / lines,
                     "erlang_c_wait_min": erlang_c_wait(average_rate, s.service, lines),
                     "simulated_wait_min": r.wait_mean,
                     "simulated_share": r.share_ok})
    return rows


def offsets() -> list[dict]:
    """Two release groups, varying the minutes between them."""
    rows = []
    for d in (0, 1, 2, 3, 4, 5, 6, 8):
        rolling = with_(BASE, groups=2, offset=float(d), rolling=True)
        held = with_(BASE, groups=2, offset=float(d), rolling=False)
        rows.append({"offset_min": d, "shifted_lunch_share": share(rolling),
                     "held_in_class_share": share(held)})
    return rows


OPTIONS = [
    ("Today: 6 lines, everyone at the bell", {}),
    ("Hold half in class 3 min, same end bell", {"groups": 2, "offset": 3.0, "rolling": False}),
    ("Add a 7th line", {"lines": 7}),
    ("Faster service: 10 s per student", {"service": 10 / 60}),
    ("Shift half the period 3 min later", {"groups": 2, "offset": 3.0, "rolling": True}),
    ("Lengthen the period to 35 min", {"period": 35.0}),
]


def options() -> list[dict]:
    rows = []
    for label, change in OPTIONS:
        r = run(with_(BASE, **change), days=DAYS)
        rows.append({"option": label, "share_ok": r.share_ok, "lo": r.share_ok_lo,
                     "hi": r.share_ok_hi, "seat_p10_min": r.seat_p10,
                     "last_student_seat_min": r.seat_last,
                     "students_short": round((1 - r.share_ok) * BASE.in_line)})
    return rows


SENSITIVITY = [
    ("students", "Students in the period", [300, 400, 500, 600, 700]),
    ("buying", "Share buying a meal", [0.4, 0.5, 0.6, 0.7, 0.8]),
    ("service", "Seconds per student per line", [8 / 60, 10 / 60, 12 / 60, 15 / 60, 20 / 60]),
    ("walk_max", "Slowest walk (min)", [3.0, 4.0, 5.0, 6.0]),
    ("service_cv", "Service time spread (cv)", [0.0, 0.25, 0.5, 1.0]),
    ("period", "Period length (min)", [25.0, 28.0, 30.0, 32.0, 35.0]),
]

SHIFT = {"groups": 2, "offset": 3.0, "rolling": True}


def sensitivity() -> list[dict]:
    rows = []
    for key, label, values in SENSITIVITY:
        for v in values:
            today = with_(BASE, **{key: v})
            shifted = with_(today, **SHIFT)
            seventh = with_(today, lines=7)
            shown = v * 60 if key == "service" else v
            rows.append({"input": label, "value": round(shown, 3),
                         "today_share": share(today, 120),
                         "seventh_line_share": share(seventh, 120),
                         "shifted_share": share(shifted, 120),
                         "fluid_lines_needed": lines_needed(today)})
    return rows


def min_lines(school: School, target: float = 0.9) -> int:
    for lines in range(1, 30):
        if share(with_(school, lines=lines), 120) >= target:
            return lines
    return -1


def boundary() -> list[dict]:
    """Lines needed for 90% under each plan, as service time grows."""
    rows = []
    for secs in (8, 10, 12, 14, 16, 18, 20, 24):
        s = with_(BASE, service=secs / 60)
        rows.append({"service_seconds": secs,
                     "fluid_lines_needed": lines_needed(s),
                     "sim_lines_all_at_bell": min_lines(s),
                     "sim_lines_shifted_half": min_lines(with_(s, **SHIFT))})
    return rows


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    results = {
        "base": BASE.__dict__ | {"in_line": BASE.in_line},
        "measured_service_range_min": [MEASURED_SERVICE_MIN, MEASURED_SERVICE_MAX],
    }
    steps = [("erlang_check", erlang_check), ("fluid_check", fluid_check),
             ("steady_state_misleads", steady_state_misleads), ("offsets", offsets),
             ("options", options), ("sensitivity", sensitivity), ("boundary", boundary)]
    for name, fn in steps:
        rows = fn()
        save(name, rows)
        results[name] = rows
        print(f"{name}: {len(rows)} rows")
    with open(os.path.join(OUT, "results.json"), "w") as f:
        json.dump(results, f, indent=1)
    base = results["options"][0]
    print(f"baseline: {base['share_ok']:.1%} of {BASE.in_line} students in line get 20 minutes")


if __name__ == "__main__":
    main()
