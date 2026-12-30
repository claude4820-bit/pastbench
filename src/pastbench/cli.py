"""Command line interface: pastbench init | mine | validate | tasks | show | run | report | plan."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__, config, gitutil, report, runner, stats
from .mine import FIX_WORDS, MineOptions, mine


def _log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _load(args) -> config.Config:
    return config.load(args.config)


def cmd_init(args) -> int:
    path = Path(args.config)
    if path.exists() and not args.force:
        _log(f"{path} already exists (use --force to replace it)")
        return 1
    path.write_text(config.STARTER_CONFIG, encoding="utf-8")
    _log(f"wrote {path}. Edit the test command and agents, then run `pastbench mine`.")
    return 0


def cmd_mine(args) -> int:
    cfg = _load(args)
    opts = MineOptions(rev=args.rev, scan=args.scan or None, limit=args.limit or None,
                       match=FIX_WORDS if args.fix_words else args.match,
                       max_source_files=args.max_source_files)
    if args.test_pattern:
        opts.test_patterns = list(args.test_pattern)
    tasks = mine(str(cfg.repo), opts)
    runner.write_tasks(cfg.tasks, tasks)
    _log(f"found {len(tasks)} candidate tasks; wrote {cfg.tasks}")
    _log("next: `pastbench validate` keeps only tasks whose tests fail before the fix and pass after")
    return 0


def _selected(cfg: config.Config, args, only_valid: bool) -> list:
    tasks = runner.read_tasks(cfg.tasks)
    if not tasks:
        raise config.ConfigError(f"no tasks in {cfg.tasks}; run `pastbench mine` first")
    if getattr(args, "task", None):
        wanted = set(args.task)
        tasks = [t for t in tasks if t.id in wanted or t.commit in wanted]
    if only_valid:
        tasks = [t for t in tasks if t.status == "valid"]
    if getattr(args, "limit", None):
        tasks = tasks[: args.limit]
    return tasks


def _positive_int(value: str) -> int:
    count = int(value)
    if count < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return count


def cmd_validate(args) -> int:
    cfg = _load(args)
    all_tasks = runner.read_tasks(cfg.tasks)
    todo = _selected(cfg, args, only_valid=False)
    if not args.recheck:
        todo = [t for t in todo if t.status == "unvalidated"]
    results = runner.validate(cfg, todo, args.jobs, args.work_dir, args.keep, _log,
                              after_runs=args.after_runs)
    checked = {t.id: t for t in results}
    merged = [checked.get(t.id, t) for t in all_tasks]
    runner.write_tasks(cfg.tasks, merged)
    valid = sum(1 for t in merged if t.status == "valid")
    _log(f"{valid} of {len(merged)} tasks are valid")
    return 0


def cmd_tasks(args) -> int:
    cfg = _load(args)
    for t in runner.read_tasks(cfg.tasks):
        if args.status and t.status not in args.status:
            continue
        print(f"{t.id}  {t.status:<18} {t.subject[:70]}")
    return 0


def cmd_show(args) -> int:
    cfg = _load(args)
    for t in runner.read_tasks(cfg.tasks):
        if args.task in (t.id, t.commit):
            print(f"Task {t.id}  ({t.status})")
            print(f"Commit:       {t.commit}")
            print(f"Starts from:  {t.parent}")
            print(f"Source files: {', '.join(t.source_files)}")
            count = len(t.source_files)
            try:
                added, removed = gitutil.source_line_counts(cfg.repo, t.commit, t.source_files)
            except gitutil.GitError as exc:
                _log(f"Real fix size unavailable: {exc}")
            else:
                files = "file" if count == 1 else "files"
                print(f"Real fix:     {count} {files}, +{added} / -{removed} lines")
            print(f"Hidden tests: {', '.join(t.test_files)}")
            if t.deleted_test_files:
                print(f"Removed tests: {', '.join(t.deleted_test_files)}")
            if t.note:
                print(f"Note:         {t.note}")
            print(f"Test command: {runner.test_command(cfg, t)}")
            print("\nPrompt the agent gets:\n")
            print(runner.render_prompt(cfg, t))
            return 0
    _log(f"no task {args.task!r} in {cfg.tasks}")
    return 2


def cmd_run(args) -> int:
    cfg = _load(args)
    agent = cfg.agent(args.agent)
    tasks = _selected(cfg, args, only_valid=not args.unvalidated)
    if not tasks:
        _log("no valid tasks to run; run `pastbench validate` first (or pass --unvalidated)")
        return 1
    res = runner.run_agent(cfg, agent, tasks, args.repeats, args.jobs, args.work_dir, args.keep, _log)
    passed = sum(r.passed for r in res)
    _log(f"{passed} of {len(res)} new runs passed; results in {runner.results_path(cfg, agent.name)}")
    return 0


def cmd_report(args) -> int:
    cfg = _load(args)
    results = {}
    for path in sorted(cfg.results.glob("*.jsonl")):
        if args.agent and path.stem not in args.agent:
            continue
        results[path.stem] = runner.read_results(path)
    rep = report.build(results)
    text = report.to_json(rep) if args.json else report.to_markdown(rep)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        _log(f"wrote {args.out}")
    else:
        print(text)
    return 0


def cmd_plan(args) -> int:
    try:
        n = stats.tasks_needed(args.baseline, args.target, args.alpha, args.power, args.discordant)
    except ValueError as e:
        _log(f"error: {e}")
        return 2
    print(f"About {n} tasks are needed to tell {args.baseline:.0%} from {args.target:.0%} "
          f"(paired McNemar test, {args.power:.0%} power, {args.alpha:.0%} level).")
    if args.discordant is None:
        print("This assumes the agents succeed independently; similar agents usually need fewer tasks.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pastbench",
        description="Test coding agents on your own repository's past bug fixes.")
    p.add_argument("--version", action="version", version=f"pastbench {__version__}")
    p.add_argument("-c", "--config", default="pastbench.toml", help="config file (default: pastbench.toml)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="write a starter pastbench.toml")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_init)

    s = sub.add_parser("mine", help="find past commits that change source and tests together")
    s.add_argument("--rev", default="HEAD", help="branch or commit to walk back from")
    s.add_argument("--scan", type=int, default=500, help="how many commits to look at (0 = all)")
    s.add_argument("--limit", type=int, default=0, help="stop after this many tasks (0 = no limit)")
    s.add_argument("--match", default=None,
                   help="only keep commits whose message matches this regex")
    s.add_argument("--fix-words", action="store_true",
                   help="only keep commits whose message mentions fix, bug, crash, regression and the like")
    s.add_argument("--max-source-files", type=int, default=8)
    s.add_argument("--test-pattern", action="append",
                   help="glob for test files; repeat to give several (replaces the defaults)")
    s.set_defaults(fn=cmd_mine)

    def common(s, limit=True):
        s.add_argument("--task", action="append", help="only this task id (repeatable)")
        if limit:
            s.add_argument("--limit", type=int, default=0, help="only the first N tasks")
        s.add_argument("--jobs", type=int, default=1, help="run this many at once")
        s.add_argument("--work-dir", default=None, help="where temporary copies go")
        s.add_argument("--keep", action="store_true", help="keep temporary copies for inspection")

    s = sub.add_parser("validate", help="keep tasks whose tests fail before the fix and pass after")
    common(s)
    s.add_argument("--recheck", action="store_true", help="validate tasks again even if already checked")
    s.add_argument("--after-runs", type=_positive_int, default=1, metavar="N",
                   help="require N passing runs after the fix (default: 1)")
    s.set_defaults(fn=cmd_validate)

    s = sub.add_parser("tasks", help="list tasks and their status")
    s.add_argument("--status", action="append", help="show only tasks with this status (repeatable)")
    s.set_defaults(fn=cmd_tasks)

    s = sub.add_parser("show", help="show one task: its files, test command and prompt")
    s.add_argument("task", help="task id or commit")
    s.set_defaults(fn=cmd_show)

    s = sub.add_parser("run", help="run one agent on the valid tasks")
    s.add_argument("--agent", required=True, help="agent name from the config")
    s.add_argument("--repeats", type=int, default=1, help="runs per task (agents are not deterministic)")
    s.add_argument("--unvalidated", action="store_true", help="also run tasks not yet validated")
    common(s)
    s.set_defaults(fn=cmd_run)

    s = sub.add_parser("report", help="summarize results with intervals and paired comparisons")
    s.add_argument("--agent", action="append", help="only these agents")
    s.add_argument("--json", action="store_true")
    s.add_argument("--out", help="write the report to this file instead of the screen")
    s.set_defaults(fn=cmd_report)

    s = sub.add_parser("plan", help="how many tasks you need to tell two pass rates apart")
    s.add_argument("--baseline", type=float, required=True, help="pass rate now, e.g. 0.4")
    s.add_argument("--target", type=float, required=True, help="pass rate you hope to reach, e.g. 0.5")
    s.add_argument("--discordant", type=float, default=None,
                   help="share of tasks where exactly one agent succeeds, if you know it")
    s.add_argument("--alpha", type=float, default=0.05)
    s.add_argument("--power", type=float, default=0.8)
    s.set_defaults(fn=cmd_plan)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except config.ConfigError as e:
        _log(f"error: {e}")
        return 2
    except KeyboardInterrupt:
        _log("stopped; finished runs are saved and will be skipped next time")
        return 130
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    sys.exit(main())
