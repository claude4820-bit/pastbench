"""Find past commits that make good agent tasks.

A good task is a commit that changes source code *and* tests together: the
tests it adds or edits say what "fixed" means, and the source change is what
an agent has to come up with on its own.
"""

from __future__ import annotations

import fnmatch
import re
from dataclasses import asdict, dataclass, field

from . import gitutil

DEFAULT_TEST_PATTERNS = [
    "test/*", "tests/*", "*/test/*", "*/tests/*",
    "__tests__/*", "*/__tests__/*", "spec/*", "*/spec/*",
    "test_*.py", "*/test_*.py", "*_test.py",
    "*_test.go", "*.test.js", "*.test.ts", "*.test.jsx", "*.test.tsx",
    "*.spec.js", "*.spec.ts", "*Test.java", "*Tests.java", "*_spec.rb",
    "*_test.rs", "tests.rs", "*/tests.rs",
]

DEFAULT_IGNORE_PATTERNS = [
    "*.md", "*.rst", "*.txt", "docs/*", "doc/*", "*/docs/*",
    "CHANGELOG*", "CHANGES*", "NEWS*", "LICENSE*", "AUTHORS*",
    ".github/*", "*.lock", "package-lock.json", "uv.lock", "poetry.lock",
    ".pre-commit-config.yaml", "tox.ini", "setup.cfg", ".gitignore", ".editorconfig",
]

# A handy --match value. It is not the default: many real fixes are titled
# "catch OSError on Windows" or "don't allow future timestamps", and the
# validation step is what really decides whether a commit is a usable task.
FIX_WORDS = r"\b(fix(e[sd])?|bug|regress\w*|crash\w*|broken|issue|error)\b"


def matches_any(path: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(path, p) for p in patterns)


@dataclass
class Task:
    id: str
    commit: str
    parent: str
    subject: str
    body: str
    source_files: list[str]
    test_files: list[str]  # test files as they are after the fix (added or modified)
    deleted_test_files: list[str] = field(default_factory=list)
    status: str = "unvalidated"
    note: str = ""
    prompt: str = ""  # optional hand-written prompt; replaces the template when set

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        known = {k: d[k] for k in cls.__dataclass_fields__ if k in d}
        return cls(**known)


@dataclass
class MineOptions:
    rev: str = "HEAD"
    scan: int | None = 500
    limit: int | None = None
    match: str | None = None
    max_source_files: int = 8
    test_patterns: list[str] = field(default_factory=lambda: list(DEFAULT_TEST_PATTERNS))
    ignore_patterns: list[str] = field(default_factory=lambda: list(DEFAULT_IGNORE_PATTERNS))


def classify(changes: list[gitutil.Change], opts: MineOptions):
    sources, tests, deleted_tests = [], [], []
    for ch in changes:
        if matches_any(ch.path, opts.test_patterns):
            (deleted_tests if ch.status == "D" else tests).append(ch.path)
        elif not matches_any(ch.path, opts.ignore_patterns):
            sources.append(ch.path)
    return sources, tests, deleted_tests


def mine(repo: str, opts: MineOptions | None = None) -> list[Task]:
    """Return candidate tasks, newest first."""
    opts = opts or MineOptions()
    pattern = re.compile(opts.match, re.IGNORECASE) if opts.match else None
    tasks: list[Task] = []
    for sha in gitutil.list_commits(repo, opts.rev, opts.scan):
        parents, subject, body = gitutil.commit_info(repo, sha)
        if len(parents) != 1:
            continue  # root commit (merges are already excluded)
        if pattern and not pattern.search(f"{subject}\n{body}"):
            continue
        sources, tests, deleted = classify(gitutil.changed_files(repo, sha), opts)
        if not sources or not tests:
            continue
        if len(sources) > opts.max_source_files:
            continue
        tasks.append(Task(
            id=sha[:10], commit=sha, parent=parents[0], subject=subject, body=body,
            source_files=sources, test_files=tests, deleted_test_files=deleted,
        ))
        if opts.limit and len(tasks) >= opts.limit:
            break
    return tasks
