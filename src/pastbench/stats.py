"""Statistics for small agent benchmarks.

Agent benchmarks on one repository are small: tens of tasks, not thousands.
At that size a few points of difference is usually noise, so every number
here comes with an interval, and comparisons are paired by task.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from itertools import product
from statistics import NormalDist

_N = NormalDist()


def wilson(k: int, n: int, level: float = 0.95) -> tuple[float, float]:
    """Wilson score interval for k successes out of n."""
    if n == 0:
        return (0.0, 1.0)
    z = _N.inv_cdf(0.5 + level / 2)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    lo = 0.0 if k == 0 else max(0.0, centre - half)
    hi = 1.0 if k == n else min(1.0, centre + half)
    return (lo, hi)


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value. ``b`` = tasks only A solved,
    ``c`` = tasks only B solved."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def bootstrap_mean_ci(values: list[float], level: float = 0.95, reps: int = 4000,
                      seed: int = 0) -> tuple[float, float]:
    """Percentile bootstrap interval for the mean, resampling whole tasks."""
    n = len(values)
    if n == 0:
        return (math.nan, math.nan)
    if n == 1:
        return (values[0], values[0])
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(values, k=n)) / n for _ in range(reps))
    lo = means[int((1 - level) / 2 * reps)]
    hi = means[min(reps - 1, int((1 + level) / 2 * reps))]
    return (lo, hi)


def sign_flip_p(diffs: list[float], reps: int = 20000, seed: int = 0) -> float:
    """Two-sided paired permutation test: under 'no difference' each task's
    difference is as likely to be positive as negative. Exact for up to 16
    non-zero differences, Monte Carlo above that."""
    d = [x for x in diffs if x != 0]
    if not d:
        return 1.0
    observed = abs(sum(d))
    eps = 1e-12
    if len(d) <= 16:
        hits = 0
        total = 0
        for signs in product((1, -1), repeat=len(d)):
            total += 1
            if abs(sum(s * x for s, x in zip(signs, d))) >= observed - eps:
                hits += 1
        return hits / total
    rng = random.Random(seed)
    hits = sum(
        abs(sum(x if rng.random() < 0.5 else -x for x in d)) >= observed - eps
        for _ in range(reps)
    )
    return (hits + 1) / (reps + 1)


@dataclass
class Comparison:
    a: str
    b: str
    tasks: int
    a_rate: float
    b_rate: float
    diff: float
    diff_low: float
    diff_high: float
    p_value: float
    only_a: int  # tasks A solved more often than B
    only_b: int
    method: str


def compare(a_name: str, a: dict[str, float], b_name: str, b: dict[str, float]) -> Comparison:
    """Compare two agents on the tasks both ran. ``a`` and ``b`` map task id to
    the share of runs that passed."""
    common = sorted(set(a) & set(b))
    diffs = [a[t] - b[t] for t in common]
    n = len(common)
    a_rate = sum(a[t] for t in common) / n if n else math.nan
    b_rate = sum(b[t] for t in common) / n if n else math.nan
    lo, hi = bootstrap_mean_ci(diffs)
    only_a = sum(1 for x in diffs if x > 0)
    only_b = sum(1 for x in diffs if x < 0)
    binary = all(a[t] in (0.0, 1.0) and b[t] in (0.0, 1.0) for t in common)
    if binary:
        p, method = mcnemar_exact(only_a, only_b), "exact McNemar"
    else:
        p, method = sign_flip_p(diffs), "paired sign-flip permutation"
    return Comparison(a_name, b_name, n, a_rate, b_rate, a_rate - b_rate if n else math.nan,
                      lo, hi, p, only_a, only_b, method)


def tasks_needed(p_a: float, p_b: float, alpha: float = 0.05, power: float = 0.8,
                 discordant: float | None = None) -> int:
    """Tasks needed to tell two pass rates apart with a paired (McNemar) test.

    ``discordant`` is the share of tasks you expect exactly one agent to
    solve. If you do not know it, it is set as if the agents were
    independent, which is usually pessimistic: two similar agents agree more
    than that, and then fewer tasks are needed. Formula from Connor (1987).
    """
    for p in (p_a, p_b):
        if not 0 <= p <= 1:
            raise ValueError("pass rates must be between 0 and 1")
    delta = abs(p_a - p_b)
    if delta == 0:
        raise ValueError("the two pass rates are equal, so no number of tasks is enough")
    if discordant is None:
        discordant = p_a * (1 - p_b) + p_b * (1 - p_a)
    if discordant < delta:
        raise ValueError("discordant share must be at least the difference in pass rates")
    za = _N.inv_cdf(1 - alpha / 2)
    zb = _N.inv_cdf(power)
    inner = max(discordant - delta * delta, 0.0)
    n = (za * math.sqrt(discordant) + zb * math.sqrt(inner)) ** 2 / (delta * delta)
    return math.ceil(n)


def smallest_detectable(n_tasks: int, base: float, alpha: float = 0.05,
                        power: float = 0.8) -> float | None:
    """Smallest gain over ``base`` that ``n_tasks`` paired tasks can detect,
    assuming independent agents. None if even the largest gain cannot."""
    step = 0.005
    gain = step
    while base + gain <= 1.0 + 1e-9:
        if tasks_needed(base, min(1.0, base + gain), alpha, power) <= n_tasks:
            return round(gain, 3)
        gain += step
    return None
