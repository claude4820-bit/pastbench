# How pastbench works

pastbench turns your project's history into a benchmark in four steps.

## 1. Mine

`pastbench mine` walks back from `--rev` (default `HEAD`) through up to
`--scan` non-merge commits and keeps each one that changes at least one
**test file** and at least one **source file**.

- A file counts as a test if it matches one of the test patterns
  (`tests/*`, `test_*.py`, `*_test.go`, `*.test.ts`, `*Test.java`,
  `*_spec.rb` and more; see `DEFAULT_TEST_PATTERNS` in
  [`mine.py`](../src/pastbench/mine.py)). Replace them with
  `--test-pattern` (repeatable).
- Docs, changelogs, lock files and CI config never count as source.
- Commits that touch more than `--max-source-files` source files (default
  8) are skipped: big refactors make poor tasks.
- The commit message is **not** filtered by default. Many real fixes are
  titled "catch OSError on Windows" rather than "fix ...". Use
  `--fix-words` or `--match REGEX` if you want a filter.

Each task is one line in `tasks.jsonl`:

```json
{"id": "3c7732c729", "commit": "3c7732c7...", "parent": "a1b2c3...",
 "subject": "add() gives the wrong answer", "body": "",
 "source_files": ["mathlib.py"], "test_files": ["tests/test_add.py"],
 "deleted_test_files": [], "status": "unvalidated", "note": "", "prompt": ""}
```

## 2. Validate

`pastbench validate` checks each task twice, each time in a fresh copy:

1. The code **before** the fix, with the fix's test files dropped in. The
   tests must **fail**. If they pass, they do not check the change
   (`passes-before-fix`).
2. The code **after** the fix. The tests must **pass**. If they fail, the
   tests are flaky or need setup (`fails-after-fix`).

Only `valid` tasks are run by default. `pastbench tasks` lists every task
with its status, and `pastbench show TASK` prints one task in full.

## 3. Run

For every valid task and every repeat, `pastbench run --agent NAME`:

1. Exports the files of the commit **before** the fix into a new temporary
   directory with `git archive`, and makes that directory a fresh git
   repository with a single commit. No history is copied, so the agent
   cannot find the real fix with `git log`.
2. Runs `setup` if you set one, then commits its output so it is not
   counted as the agent's change.
3. Writes the prompt to a file and runs the agent command inside the copy,
   with a timeout that kills the whole process tree.
4. Records the agent's diff and whether it edited any of the hidden test
   files.
5. Writes the fix's test files back exactly as they were committed (and
   deletes any the fix deleted), so changes the agent made to tests cannot
   help it, then runs the test command. Exit code 0 is a pass.

Each run is appended to `results/<agent>.jsonl` as soon as it finishes. If
a run is interrupted, running the same command again skips finished runs.
`--keep` keeps the temporary copies, with `prompt.md`, `agent-output.txt`
and `test-output.txt`, so you can see what happened.

## 4. Report

`pastbench report` reads every results file. See
[statistics.md](statistics.md) for exactly what it computes.

## Configuration reference

| Key | Where | Meaning |
|---|---|---|
| `repo` | `[project]` | Path to the git repository (default `.`) |
| `tasks` | `[project]` | Tasks file (default `pastbench/tasks.jsonl`) |
| `results` | `[project]` | Folder for results (default `pastbench/results`) |
| `setup` | `[project]` | Shell command run first in every fresh copy |
| `test` | `[project]` | Test command; `{tests}` becomes the fix's test files |
| `test_timeout` | `[project]` | Seconds for setup and for each test run (default 600) |
| `prompt` | `[project]` | Prompt template; `{subject}`, `{body}`, `{task_id}` |
| `command` | `[agents.NAME]` | Shell command; `{workdir}`, `{prompt_file}`, `{task_id}` |
| `timeout` | `[agents.NAME]` | Seconds before the agent is stopped (default 1800) |
| `env` | `[agents.NAME]` | Extra environment variables for the agent |

Paths are relative to the config file. Placeholder values are quoted for
your shell. A task's own `prompt` field, if you fill it in by hand,
replaces the template for that task.
