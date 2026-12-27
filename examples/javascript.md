# JavaScript and TypeScript projects

This example shows a complete `pastbench.toml` for a JavaScript or TypeScript repository, plus the test patterns that keep task mining focused on bug fixes with tests.

## Example config

Save this as `pastbench.toml` in the root of the target repository:

```toml
[project]
setup = "npm ci"
test = "npx jest {tests} --runInBand"
```

The `{tests}` placeholder is replaced with the test files mined for each task. The setup command runs once in each fresh worktree, so use the install command that matches your lockfile: `npm ci` for npm, `pnpm install --frozen-lockfile` for pnpm, or `yarn install --frozen-lockfile` for Yarn.

Swap the test command for the runner the project already uses:

| Runner | `test` |
| --- | --- |
| Jest | `npx jest {tests} --runInBand` |
| Vitest | `npx vitest run {tests}` |
| Node test runner | `node --test {tests}` |

Use a command that runs once and exits with a status code. A watch mode command never finishes, so pass the flag that makes the runner run once, such as `vitest run` instead of plain `vitest`.

## Test patterns

By default, pastbench treats files matching patterns such as `*.test.js`, `*.test.ts`, `*.test.jsx`, `*.test.tsx`, `*.spec.js` and `*.spec.ts`, plus anything under `test/`, `tests/` or `__tests__/`, as tests. That covers colocated tests like `src/format.test.ts` with no extra configuration. The defaults do not include `*.spec.jsx` or `*.spec.tsx`.

If your tests use other names, pass one `--test-pattern` flag per pattern when mining. The flags replace the defaults, so list every pattern you need:

```bash
pastbench mine --limit 30 \
  --test-pattern '*.test.ts' \
  --test-pattern '*.spec.ts' \
  --test-pattern '*.spec.tsx'
```

Patterns are matched against the whole path, and `*` also matches `/`, so `*.spec.tsx` finds spec files in any folder.

Keep the patterns in step with your layout:

- Colocated tests: the defaults already cover `*.test.ts` and `*.test.tsx` files. Add `*.spec.tsx` (and the defaults you still want) if you use that name.
- A top level test folder: `tests/` and `test/` are covered by default.
- Snapshot files: leave `__snapshots__` out of the patterns. A snapshot update on its own rarely proves a bug fix, and snapshot files are not runnable tests for the `{tests}` placeholder.

## Monorepos

Commands run in a worktree of the whole repository. In a monorepo, scope the setup and test commands to one package and pass test patterns for that package:

```toml
# pastbench.api.toml
[project]
tasks = "pastbench/api/tasks.jsonl"
results = "pastbench/api/results"
setup = "npm ci"
test = "npx jest {tests} --runInBand --config packages/api/jest.config.js"
```

```bash
pastbench -c pastbench.api.toml mine --limit 30 --test-pattern 'packages/api/*.test.ts'
```

Mining one package at a time keeps each test run short and makes it clear which part of the repo a result covers. Repeat with a separate config and patterns per package rather than widening the patterns to the whole workspace.

## Checking the config

Mine a small set first and inspect what was picked before a full run:

```bash
pastbench mine --limit 5
pastbench tasks
pastbench show <task-id>     # the files, test command and prompt for one task
pastbench validate
```

`pastbench validate` keeps only tasks whose tests fail before the fix and pass after it, so it also shows whether your `setup` and `test` commands work.

If no tasks are mined, check that recent fix commits change both source files and a test file matched by the default patterns or your `--test-pattern` flags.
