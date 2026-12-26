# Changelog

## 0.1.0

First version.

- `mine` finds commits that change source and tests together.
- `validate` keeps tasks whose tests fail before the fix and pass after it.
- `run` gives each agent a history-free copy of the code before the fix,
  restores the fix's tests afterwards and scores the run; interrupted runs
  resume where they stopped.
- `report` shows pass rates with 95% intervals and paired comparisons
  (exact McNemar, or a sign-flip permutation test with repeats), plus the
  smallest difference the task set can detect.
- `plan` estimates how many tasks a comparison needs.
- A demo project in `examples/demo.py`.
