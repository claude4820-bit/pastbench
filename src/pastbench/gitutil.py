"""Small, dependency-free helpers around the git command line."""

from __future__ import annotations

import io
import os
import subprocess
import tarfile
from dataclasses import dataclass
from pathlib import Path


class GitError(RuntimeError):
    """A git command failed."""


def git(repo: str | os.PathLike, *args: str, input: bytes | None = None) -> bytes:
    """Run ``git -C repo args...`` and return stdout as bytes."""
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        input=input,
        capture_output=True,
    )
    if proc.returncode != 0:
        msg = proc.stderr.decode("utf-8", "replace").strip()
        raise GitError(f"git {' '.join(args)} failed: {msg}")
    return proc.stdout


def git_text(repo: str | os.PathLike, *args: str) -> str:
    return git(repo, *args).decode("utf-8", "replace")


@dataclass(frozen=True)
class Change:
    status: str  # "A", "M", "D" (renames are split into D + A)
    path: str


def list_commits(repo: str | os.PathLike, rev: str = "HEAD", limit: int | None = None) -> list[str]:
    """Non-merge commits reachable from ``rev``, newest first."""
    args = ["rev-list", "--no-merges"]
    if limit:
        args.append(f"--max-count={limit}")
    args.append(rev)
    return git_text(repo, *args).split()


def commit_info(repo: str | os.PathLike, sha: str) -> tuple[list[str], str, str]:
    """Return (parents, subject, body) of a commit."""
    raw = git_text(repo, "log", "-1", "--format=%P%x00%s%x00%b", sha)
    parents, subject, body = (raw.split("\x00") + ["", "", ""])[:3]
    return parents.split(), subject.strip(), body.strip()


def changed_files(repo: str | os.PathLike, sha: str) -> list[Change]:
    """Files changed by ``sha`` against its first parent."""
    raw = git(repo, "show", "--format=", "--name-status", "--no-renames", "-z", sha)
    parts = [p.decode("utf-8", "surrogateescape") for p in raw.split(b"\x00") if p]
    out = []
    for status, path in zip(parts[0::2], parts[1::2]):
        out.append(Change(status[0], path))
    return out


def source_line_counts(repo: str | os.PathLike, sha: str, paths: list[str]) -> tuple[int, int]:
    """Count added and removed text lines using the same rename policy as changed_files."""
    raw = git(repo, "show", "--format=", "--numstat", "--no-renames", "-z", sha)
    sources = set(paths)
    added = removed = 0
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        plus, minus, path = entry.split(b"\t", 2)
        if path.decode("utf-8", "surrogateescape") in sources and plus != b"-":
            added += int(plus)
            removed += int(minus)
    return added, removed


def read_file(repo: str | os.PathLike, sha: str, path: str) -> bytes:
    return git(repo, "show", f"{sha}:{path}")


def export_tree(repo: str | os.PathLike, sha: str, dest: str | os.PathLike) -> None:
    """Write the files of ``sha`` into ``dest`` without any git history."""
    data = git(repo, "-c", "core.autocrlf=false", "archive", "--format=tar", sha)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")


_IDENTITY = [
    "-c", "user.name=pastbench",
    "-c", "user.email=pastbench@example.invalid",
    "-c", "commit.gpgsign=false",
    "-c", "core.autocrlf=false",
]


def init_snapshot(workdir: str | os.PathLike) -> None:
    """Make ``workdir`` a fresh one-commit repository so agents can use git and
    so the change they make can be diffed. No history from the source repo is
    copied, so the future fix cannot leak in."""
    git(workdir, *_IDENTITY, "init", "-q")
    git(workdir, "config", "core.autocrlf", "false")
    commit_all(workdir, "pastbench base")


def commit_all(workdir: str | os.PathLike, message: str) -> None:
    git(workdir, "add", "-A")
    git(workdir, *_IDENTITY, "commit", "-q", "--allow-empty", "-m", message)


def workdir_diff(workdir: str | os.PathLike) -> str:
    """Everything the agent changed in ``workdir`` since the base commit,
    including new files."""
    git(workdir, "add", "-A")
    return git_text(workdir, "diff", "--cached", "--no-color", "HEAD")
