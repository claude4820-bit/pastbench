import math

import pytest

from pastbench import stats


def test_wilson_matches_known_values():
    lo, hi = stats.wilson(8, 10)
    assert lo == pytest.approx(0.4902, abs=1e-3)
    assert hi == pytest.approx(0.9433, abs=1e-3)
    assert stats.wilson(0, 0) == (0.0, 1.0)
    lo, hi = stats.wilson(0, 20)
    assert lo == 0.0 and hi < 0.2


def test_mcnemar_exact():
    assert stats.mcnemar_exact(0, 0) == 1.0
    # 9 vs 1 discordant: 2 * (1 + 10) / 1024
    assert stats.mcnemar_exact(9, 1) == pytest.approx(22 / 1024)
    assert stats.mcnemar_exact(5, 5) == 1.0


def test_sign_flip_exact_and_monte_carlo():
    assert stats.sign_flip_p([0, 0, 0]) == 1.0
    # all five positive by the same amount: 2 of 32 sign patterns are as extreme
    assert stats.sign_flip_p([1, 1, 1, 1, 1]) == pytest.approx(2 / 32)
    big = [1.0] * 30
    assert stats.sign_flip_p(big) < 0.001


def test_bootstrap_interval_contains_mean():
    vals = [0, 1] * 20
    lo, hi = stats.bootstrap_mean_ci(vals)
    assert lo < 0.5 < hi
    assert stats.bootstrap_mean_ci([0.3]) == (0.3, 0.3)
    assert all(math.isnan(x) for x in stats.bootstrap_mean_ci([]))


def test_tasks_needed_connor_formula():
    # independent agents at 40% and 50%: psi = 0.5, delta = 0.1
    assert stats.tasks_needed(0.4, 0.5) == 391
    # agents that agree more need far fewer tasks
    assert stats.tasks_needed(0.4, 0.5, discordant=0.15) < 120
    with pytest.raises(ValueError):
        stats.tasks_needed(0.5, 0.5)
    with pytest.raises(ValueError):
        stats.tasks_needed(0.2, 0.6, discordant=0.1)


def test_smallest_detectable_shrinks_with_more_tasks():
    small = stats.smallest_detectable(30, 0.4)
    large = stats.smallest_detectable(300, 0.4)
    assert small is not None and large is not None
    assert large < small
    assert stats.smallest_detectable(1, 0.4) is None


def test_compare_binary_uses_mcnemar():
    a = {"t1": 1.0, "t2": 1.0, "t3": 0.0, "t4": 1.0}
    b = {"t1": 0.0, "t2": 1.0, "t3": 0.0, "t5": 1.0}
    c = stats.compare("a", a, "b", b)
    assert c.tasks == 3
    assert c.only_a == 1 and c.only_b == 0
    assert c.method == "exact McNemar"
    assert c.diff == pytest.approx(1 / 3)


def test_compare_with_repeats_uses_permutation():
    a = {"t1": 0.5, "t2": 1.0}
    b = {"t1": 0.0, "t2": 0.5}
    c = stats.compare("a", a, "b", b)
    assert c.method == "paired sign-flip permutation"
    assert c.p_value == pytest.approx(0.5)
