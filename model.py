"""Lunch line model: who gets 20 minutes to eat?

A school lunch period starts with a bell. Students walk to the cafeteria,
the ones buying a meal join the serving lines, and the clock keeps running.
The CDC says students should get at least 20 minutes of seat time once
they have their food. This model asks how many students actually get it,
and which change helps most: another serving line, staggered release,
a longer period, or faster service.

Everything is in minutes. Python standard library only, so it runs
anywhere Python 3.9+ is installed. Every random draw comes from a seeded
random.Random, so the same seed gives the same numbers.
"""

from __future__ import annotations

import heapq
import math
import random
import statistics
from dataclasses import dataclass, replace

SEAT_TARGET = 20.0  # CDC: at least 20 minutes of seat time.


@dataclass(frozen=True)
class School:
    """Inputs for one lunch period. Units are in each comment."""

    students: int = 500          # students in this lunch period (people)
    buying: float = 0.60         # share who buy a meal and use a line (0-1)
    period: float = 30.0         # bell to bell (minutes)
    lines: int = 6               # serving lines open (count)
    service: float = 12 / 60     # mean time one line spends on one student (minutes)
    service_cv: float = 0.5      # spread of service time (std dev / mean)
    walk_min: float = 1.0        # fastest walk from class to the line (minutes)
    walk_max: float = 4.0        # slowest walk from class to the line (minutes)
    to_table: float = 0.5        # from the register to a seat (minutes)
    bussing: float = 13 / 60     # returning the tray at the end (minutes)
    groups: int = 1              # release groups; 1 means everyone at the bell
    offset: float = 0.0          # minutes between release groups
    rolling: bool = True         # True: each group's period is shifted with it
                                 # False: everyone must leave at the same bell

    @property
    def in_line(self) -> int:
        return round(self.students * self.buying)

    @property
    def walk_mean(self) -> float:
        return (self.walk_min + self.walk_max) / 2


# ---------------------------------------------------------------- queueing core

def serve(arrivals: list[float], services: list[float], lines: int) -> list[float]:
    """First-come, first-served with `lines` servers sharing one queue.

    Returns the time each student leaves the register, in input order.
    Each student goes to whichever line frees up first. This is the
    standard multi-server queue (G/G/c) and is exact for one shared queue.
    """
    if lines < 1:
        raise ValueError("need at least one line")
    order = sorted(range(len(arrivals)), key=lambda i: arrivals[i])
    free = [0.0] * lines  # heap of the times each line becomes free
    done = [0.0] * len(arrivals)
    for i in order:
        start = max(arrivals[i], heapq.heappop(free))
        done[i] = start + services[i]
        heapq.heappush(free, done[i])
    return done


def service_draw(rng: random.Random, mean: float, cv: float) -> float:
    """One service time from a gamma distribution with the given mean and cv.

    cv = 1 is the exponential distribution; cv = 0 is a fixed time.
    """
    if cv <= 0:
        return mean
    shape = 1 / (cv * cv)
    return rng.gammavariate(shape, mean / shape)


# ---------------------------------------------------------------- one period

@dataclass
class Period:
    seat: list[float]    # seat time of each student in line (minutes)
    wait: list[float]    # time spent in line before being served (minutes)
    in_line: list[float] # wait + service: time from joining to paying (minutes)


def simulate(school: School, rng: random.Random) -> Period:
    """Simulate one lunch period for the students who use the lines."""
    n = school.in_line
    group_of = [i % school.groups for i in range(n)]
    release = [g * school.offset for g in group_of]
    arrive = [release[i] + rng.uniform(school.walk_min, school.walk_max) for i in range(n)]
    services = [service_draw(rng, school.service, school.service_cv) for _ in range(n)]
    leave = serve(arrive, services, school.lines)
    seat, wait, line_time = [], [], []
    for i in range(n):
        end = school.period + (release[i] if school.rolling else 0.0)
        seat.append(end - (leave[i] + school.to_table) - school.bussing)
        wait.append(leave[i] - services[i] - arrive[i])
        line_time.append(leave[i] - arrive[i])
    return Period(seat, wait, line_time)


@dataclass
class Summary:
    share_ok: float          # share of line students with >= 20 min seat time
    share_ok_lo: float       # 95% interval across simulated days
    share_ok_hi: float
    seat_p10: float          # 10th percentile seat time (minutes)
    seat_last: float         # seat time of the last student served (minutes)
    wait_mean: float         # mean wait before service (minutes)
    line_mean: float         # mean time from joining the line to paying (minutes)


def run(school: School, days: int = 200, seed: int = 2026) -> Summary:
    """Average `days` independent simulated lunch periods."""
    rng = random.Random(seed)
    shares, p10s, lasts, waits, lines = [], [], [], [], []
    for _ in range(days):
        p = simulate(school, rng)
        n = len(p.seat)
        shares.append(sum(s >= SEAT_TARGET for s in p.seat) / n)
        ordered = sorted(p.seat)
        p10s.append(ordered[int(0.1 * (n - 1))])
        lasts.append(ordered[0])
        waits.append(statistics.fmean(p.wait))
        lines.append(statistics.fmean(p.in_line))
    shares_sorted = sorted(shares)
    return Summary(
        share_ok=statistics.fmean(shares),
        share_ok_lo=shares_sorted[int(0.025 * (days - 1))],
        share_ok_hi=shares_sorted[int(0.975 * (days - 1))],
        seat_p10=statistics.fmean(p10s),
        seat_last=statistics.fmean(lasts),
        wait_mean=statistics.fmean(waits),
        line_mean=statistics.fmean(lines),
    )


# ---------------------------------------------------------------- closed forms

def deadline(school: School) -> float:
    """Latest time after the bell a student can pay and still get 20 minutes.

    Paying at time t leaves period - t - to_table - bussing minutes to eat.
    Setting that equal to 20 and solving for t gives the deadline.
    """
    return school.period - SEAT_TARGET - school.to_table - school.bussing


def window(school: School) -> float:
    """Minutes the lines can work for students who will still get 20 minutes:
    from the first arrival (fastest walk) to the deadline."""
    return deadline(school) - school.walk_min


def fluid_served(school: School, t: float) -> float:
    """Students paid by time t in the fluid model (everyone released at once).

    For any work-conserving queue that starts empty, the number served by t is
    min over u <= t of [A(u) + lines * (t - u) / service], where A(u) is the
    number who have arrived by u. With walks spread evenly between walk_min
    and walk_max, A is a straight ramp, so the minimum sits at an end:
    u = walk_min (the lines have been busy since the first arrival) or u = t
    (the lines keep up and serve everyone who has arrived).
    """
    n = school.in_line
    a, b = school.walk_min, school.walk_max
    if t <= a:
        return 0.0
    arrived = n if t >= b else n * (t - a) / (b - a)
    busy = school.lines * (t - a) / school.service
    return min(arrived, busy)


def fluid_share(school: School) -> float:
    """Share who get 20 minutes by the fluid model (no randomness)."""
    n = school.in_line
    if n == 0:
        return 1.0
    return fluid_served(school, deadline(school)) / n


def lines_needed(school: School, target: float = 0.9) -> int:
    """Fewest lines for `target` share by the fluid model.

    Needs lines * window / service >= target * n, so
    lines = ceil(target * n * service / window).
    """
    w = window(school)
    if w <= 0 or deadline(school) < school.walk_min:
        raise ValueError("the period is too short for anyone to get 20 minutes")
    return max(1, math.ceil(target * school.in_line * school.service / w - 1e-9))


def erlang_c_wait(arrival_rate: float, service_mean: float, lines: int) -> float:
    """Mean wait in an M/M/c queue in steady state (Erlang C formula).

    arrival_rate in students per minute, service_mean in minutes.
    Returns math.inf when the lines cannot keep up (utilization >= 1).
    """
    a = arrival_rate * service_mean          # offered load, in lines' worth
    rho = a / lines                          # utilization of each line
    if rho >= 1:
        return math.inf
    top = a ** lines / math.factorial(lines) / (1 - rho)
    bottom = sum(a ** k / math.factorial(k) for k in range(lines)) + top
    p_wait = top / bottom
    return p_wait * service_mean / (lines * (1 - rho))


def poisson_wait(arrival_rate: float, service_mean: float, lines: int,
                 customers: int, seed: int) -> float:
    """Simulated mean wait for a steady stream of Poisson arrivals with
    exponential service: the case Erlang C describes exactly."""
    rng = random.Random(seed)
    t, arrive = 0.0, []
    for _ in range(customers):
        t += rng.expovariate(arrival_rate)
        arrive.append(t)
    services = [rng.expovariate(1 / service_mean) for _ in range(customers)]
    leave = serve(arrive, services, lines)
    warm = customers // 10  # drop the empty-queue start
    waits = [leave[i] - services[i] - arrive[i] for i in range(warm, customers)]
    return statistics.fmean(waits)


def with_(school: School, **changes) -> School:
    return replace(school, **changes)
