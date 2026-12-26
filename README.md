<h1 align="center">pastbench</h1>

<p align="center">
  <b>Your past bug fixes are the best benchmark for your coding agent.</b><br>
  Replay them against Codex, Claude Code, Aider or any agent CLI, and get pass rates with honest error bars.
</p>

<p align="center">
  <a href="https://github.com/claude4820-bit/pastbench/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/claude4820-bit/pastbench/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: Apache 2.0" src="https://img.shields.io/badge/license-Apache%202.0-blue.svg"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-blue.svg">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-brightgreen.svg">
</p>

---

You changed your `AGENTS.md`, switched models or tried a new agent. Did it
actually get better **on your code**? Public benchmarks are someone else's
code, and a few hand-picked tries are anecdotes.

pastbench turns commits you already made into tasks. For each past fix it
hands the agent your code from *before* the fix, hides the tests that came
with it, and checks whether the agent's change makes them pass. Then it
tells you, with real statistics, whether the difference between two setups
is signal or noise.

<p align="center">
  <img src="docs/demo.svg" alt="Terminal: pastbench mines 5 tasks, validates them, runs two agents and reports 80% vs 40% with intervals and a paired test" width="860">
</p>

*Real output from the bundled demo. Note the last lines: 80% vs 40% on five
tasks is still not evidence, and pastbench says so.*

## Why pastbench

- **Zero task writing.** Tasks come from your git history: commits that
  changed source and tests together.
- **Only tasks that can tell good from bad.** Each one is checked: its tests
  must fail before the fix and pass after it.
- **No peeking.** The agent gets a copy of the code with no git history, so
  `git log` cannot reveal the answer, and any edits it makes to the hidden
  tests are thrown away before scoring.
- **Statistics that fit small samples.** Wilson intervals, paired McNemar
  and permutation tests, bootstrap over tasks, and a planner that tells you
  how many tasks a comparison needs. Details in
  [docs/statistics.md](docs/statistics.md).
- **Works with any agent.** An agent is a shell command. Recipes for Codex
  and others are in [docs/agents.md](docs/agents.md).
- **Small and dependency-free.** Python 3.11+ standard library and git.
  Tested on Linux, macOS and Windows.

## Try it in a minute

No API key needed: the demo ships a tiny project with five past fixes and
two pretend agents. It uses `pytest` as the test runner.

```sh
git clone https://github.com/claude4820-bit/pastbench && cd pastbench
pip install -e ".[test]"
python examples/demo.py /tmp/pastbench-demo && cd /tmp/pastbench-demo
pastbench mine && pastbench validate
pastbench run --agent careful && pastbench run --agent hasty
pastbench report
```

To install it for your own projects:

```sh
pip install git+https://github.com/claude4820-bit/pastbench
```

## Use it on your project

```sh
cd your-repo
pastbench init                 # writes pastbench.toml; set your test command and agents
pastbench mine --scan 1000     # find candidate tasks in the last 1000 commits
pastbench validate --jobs 4    # keep only tasks whose tests fail before and pass after
pastbench tasks                # what was kept, and why the rest were dropped
pastbench show <task-id>       # the files, test command and prompt for one task
pastbench run --agent codex --repeats 3
pastbench report --out report.md
```

A minimal `pastbench.toml`:

```toml
[project]
setup = "python -m pip install -e ."       # optional, runs in every fresh copy
test  = "python -m pytest -q {tests}"       # {tests} = the fix's test files

[agents.codex]
command = "codex exec -s workspace-write --skip-git-repo-check --ephemeral -C {workdir} - < {prompt_file}"
timeout = 1800
```

Every key is described in [docs/how-it-works.md](docs/how-it-works.md#configuration-reference).

## Three questions it answers

**Did my AGENTS.md change help?** Make two agent entries that copy a
different `AGENTS.md` into `{workdir}` before starting the agent, run both,
and read the paired comparison. Example in [docs/agents.md](docs/agents.md#comparing-variations-of-one-agent).

**Which model or agent should our team use?** Add one entry per model or
tool, run them on the same tasks with `--repeats 3`, and compare.

**Is my benchmark big enough?**

```text
$ pastbench plan --baseline 0.3 --target 0.45
About 166 tasks are needed to tell 30% from 45% (paired McNemar test, 80% power, 5% level).
```

## How it compares

| | Public benchmarks (for example SWE-bench) | Hand-written evals | pastbench |
|---|---|---|---|
| Tasks come from | Other people's projects | You write each one | Your own git history |
| Measures your codebase | No | Yes | Yes |
| Effort to get 50 tasks | None, but not your code | Hours to days of writing | No writing; machine time to validate |
| Built-in significance tests | Usually not | Rarely | Yes, paired by task |

pastbench is not a replacement for public benchmarks. It answers a
different question: how agents do on *your* project.

## Safety

Agents run code, and so does your test command, on many past versions of
your project. Run pastbench in a container or VM unless you would run the
agent unattended in your own shell. Each task gets its own temporary
directory, but that is not a sandbox. See [SECURITY.md](SECURITY.md).

## Limits

- Only commits that change tests and source together become tasks.
- Prompts come from commit messages, which are often short. Write a better
  prompt for any task in its `prompt` field in `tasks.jsonl`.
- Tests that need services or a slow build make validation slow; use
  `setup` and raise `test_timeout`.
- If your repository is public, a model may have seen a fix in training.
  Newer commits are less likely to be affected.
- This is version 0.1: tested in CI on toy repositories, not yet on many
  real projects. Reports of what breaks are very welcome.

## Documentation

- [How it works](docs/how-it-works.md): the pipeline, the files it writes, every config key
- [Statistics](docs/statistics.md): what each number means, with references
- [Agent recipes](docs/agents.md): Codex and others, plus A/B patterns
- [Roadmap](ROADMAP.md) and [changelog](CHANGELOG.md)

## Contributing

Bug reports from real repositories, agent recipes and test-file patterns for
more languages help most. Start with [CONTRIBUTING.md](CONTRIBUTING.md) or
an issue labelled `good first issue`.

## License

[Apache License 2.0](LICENSE).
