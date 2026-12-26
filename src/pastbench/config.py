"""Load ``pastbench.toml``."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_PROMPT = """\
You are working in a software repository. Make the change described below.

{subject}

{body}

Edit the source code to fix it. Do not edit or add tests: hidden tests will
check your change after you finish.
"""

STARTER_CONFIG = '''\
# pastbench configuration. Paths are relative to this file.

[project]
repo = "."                          # the git repository to mine
tasks = "pastbench/tasks.jsonl"     # where `pastbench mine` writes tasks
results = "pastbench/results"       # one JSONL file per agent goes here

# Runs in a fresh copy of the code before anything else (install deps, build).
# Leave empty if nothing is needed.
setup = ""

# Runs the tests. {tests} becomes the test files the past fix touched.
test = "python -m pytest -q {tests}"
test_timeout = 600                  # seconds

# Optional: the prompt the agent gets. Placeholders: {subject} {body} {task_id}
# prompt = """..."""

# Each agent is a shell command. Placeholders:
#   {workdir}      fresh copy of the repo at the commit before the fix
#   {prompt_file}  a file holding the prompt
#   {task_id}      the task's id
# The command runs inside {workdir}. Agents run code on your machine:
# use a container or VM for anything you would not run yourself.

[agents.codex]
command = "codex exec -s workspace-write --skip-git-repo-check --ephemeral -C {workdir} - < {prompt_file}"
timeout = 1800

# [agents.codex-mini]
# command = "codex exec -m <model> -s workspace-write --skip-git-repo-check --ephemeral -C {workdir} - < {prompt_file}"
# timeout = 1800
'''


class ConfigError(ValueError):
    pass


@dataclass
class Agent:
    name: str
    command: str
    timeout: float = 1800.0
    env: dict[str, str] = field(default_factory=dict)


@dataclass
class Config:
    root: Path
    repo: Path
    tasks: Path
    results: Path
    test: str
    setup: str = ""
    test_timeout: float = 600.0
    prompt: str = DEFAULT_PROMPT
    agents: dict[str, Agent] = field(default_factory=dict)

    def agent(self, name: str) -> Agent:
        try:
            return self.agents[name]
        except KeyError:
            known = ", ".join(sorted(self.agents)) or "none"
            raise ConfigError(f"no agent named {name!r} in the config (known: {known})") from None


def load(path: str | Path) -> Config:
    path = Path(path)
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"{path} not found; run `pastbench init` to make one") from None
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path}: {e}") from None
    root = path.resolve().parent
    proj = data.get("project", {})
    if "test" not in proj:
        raise ConfigError(f"{path}: [project] needs a `test` command")

    def rel(key: str, default: str) -> Path:
        return (root / proj.get(key, default)).resolve()

    agents = {}
    for name, spec in (data.get("agents") or {}).items():
        if not isinstance(spec, dict) or "command" not in spec:
            raise ConfigError(f"{path}: [agents.{name}] needs a `command`")
        env = spec.get("env", {})
        if not all(isinstance(v, str) for v in env.values()):
            raise ConfigError(f"{path}: [agents.{name}].env values must be strings")
        agents[name] = Agent(name, spec["command"], float(spec.get("timeout", 1800)), dict(env))

    return Config(
        root=root,
        repo=rel("repo", "."),
        tasks=rel("tasks", "pastbench/tasks.jsonl"),
        results=rel("results", "pastbench/results"),
        test=proj["test"],
        setup=proj.get("setup", ""),
        test_timeout=float(proj.get("test_timeout", 600)),
        prompt=proj.get("prompt", DEFAULT_PROMPT),
        agents=agents,
    )
