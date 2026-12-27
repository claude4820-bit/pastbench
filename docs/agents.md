# Agent recipes

An agent in pastbench is any shell command. It runs inside a fresh copy of
your code (`{workdir}`), reads its instructions from `{prompt_file}`, edits
files and exits. pastbench does the rest.

**Run agents in a container or VM.** They execute code, and some recipes
below turn off confirmation prompts so the agent can work unattended.

Flags change between versions, so check each tool's `--help` before you
rely on a recipe. Recipes marked *checked* were read from the tool's source
or docs when this page was written; the others are starting points. A
working recipe for your favourite agent, with its version, is a very welcome
contribution (there is an issue template for it).

## Codex CLI (checked)

```toml
[agents.codex]
command = "codex exec -s workspace-write --skip-git-repo-check --ephemeral -C {workdir} - < {prompt_file}"
timeout = 1800
```

- `-` makes `codex exec` read the prompt from standard input.
- `-s workspace-write` lets it edit files in the working directory.
- `--skip-git-repo-check` and `--ephemeral` avoid touching your usual
  Codex setup; `-C` sets the working root.
- Add `-m MODEL` to pin a model, and keep one agent entry per model you
  want to compare.

## Claude Code (starting point)

```toml
[agents.claude-code]
command = "claude -p --permission-mode acceptEdits < {prompt_file}"
timeout = 1800
```

## Aider (starting point)

```toml
[agents.aider]
command = "aider --yes-always --no-auto-commits --message-file {prompt_file}"
timeout = 1800
```

## Your own script

```toml
[agents.mine]
command = "python /path/to/my_agent.py {workdir} {prompt_file}"
timeout = 900
```

The script gets the working copy and the prompt file as arguments. Whatever
files it leaves behind are what gets tested. Its exit code is recorded but
does not decide the result; only the hidden tests do.

## Comparing variations of one agent

The command can do anything before it starts the agent, which makes A/B
tests easy:

```toml
# Does a new AGENTS.md help?
[agents.agents-md-old]
command = "cp /abs/path/AGENTS.old.md {workdir}/AGENTS.md && codex exec -s workspace-write --skip-git-repo-check --ephemeral -C {workdir} - < {prompt_file}"

[agents.agents-md-new]
command = "cp /abs/path/AGENTS.new.md {workdir}/AGENTS.md && codex exec -s workspace-write --skip-git-repo-check --ephemeral -C {workdir} - < {prompt_file}"
```

Use absolute paths: the command runs inside `{workdir}`. Run both with the
same `--repeats`, then `pastbench report` compares them task by task.

## Example configs

For a JavaScript or TypeScript project that uses Vitest, start from
[`examples/configs/node-vitest.toml`](../examples/configs/node-vitest.toml).
It installs with `npm ci` and runs only the test files from the fix commit
with `npx vitest run {tests}`. Copy it to `pastbench.toml` and change the
setup command for your lockfile. [`examples/javascript.md`](../examples/javascript.md)
covers Jest, the Node test runner, test patterns and monorepos.
