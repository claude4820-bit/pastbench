# pastbench

Test coding agents on **your own repository's past bug fixes**, and get pass
rates with honest error bars.

Public benchmarks tell you how an agent does on someone else's code. pastbench
answers the question maintainers actually have: *does this agent, model,
prompt or `AGENTS.md` change do better on **my** project?* It turns commits
you already made into tasks, hides the tests that came with each fix, lets
the agent try, and then runs those tests.

```text
$ pastbench report
| Agent   | Tasks | Runs | Pass rate | 95% interval | Agent timeouts | Edited hidden tests | Median agent time |
|---------|------:|-----:|----------:|--------------|---------------:|--------------------:|------------------:|
| careful |     5 |    5 |       80% | 38% to 96%   |              0 |                   0 |              0.0s |
| hasty   |     5 |    5 |       40% | 12% to 77%   |              0 |                   0 |              0.0s |

- careful vs hasty: 80% vs 40% on 5 tasks, difference +40 pts (95% interval +0 pts to +80 pts),
  p = 0.500 (exact McNemar). That is not distinguishable from noise with these tasks.
```

That output, trimmed a little, is from the bundled demo (see [Try it](#try-it-in-a-minute)). It
shows the point of the tool: a 40-point gap on five tasks still is not
evidence. pastbench says so instead of handing you a leaderboard.

## How it works

1. **`mine`** walks your git history for commits that change source files
   *and* test files together. The tests in such a commit say what "fixed"
   means.
2. **`validate`** keeps a task only if those tests **fail** on the code before
   the fix and **pass** on the code after it. Anything else cannot tell a good
   change from a bad one.
3. **`run`** gives each agent a fresh copy of the code as it was *before* the
   fix, with **no git history** (so the future fix cannot leak in), plus a
   prompt built from the commit message. When the agent finishes, pastbench
   puts the fix's tests back exactly as they were, so editing or deleting
   tests cannot help, and runs them.
4. **`report`** gives each agent's pass rate with a 95% interval, compares
   agents **paired by task** (exact McNemar test, or a paired permutation test
   when you use repeats), and tells you the smallest difference your task set
   can reliably detect.

Agents are just shell commands, so anything with a command line works:
Codex CLI, Claude Code, Aider, Gemini CLI, OpenHands, or a script of your own.

## Install

pastbench needs Python 3.11+ and git. It has no Python dependencies.

```sh
pip install git+https://github.com/claude4820-bit/pastbench
```

## Try it in a minute

The demo builds a tiny project with five past bug fixes and two pretend
"agents" (scripts that know some of the answers), so you can see the whole
flow without an API key. It needs `pytest`.

```sh
python examples/demo.py /tmp/pastbench-demo
cd /tmp/pastbench-demo
pastbench mine
pastbench validate
pastbench run --agent careful
pastbench run --agent hasty
pastbench report
```

## Use it on your project

```sh
cd your-repo
pastbench init          # writes pastbench.toml
# edit the test command and the agents in pastbench.toml
pastbench mine --scan 1000
pastbench validate --jobs 4
pastbench tasks         # see what was kept and why the rest were dropped
pastbench run --agent codex --repeats 3
pastbench report
```

A config looks like this:

```toml
[project]
repo = "."
tasks = "pastbench/tasks.jsonl"
results = "pastbench/results"
setup = "python -m pip install -e ."        # runs in each fresh copy first
test = "python -m pytest -q {tests}"         # {tests} = the fix's test files
test_timeout = 600

[agents.codex]
command = "codex exec -s workspace-write --skip-git-repo-check --ephemeral -C {workdir} - < {prompt_file}"
timeout = 1800
```

Placeholders in an agent command: `{workdir}` (the fresh copy, also the
command's working directory), `{prompt_file}` (a file with the prompt) and
`{task_id}`. Values are quoted for your shell. An agent can also set `env`:

```toml
[agents.codex]
command = "..."
env = { CODEX_HOME = "/path/to/a/clean/codex/home" }
```

The Codex flags above come from the `codex exec` source at the time of
writing; run `codex exec --help` to check them for your version.

### Did my AGENTS.md change help?

Make two agents that differ only in the instructions they see, run both, and
let the paired comparison answer:

```toml
[agents.agents-md-old]
command = "cp /path/to/AGENTS.old.md {workdir}/AGENTS.md && codex exec -s workspace-write --skip-git-repo-check --ephemeral -C {workdir} - < {prompt_file}"

[agents.agents-md-new]
command = "cp /path/to/AGENTS.new.md {workdir}/AGENTS.md && codex exec -s workspace-write --skip-git-repo-check --ephemeral -C {workdir} - < {prompt_file}"
```

The same pattern compares models (`-m`), prompts, or entirely different agents.

### How many tasks do I need?

```sh
$ pastbench plan --baseline 0.3 --target 0.45
About 166 tasks are needed to tell 30% from 45% (paired McNemar test, 80% power, 5% level).
```

That assumes the two agents succeed independently. Similar agents usually
agree on most tasks, which means fewer tasks are needed; if you know the
share of tasks where exactly one of them succeeds, pass it with
`--discordant`. Run `--repeats` greater than 1 because agents are not
deterministic; the report then works from each task's share of passing runs.

## What the numbers mean

- **Pass rate** is the average over tasks of the share of runs that passed.
- **95% interval:** with one run per task it is a Wilson score interval; with
  repeats it is a bootstrap over tasks, so repeated runs of the same task are
  not mistaken for independent evidence.
- **Paired comparison:** only tasks both agents ran count. With one run per
  task the p-value is an exact McNemar test on the tasks where they disagree;
  with repeats it is an exact (or, past 16 differing tasks, Monte Carlo)
  sign-flip permutation test on per-task differences.
- **Edited hidden tests** counts runs where the agent changed one of the
  fix's test files. Those edits are thrown away before scoring, but the count
  tells you something about the agent.

## Safety

An agent command runs code on your machine, and so does your test command,
on every past version of your project. Run pastbench inside a container or a
VM unless you would happily run the agent unattended in your own shell. Each
task gets a separate temporary directory, but that is not a sandbox.

## Limits, honestly

- Only commits that change tests and source together become tasks. Projects
  that rarely add tests with their fixes will yield few.
- Prompts come from commit messages, which are often short. You can write a
  better prompt for any task by setting its `prompt` field in `tasks.jsonl`.
- Tests that need a network, a database or a slow build make validation and
  runs slow or flaky. Put the setup in `setup` and raise the timeouts.
- If your repository is public, a model may have seen the fix during
  training. Newer commits are less likely to have leaked that way.
- This is version 0.1. The core flow is tested on Linux, macOS and Windows in
  CI with toy repositories; it has not yet been tried on many real projects.
  Reports of what breaks are very welcome.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bug reports with a small repo or a
`tasks.jsonl` line that shows the problem are the most useful thing you can
send.

## License

Apache License 2.0. See [LICENSE](LICENSE).
