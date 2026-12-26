# The statistics in pastbench

A benchmark built from one project's history is small, usually tens of
tasks. At that size, differences that look large are often noise. pastbench
is built to say how sure you can be.

## Pass rate

For each task, pastbench takes the share of that task's runs that passed.
The pass rate is the mean of those shares over tasks, so every task counts
the same however many repeats it had.

## Interval for one agent

- **One run per task:** a 95% Wilson score interval
  (Wilson, 1927), which behaves well for small samples and for rates near 0%
  or 100%, unlike the textbook normal interval.
- **Repeats:** a 95% percentile bootstrap that resamples whole tasks
  (Efron and Tibshirani, 1993). Repeats of one task are correlated, so
  treating 30 tasks × 3 runs as 90 independent results would make the
  interval too narrow.

## Comparing two agents

Comparisons are **paired**: only tasks both agents ran are used, and each
task is compared with itself. That removes the large task-to-task variation
in difficulty, which is why a paired test needs far fewer tasks than
comparing two separate pass rates.

- **One run per task:** the exact McNemar test (McNemar, 1947), which looks
  only at tasks where exactly one agent passed. If those split 9 to 1, the
  two-sided p-value is 2 × P(X ≤ 1) for X ~ Binomial(10, ½) ≈ 0.021.
- **Repeats:** a sign-flip permutation test on the per-task differences.
  Under "no difference", each task's difference is as likely to be positive
  as negative. It is exact for up to 16 tasks with a non-zero difference and
  uses 20,000 seeded random sign flips above that.
- The **interval for the difference** is a percentile bootstrap over tasks.

## Planning: how many tasks?

`pastbench plan` uses Connor's (1987) sample size for the McNemar test:

    n = (z₁₋α/₂ · √ψ + z₁₋β · √(ψ − δ²))² / δ²

where δ is the difference in pass rates and ψ is the share of tasks on which
the agents disagree. If you do not give ψ (`--discordant`), pastbench sets it
as if the agents were independent, ψ = p₁(1 − p₂) + p₂(1 − p₁). Two versions
of the same agent usually agree far more than that, so the default is
cautious.

The report also inverts this to say the smallest gain over the observed
pass rate that your number of tasks can detect with 80% power at the 5%
level, under the same independence assumption.

## What the numbers cannot tell you

- They describe *your* tasks: past fixes that came with tests. Work that
  never gets a test is not represented.
- p-values from many comparisons are not corrected for multiple testing.
  If you compare ten configurations, expect one "significant" result by
  chance.
- Agents change between versions and days. Record the agent version with
  your results.

## References

- Connor, R. J. (1987). Sample size for testing differences in proportions
  for the paired-sample design. *Biometrics*, 43(1), 207–211.
- Efron, B., & Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*.
  Chapman & Hall.
- McNemar, Q. (1947). Note on the sampling error of the difference between
  correlated proportions or percentages. *Psychometrika*, 12(2), 153–157.
- Wilson, E. B. (1927). Probable inference, the law of succession, and
  statistical inference. *JASA*, 22(158), 209–212.
