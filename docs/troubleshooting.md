# Troubleshooting

This guide covers common problems when using pastbench to test coding agents against past bug fixes in a repository.

## No suitable past bug fixes are found

Confirm that you are pointing pastbench at the intended repository and that the history you expect is present locally. A shallow clone, or mining limits that exclude the relevant commits, can leave too few tasks. The options that limit mining are `--scan`, `--rev` and `--match`, so check whether any of them is excluding the commits you expect. Start with a repository that has clear bug fix commits and associated tests.

## A task cannot be reproduced

You do not need to run a task's tests by hand, because `pastbench validate` already does that. Missing dependencies, generated files, environment variables, or services can make an old revision fail for reasons unrelated to the bug. Record any setup steps that the revision needs.

## The agent cannot run or times out

Confirm that the agent command works outside pastbench and that any required credentials are available to the process. Reduce the run to one task, check time limits, and inspect the captured output for prompts that wait for interactive input.

## Results vary between runs

Coding agents and test suites can both be nondeterministic. Repeat the same task, keep the repository revision and configuration fixed, and look for flaky tests, timing assumptions, shared state, or network access. Report the number of runs alongside any success rate.

## Statistics look misleading

Check how many tasks were included, how many were excluded, and why. A high success rate over very few tasks is weak evidence. Keep failed setup and timeout tasks visible rather than silently removing them from the denominator.

## Python or dependency errors

Confirm your Python version and install pastbench in a clean virtual environment. Check `pyproject.toml` for project requirements. If an error mentions a missing module, verify that you are running the interpreter from the environment where pastbench was installed.

## Reporting a problem

Search existing issues before opening a new one. Include your operating system, Python version, pastbench version or commit, the exact command, a minimal repository example if possible, the full error output, and the result you expected. Remove credentials and private repository details before sharing logs.
