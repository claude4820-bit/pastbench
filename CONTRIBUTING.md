# Contributing to pastbench

Thanks for helping. pastbench is small on purpose: plain Python 3.11+, the
standard library only, and git on the command line.

## Set up

```sh
git clone https://github.com/claude4820-bit/pastbench
cd pastbench
python -m pip install -e ".[test]"
python -m pytest
```

The tests build throwaway git repositories and use tiny Python scripts as
pretend agents, so they need no API keys and no network.

## What helps most

- **Bug reports from real repositories.** Say what you ran, what you expected
  and what happened. A `tasks.jsonl` line or a small repo that shows the
  problem is ideal. Please remove anything private first.
- **Agent recipes.** A working `[agents.*]` block for a coding agent CLI,
  with the version you tested, is a great first pull request for the README.
- **Test file patterns** for languages and layouts the defaults miss.

## Pull requests

- Keep each pull request to one change, with a test that fails without it.
- Keep the standard-library-only rule. If a change seems to need a
  dependency, open an issue first.
- Statistics changes need a reference (a paper, a textbook section or a
  well-known implementation) and a test against a known value.
- Run `python -m pytest` before you push. CI runs it on Linux, macOS and
  Windows.

By contributing you agree that your work is released under the Apache
License 2.0, the project's license.

## Conduct

Be kind and assume good faith. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
