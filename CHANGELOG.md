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
- `tasks` lists tasks with their status; `show` prints one task's files,
  test command and prompt; `report --out` writes the report to a file.
- A demo project in `examples/demo.py`, and `scripts/render_demo.py`, which
  redraws the README's terminal picture from a real demo run.
- Docs: how it works, the statistics with references, agent recipes, and a
  roadmap.
