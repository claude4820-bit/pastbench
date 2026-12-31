"""Validate tasks and run agents on them."""

from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable

from . import gitutil
from .config import Agent, Config
from .mine import Task
from .workspace import Workspace, fill

Log = Callable[[str], None]


def _quiet(_: str) -> None:
    pass


# ---------------------------------------------------------------- tasks file

def read_tasks(path: Path) -> list[Task]:
    if not path.exists():
        return []
    tasks = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            tasks.append(Task.from_dict(json.loads(line)))
    return tasks


def write_tasks(path: Path, tasks: Iterable[Task]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(t.to_dict(), ensure_ascii=False) + "\n" for t in tasks)
    path.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- validation

def test_command(cfg: Config, task: Task) -> str:
    return fill(cfg.test, tests=task.test_files)


def validate_task(cfg: Config, task: Task, work_dir: str | None = None, keep: bool = False,
                  after_runs: int = 1) -> Task:
    """A task is valid when the fix's tests fail on the code before the fix
    and pass every time on the code after it. Anything else cannot tell a good change
    from a bad one."""
    if after_runs < 1:
        raise ValueError("after_runs must be positive")
    try:
        with Workspace(cfg.repo, task.parent, work_dir, keep) as before:
            if cfg.setup:
                r = before.run(cfg.setup, cfg.test_timeout)
                if not r.ok:
                    return _mark(task, "setup-failed", r.output)
            before.apply_tests(task)
            r = before.run(test_command(cfg, task), cfg.test_timeout)
            if r.ok:
                return _mark(task, "passes-before-fix",
                             "the tests already pass without the fix, so they check nothing")
        with Workspace(cfg.repo, task.commit, work_dir, keep) as after:
            if cfg.setup:
                r = after.run(cfg.setup, cfg.test_timeout)
                if not r.ok:
                    return _mark(task, "setup-failed", r.output)
            command = test_command(cfg, task)
            passed = sum(after.run(command, cfg.test_timeout).ok for _ in range(after_runs))
            if passed != after_runs:
                if after_runs > 1:
                    return _mark(task, "flaky", f"{passed}/{after_runs} after-fix runs passed")
                return _mark(task, "fails-after-fix",
                             "the tests fail even with the real fix (flaky, or need setup)")
    except Exception as e:  # keep going on one broken commit
        return _mark(task, "error", str(e))
    return _mark(task, "valid", "")


def _mark(task: Task, status: str, note: str) -> Task:
    task.status = status
    task.note = note[-500:]
    return task


def validate(cfg: Config, tasks: list[Task], jobs: int = 1, work_dir: str | None = None,
             keep: bool = False, log: Log = _quiet, after_runs: int = 1) -> list[Task]:
    def one(t: Task) -> Task:
        out = validate_task(cfg, t, work_dir, keep, after_runs=after_runs)
        log(f"{t.id}  {out.status}")
        return out

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        return list(pool.map(one, tasks))


# ---------------------------------------------------------------- agent runs

@dataclass
class RunResult:
    task: str
    agent: str
    repeat: int
    passed: bool
    agent_exit_code: int | None
    agent_timed_out: bool
    agent_seconds: float
    test_exit_code: int | None
    touched_tests: bool
    diff_lines: int
    started: str
    note: str = ""


def render_prompt(cfg: Config, task: Task) -> str:
    if task.prompt:
        return task.prompt
    return (cfg.prompt
            .replace("{subject}", task.subject)
            .replace("{body}", task.body)
            .replace("{task_id}", task.id))


def run_one(cfg: Config, agent: Agent, task: Task, repeat: int,
            work_dir: str | None = None, keep: bool = False) -> RunResult:
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with Workspace(cfg.repo, task.parent, work_dir, keep) as ws:
        if cfg.setup:
            r = ws.run(cfg.setup, cfg.test_timeout)
            if not r.ok:
                return RunResult(task.id, agent.name, repeat, False, None, False, 0.0,
                                 None, False, 0, started, "setup failed")
            gitutil.commit_all(ws.path, "pastbench setup")
        prompt_file = ws.root / "prompt.md"
        prompt_file.write_text(render_prompt(cfg, task), encoding="utf-8")
        cmd = fill(agent.command, workdir=str(ws.path), prompt_file=str(prompt_file),
                   task_id=task.id)
        a = ws.run(cmd, agent.timeout, agent.env)
        (ws.root / "agent-output.txt").write_text(a.output, encoding="utf-8")

        diff = gitutil.workdir_diff(ws.path)
        changed = gitutil.git_text(ws.path, "diff", "--cached", "--name-only", "HEAD").split("\n")
        hidden = set(task.test_files) | set(task.deleted_test_files)
        touched = any(p in hidden for p in changed if p)

        ws.apply_tests(task)
        t = ws.run(test_command(cfg, task), cfg.test_timeout)
        (ws.root / "test-output.txt").write_text(t.output, encoding="utf-8")
        note = f"kept at {ws.root}" if keep else ""
        return RunResult(
            task=task.id, agent=agent.name, repeat=repeat, passed=t.ok,
            agent_exit_code=a.exit_code, agent_timed_out=a.timed_out,
            agent_seconds=round(a.seconds, 2), test_exit_code=t.exit_code,
            touched_tests=touched, diff_lines=_count_changed_lines(diff),
            started=started, note=note,
        )


def _count_changed_lines(diff: str) -> int:
    n = 0
    for line in diff.splitlines():
        if (line.startswith("+") or line.startswith("-")) and not line.startswith(("+++", "---")):
            n += 1
    return n


def results_path(cfg: Config, agent: str) -> Path:
    return cfg.results / f"{agent}.jsonl"


def read_results(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def run_agent(cfg: Config, agent: Agent, tasks: list[Task], repeats: int = 1, jobs: int = 1,
              work_dir: str | None = None, keep: bool = False, log: Log = _quiet) -> list[RunResult]:
    """Run ``agent`` ``repeats`` times on each task. Runs already in the
    results file are skipped, so an interrupted run can be picked up again."""
    out_path = results_path(cfg, agent.name)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["task"], r["repeat"]) for r in read_results(out_path)}
    todo = [(t, i) for t in tasks for i in range(repeats) if (t.id, i) not in done]
    lock = threading.Lock()
    results: list[RunResult] = []

    def one(item: tuple[Task, int]) -> RunResult:
        task, i = item
        try:
            res = run_one(cfg, agent, task, i, work_dir, keep)
        except Exception as e:
            res = RunResult(task.id, agent.name, i, False, None, False, 0.0, None, False, 0,
                            datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            f"error: {e}")
        with lock:
            with out_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(asdict(res)) + "\n")
            results.append(res)
        mark = "pass" if res.passed else "FAIL"
        extra = " (agent timed out)" if res.agent_timed_out else ""
        log(f"{agent.name}  {task.id}  run {i + 1}  {mark}{extra}")
        return res

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        list(pool.map(one, todo))
    return results
