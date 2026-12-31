# pastbench

[![CI](https://github.com/claude4820-bit/pastbench/actions/workflows/ci.yml/badge.svg)](https://github.com/claude4820-bit/pastbench/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

Test a coding agent on bugs your project has already fixed, and find out
whether a change to your setup really helped or you just got lucky.

## The problem

Say you rewrite your `AGENTS.md`, or switch models, and run the agent on ten
tasks. Last week it solved 5. This week it solves 8. Is the new setup
better?

Maybe. With ten tasks, a jump like that happens by chance more often than
people expect. Most agent comparisons are a handful of tries and a gut
feeling, on code that isn't yours (public benchmarks) or on a few examples
someone wrote by hand.

pastbench does two things about that:

1. **It builds the tasks from your own git history.** Any commit that
   changed source files and test files together is a candidate. The agent
   gets your code as it was *before* that commit, with the commit's tests
   hidden, and the commit message as its instructions. If its change makes
   the hidden tests pass, the task passes.
2. **It reports results with error bars and a paired test.** Both setups
   run the same tasks, so it compares them task by task instead of just
   putting two percentages side by side.

Here is the bundled demo, with two pretend agents and five tasks:

<p align="center">
  <img src="docs/demo.svg" alt="Terminal: pastbench mines 5 tasks, validates them, runs two agents and reports 80% vs 40% with intervals and a paired test" width="860">
</p>

`careful` passes 4 of 5 and `hasty` passes 2 of 5. That looks like a clear
win, but the paired test gives p = 0.5: on five tasks you can't tell them
apart. The planner says about 25 tasks would be needed to reliably separate
40% from 80%. That is the kind of answer pastbench is for.

## Try the demo

No API key needed. You need Python 3.11+, git and pytest.

```sh
git clone https://github.com/claude4820-bit/pastbench && cd pastbench
pip install -e ".[test]"
python examples/demo.py /tmp/pastbench-demo && cd /tmp/pastbench-demo
pastbench mine && pastbench validate
pastbench run --agent careful && pastbench run --agent hasty
pastbench report
```

## Use it on your own repo

```sh
pip install git+https://github.com/claude4820-bit/pastbench
cd your-repo
pastbench init                 # writes pastbench.toml: set your test command and agents
pastbench mine --scan 1000     # look for candidate tasks in the last 1000 commits
pastbench validate --jobs 4    # keep tasks whose tests fail before the fix and pass after
pastbench tasks                # what was kept, and why the rest were dropped
pastbench tasks --status valid --status fails-after-fix  # show either status
pastbench run --agent codex --repeats 3
pastbench report --out report.md
```

To check for intermittent failures, run `pastbench validate --recheck --after-runs 3`.
The before-fix test still runs once. After setup, all three runs share the same
fixed checkout. If any fails, the task is marked `flaky`; `pastbench show` gives
the pass count. The default is one run, with failures marked `fails-after-fix`.

A small `pastbench.toml`:

```toml
[project]
setup = "python -m pip install -e ."       # optional, runs in every fresh copy
test  = "python -m pytest -q {tests}"       # {tests} = the test files from that commit

[agents.codex]
command = "codex exec -s workspace-write --skip-git-repo-check --ephemeral -C {workdir} - < {prompt_file}"
timeout = 1800
```

An agent is just a shell command, so anything with a CLI works. Recipes for
Codex, Claude Code and Aider are in [docs/agents.md](docs/agents.md), along
with a pattern for comparing two versions of an `AGENTS.md`. Every config
key is in [docs/how-it-works.md](docs/how-it-works.md#configuration-reference).

## A few details that matter

**Validation.** A task is kept only if its tests fail on the old code and
pass on the real fix. Otherwise an agent that does nothing could "pass" it.

**No peeking.** The agent works in a copy with no git history, so it can't
`git log` its way to the answer. If it edits the hidden tests, those edits
are thrown away before scoring, and the report counts how often it tried.

**Why the statistics.** A benchmark from one repo is small, often 20 to 60
tasks. At that size the usual normal-approximation interval is too
optimistic, and counting 3 repeats of 30 tasks as 90 independent results
makes it worse. pastbench uses Wilson intervals for single runs, a
bootstrap over tasks when there are repeats, and an exact McNemar or
sign-flip test for paired comparisons. `pastbench plan` tells you how many
tasks a comparison needs before you spend money running it:

```text
$ pastbench plan --baseline 0.3 --target 0.45
About 166 tasks are needed to tell 30% from 45% (paired McNemar test, 80% power, 5% level).
```

Methods and references are in [docs/statistics.md](docs/statistics.md).

## Limits

- Only commits that change tests and source together become tasks, so a
  repo with few tests gives few tasks.
- Commit messages are often short, which makes for vague prompts. You can
  write a better prompt for any task in `tasks.jsonl`.
- If your repo is public, the model may have seen a fix during training.
  Recent commits are less likely to be affected.
- This is version 0.1. It is tested in CI on small example repos (Linux,
  macOS, Windows), not yet on many real projects. If it breaks on yours,
  please open an issue.

## Safety

Agents run code, and so does your test command, on many old versions of
your project. Run pastbench in a container or VM unless you'd be fine
letting the agent run unattended in your own shell. More in
[SECURITY.md](SECURITY.md).

## Contributing

The most useful things right now are bug reports from real repos, agent
recipes you've checked, and test-file patterns for more languages. See
[CONTRIBUTING.md](CONTRIBUTING.md) and the issues labelled
`good first issue`. Plans are in [ROADMAP.md](ROADMAP.md), changes in
[CHANGELOG.md](CHANGELOG.md).

## License

[Apache License 2.0](LICENSE).
