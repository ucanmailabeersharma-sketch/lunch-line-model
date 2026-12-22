"""Checks for model.py.   python3 -m unittest -v"""

import math
import random
import unittest

from model import (SEAT_TARGET, School, deadline, erlang_c_wait, fluid_served,
                   fluid_share, lines_needed, poisson_wait, run, serve,
                   service_draw, simulate, window, with_)


class Queue(unittest.TestCase):
    def test_one_line_serves_in_order(self):
        # Arrive at 0, 0, 0 with 1-minute service: leave at 1, 2, 3.
        self.assertEqual(serve([0, 0, 0], [1, 1, 1], 1), [1, 2, 3])

    def test_idle_line_waits_for_next_arrival(self):
        self.assertEqual(serve([0, 5], [1, 1], 1), [1, 6])

    def test_two_lines_split_the_work(self):
        self.assertEqual(serve([0, 0, 0, 0], [1, 1, 1, 1], 2), [1, 1, 2, 2])

    def test_order_follows_arrival_not_list_position(self):
        self.assertEqual(serve([3, 0], [1, 1], 1), [4, 1])

    def test_no_lines_is_an_error(self):
        with self.assertRaises(ValueError):
            serve([0], [1], 0)

    def test_work_bound(self):
        # Nobody can finish before total work / lines after the first arrival.
        rng = random.Random(1)
        arrive = [rng.uniform(0, 2) for _ in range(400)]
        svc = [rng.expovariate(5) for _ in range(400)]
        done = serve(arrive, svc, 4)
        self.assertGreaterEqual(max(done) + 1e-9, min(arrive) + sum(svc) / 4)
        for a, s, d in zip(arrive, svc, done):
            self.assertGreaterEqual(d + 1e-12, a + s)


class Draws(unittest.TestCase):
    def test_service_mean_and_spread(self):
        rng = random.Random(7)
        xs = [service_draw(rng, 0.2, 0.5) for _ in range(100_000)]
        mean = sum(xs) / len(xs)
        sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / len(xs))
        self.assertAlmostEqual(mean, 0.2, delta=0.002)
        self.assertAlmostEqual(sd / mean, 0.5, delta=0.01)

    def test_zero_spread_is_fixed(self):
        self.assertEqual(service_draw(random.Random(0), 0.3, 0), 0.3)


class ErlangC(unittest.TestCase):
    def test_textbook_value(self):
        # 2 lines, 1 arrival per minute, 1-minute service: P(wait) = 1/3, Wq = 1/3.
        self.assertAlmostEqual(erlang_c_wait(1, 1, 2), 1 / 3)

    def test_one_line_is_mm1(self):
        lam, mu = 3.0, 5.0
        self.assertAlmostEqual(erlang_c_wait(lam, 1 / mu, 1), lam / (mu * (mu - lam)))

    def test_overload_is_infinite(self):
        self.assertEqual(erlang_c_wait(10, 1, 5), math.inf)

    def test_simulation_matches_erlang_c(self):
        exact = erlang_c_wait(16, 0.2, 4)   # utilization 0.8
        sim = poisson_wait(16, 0.2, 4, 200_000, seed=3)
        self.assertLess(abs(sim - exact) / exact, 0.05)


class Fluid(unittest.TestCase):
    def test_deadline_and_window(self):
        b = School()
        self.assertAlmostEqual(deadline(b), 30 - 20 - 0.5 - 13 / 60)
        self.assertAlmostEqual(window(b), deadline(b) - 1.0)

    def test_fluid_served_limits(self):
        b = School()
        self.assertEqual(fluid_served(b, 0.5), 0.0)
        # Lines can serve 6 / 0.2 = 30 per minute; arrivals come at 100 per minute.
        self.assertAlmostEqual(fluid_served(b, 2.0), 30.0)
        self.assertEqual(fluid_served(with_(b, lines=100), 10.0), 300)

    def test_lines_needed_formula(self):
        b = School()
        expected = math.ceil(0.9 * 300 * 0.2 / window(b))
        self.assertEqual(lines_needed(b), expected)
        self.assertEqual(expected, 7)

    def test_fluid_close_to_simulation(self):
        for lines in (4, 6, 7):
            s = with_(School(), lines=lines)
            self.assertLess(abs(fluid_share(s) - run(s, days=60).share_ok), 0.03)

    def test_period_too_short(self):
        with self.assertRaises(ValueError):
            lines_needed(with_(School(), period=21.0))


class Calculator(unittest.TestCase):
    def test_javascript_matches_python(self):
        import json, shutil, subprocess, os
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        here = os.path.dirname(os.path.abspath(__file__))
        cases = [School(), with_(School(), lines=4, service=15 / 60),
                 with_(School(), students=320, buying=0.5, period=35.0, walk_min=2.0, walk_max=5.0)]
        for s in cases:
            arg = json.dumps({"students": s.students, "buying": s.buying, "period": s.period,
                              "lines": s.lines, "secondsPerStudent": s.service * 60,
                              "walkMin": s.walk_min, "walkMax": s.walk_max})
            js = subprocess.run([node, "-e", "const {fluid}=require('./calc.js');"
                                 "console.log(JSON.stringify(fluid(" + arg + ")))"],
                                cwd=here, capture_output=True, text=True, check=True)
            r = json.loads(js.stdout)
            self.assertAlmostEqual(r["share"], fluid_share(s), places=9)
            self.assertEqual(r["linesNeeded"], lines_needed(s))


class Period(unittest.TestCase):
    def test_seat_time_arithmetic(self):
        # One student, instant walk and service: eats the whole period minus overhead.
        s = School(students=1, buying=1.0, walk_min=0, walk_max=0, service=0.0001,
                   service_cv=0, lines=1)
        p = simulate(s, random.Random(0))
        self.assertAlmostEqual(p.seat[0], 30 - 0.0001 - 0.5 - 13 / 60, places=6)

    def test_same_seed_same_answer(self):
        self.assertEqual(run(School(), days=20, seed=5), run(School(), days=20, seed=5))

    def test_more_lines_never_hurt(self):
        shares = [run(with_(School(), lines=c), days=40).share_ok for c in range(3, 10)]
        self.assertEqual(shares, sorted(shares))

    def test_holding_students_in_class_does_not_add_seat_time(self):
        today = run(School(), days=100).share_ok
        held = run(with_(School(), groups=2, offset=3.0, rolling=False), days=100).share_ok
        self.assertLessEqual(held, today + 0.01)

    def test_shifted_lunch_beats_a_seventh_line(self):
        seventh = run(with_(School(), lines=7), days=100).share_ok
        shifted = run(with_(School(), groups=2, offset=3.0, rolling=True), days=100).share_ok
        self.assertGreater(shifted, seventh)

    def test_target_is_cdc_twenty(self):
        self.assertEqual(SEAT_TARGET, 20.0)


if __name__ == "__main__":
    unittest.main()
