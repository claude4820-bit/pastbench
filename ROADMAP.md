# Roadmap

pastbench 0.1 does the core loop: mine, validate, run, report. These are the
next things planned, roughly in order. Ideas and votes are welcome in the
issues.

## Next (0.2)

- **Better prompts from pull requests and issues.** When a fix came in
  through a pull request that links an issue, use the issue text as the
  prompt instead of the commit message (optional, via the `gh` CLI).
- **Container runner.** A built-in way to run each task inside Docker or
  Podman, so agents never touch the host.
- **Cost and token columns.** Let an agent write a small JSON file with its
  token use and cost, and show it in the report.
- **Publish to PyPI** so `pipx install pastbench` works.

## Later

- **GitHub Action** that runs a fixed task set on a schedule or on changes to
  `AGENTS.md`, and comments the paired comparison.
- **HTML report** with per-task results and links to each diff.
- **Flaky test detection** during validation: run the after-fix tests a few
  times and drop tasks that do not pass every time.
- **More languages out of the box:** test-file patterns and example
  configs for JavaScript, Go, Rust and Java projects.
- **Task difficulty**: how many lines the real fix changed, shown next to
  each task's pass rate.

## Not planned

- A public leaderboard. pastbench is for answering questions about your own
  project, where a leaderboard would mean little.
