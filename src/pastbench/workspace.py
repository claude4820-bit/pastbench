"""Fresh working copies of a repository at a past commit, and running commands in them."""

from __future__ import annotations

import os
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from . import gitutil
from .mine import Task

OUTPUT_LIMIT = 20_000  # characters of output kept per command


def quote(arg: str) -> str:
    if os.name == "nt":
        return subprocess.list2cmdline([arg])
    return shlex.quote(arg)


def fill(template: str, **values: str | list[str]) -> str:
    """Replace ``{name}`` placeholders, quoting each value for the shell.
    A list becomes several quoted words. Unknown ``{...}`` stays as it is."""
    out = template
    for key, value in values.items():
        if isinstance(value, list):
            text = " ".join(quote(v) for v in value)
        else:
            text = quote(value)
        out = out.replace("{" + key + "}", text)
    return out


@dataclass
class CommandResult:
    exit_code: int | None  # None if it timed out
    seconds: float
    output: str
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.exit_code == 0


def _trim(text: str) -> str:
    if len(text) <= OUTPUT_LIMIT:
        return text
    half = OUTPUT_LIMIT // 2
    return text[:half] + "\n... [output cut] ...\n" + text[-half:]


def run_shell(command: str, cwd: str | os.PathLike, timeout: float,
              env: dict[str, str] | None = None) -> CommandResult:
    """Run ``command`` through the shell, killing the whole process tree on timeout."""
    full_env = {**os.environ, **(env or {})}
    kwargs: dict = {}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    start = time.monotonic()
    proc = subprocess.Popen(
        command, shell=True, cwd=str(cwd), env=full_env,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        **kwargs,
    )
    try:
        out, _ = proc.communicate(timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        out, _ = proc.communicate()
        timed_out = True
    seconds = time.monotonic() - start
    text = _trim(out.decode("utf-8", "replace") if out else "")
    return CommandResult(None if timed_out else proc.returncode, seconds, text, timed_out)


def _kill_tree(proc: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


class Workspace:
    """A temporary directory holding the repo's files at one commit, with no history."""

    def __init__(self, repo: Path, sha: str, base_dir: str | None = None, keep: bool = False):
        self.repo = repo
        self.sha = sha
        self.keep = keep
        self.root = Path(tempfile.mkdtemp(prefix="pastbench-", dir=base_dir))
        self.path = self.root / "repo"
        gitutil.export_tree(repo, sha, self.path)
        gitutil.init_snapshot(self.path)

    def apply_tests(self, task: Task) -> None:
        """Put the test files exactly as they were right after the fix."""
        for rel in task.test_files:
            dest = self.path / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(gitutil.read_file(self.repo, task.commit, rel))
        for rel in task.deleted_test_files:
            (self.path / rel).unlink(missing_ok=True)

    def run(self, command: str, timeout: float, env: dict[str, str] | None = None) -> CommandResult:
        return run_shell(command, self.path, timeout, env)

    def close(self) -> None:
        if not self.keep:
            shutil.rmtree(self.root, ignore_errors=True)

    def __enter__(self) -> "Workspace":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def python_command() -> str:
    """The running Python, quoted for the shell (handy in tests and examples)."""
    return quote(sys.executable)
