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

By default, pastbench treats files matching patterns such as `*.test.js`, `*.test.ts`, `*.spec.js` and `*.spec.ts` as tests. That covers colocated tests like `src/format.test.ts` with no extra configuration.

If your tests live somewhere else, pass one `--test-pattern` flag per pattern when mining:

```bash
pastbench mine --repo . --max 30 \
  --test-pattern 'tests/**/*.test.ts' \
  --test-pattern 'src/**/*.spec.tsx'
```

Keep the patterns in step with your layout:

- Colocated tests: the defaults already cover `*.test.ts` and `*.spec.tsx` files.
- A top level test folder: add a pattern such as `tests/**/*.ts`.
- Snapshot files: leave `__snapshots__` out of the patterns. A snapshot update on its own rarely proves a bug fix, and snapshot files are not runnable tests for the `{tests}` placeholder.

## Monorepos

Commands run in a worktree of the whole repository. In a monorepo, scope the setup and test commands to one package and pass test patterns for that package:

```toml
[project]
setup = "npm ci"
test = "npx jest {tests} --runInBand --config packages/api/jest.config.js"
```

```bash
pastbench mine --repo . --max 30 --test-pattern 'packages/api/**/*.test.ts'
```

Mining one package at a time keeps each test run short and makes it clear which part of the repo a result covers. Repeat with a separate config and patterns per package rather than widening the patterns to the whole workspace.

## Checking the config

Mine a small set first and inspect what was picked before a full run:

```bash
pastbench mine --repo . --max 5
pastbench run --repo . --agent claude-code --dry-run
```

If no tasks are mined, check that recent fix commits change both source files and a test file matched by the default patterns or your `--test-pattern` flags.
