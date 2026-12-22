# Twenty minutes to eat

A queueing model of a school lunch line. It asks how many students in line get the CDC's 20 minutes of seat time, and which change a school should make first: another serving line, staggered release, a longer period, or faster service.

Entry for the Global Mathematical Modeling & Innovation Challenge (December 20–27, 2026). Track: **Mathematical Systems & Simulation**.

**Read the report:** open `index.html` in any browser. It has every equation, table and chart, plus a calculator for your own school.

## The decision and the result

In the example school (500 students in the period, 60% buying lunch, 6 lines, 12 seconds per student, 30-minute period), 81.6% of the 300 students in line get 20 minutes, so about 55 fall short each day.

| Change | Students in line who get 20 minutes |
| --- | --- |
| Today | 81.6% |
| Hold half in class 3 minutes, same end bell | 81.2% |
| Add a 7th line | 95.2% |
| Faster service, 10 s per student | 97.7% |
| Shift half the period 3 minutes later | 100.0% |
| Lengthen the period to 35 minutes | 100.0% |

**Recommendation:** shift half the lunch period 2–3 minutes later before paying for another line. Never hold students in class while keeping one end bell: it does not add a single minute of seat time. For service times from 8 to 24 seconds a student, shifting half the period needs 1 to 4 fewer lines than releasing everyone at once. It stops being enough on its own when the line is heavy (600+ students, 80% buying, 15+ seconds a student, or a 25–28 minute period); then the school needs more lines too.

The decision rule a school can use with a calculator: lines needed for 90% = ⌈0.9 · n · s / W⌉, where n is students in line, s is minutes per student, and W = L − 20 − τ − β − a is the serving window.

## Reproduce it

Python 3.9 or newer, standard library only. No installs.

```bash
python3 -m unittest       # 24 checks
python3 experiments.py    # all results, seed 2026, about 15 seconds
python3 report.py         # rebuilds index.html from results/results.json
```

The calculator test runs only if Node.js is installed; otherwise it is skipped.

To reproduce one reported number by hand: the serving window is 30 − 20 − 0.5 − 13/60 − 1 = 8.28 minutes, and 0.9 × 300 × 0.2 / 8.28 = 6.52, which rounds up to 7 lines.

## Files

| File | What it is |
| --- | --- |
| `model.py` | The model: the exact multi-line queue, the seat-time rule, the fluid formula, and Erlang C |
| `experiments.py` | Every experiment in the report; writes `results/` |
| `results/` | The numbers, as CSV and JSON |
| `report.py` | Builds `index.html` from the results |
| `index.html` | The report |
| `calc.js` | The fluid formula in JavaScript, for the report's calculator |
| `test_model.py` | 24 checks, including the simulation against Erlang C |

## Validation, in short

1. **Known case:** on steady random arrivals, the simulated wait is within 1.0% of the exact Erlang C formula at every load.
2. **Closed form:** the fluid formula agrees with the simulation within 1.4 percentage points.
3. **Data:** the simulated time in line (3.6 minutes) falls inside the range a 1999 time study measured (2 min 30 s to 6 min 46 s).
4. **Where the textbook fails:** Erlang C, given the average arrival rate, predicts a 0.05-second wait. The simulation, with everyone released at the bell, gives 3.4 minutes.

## Limitations

The example school is not a real school; its inputs are assumptions, and service time is the most important one. The model assumes one shared queue and ignores line cutting, restroom stops and how much students eat. The full list is in the report.

## Sources

- CDC, "Making Time for Lunch" (updated 2024-07-23): https://www.cdc.gov/school-nutrition/school-meals/time-for-lunch.html
- Sanchez, Hoover, Sanchez and Miller (1999), "Measurement and evaluation of school lunch time elements in elementary, junior high, and high school levels," *Journal of Child Nutrition & Management* 23(1), 16–21. Abstract: https://agris.fao.org/search/en/records/65de468a0f3e94b9e5ccc78e

All data is synthetic or from these sources. No student information was used.

## How AI was used

Claude (Anthropic's Claude Code) wrote all of the code, the tests, the experiments and the report, on 2026-12-22, during the event. Nothing here was made before the event.

How it was checked:
- The queue code reproduces the exact Erlang C formula within 1.0% (validation 1).
- The fluid formula was derived separately from the simulation, and the two agree within 1.4 points (validation 2).
- Unit tests check hand-worked cases: one line serving in arrival order, the work bound, the textbook 2-line Erlang C value (1/3), the M/M/1 formula, and the seat-time arithmetic.
- A test runs the JavaScript calculator and the Python model on the same inputs and requires the same answers.
- The report was checked in a browser on desktop and phone sizes.
