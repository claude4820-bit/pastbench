"""Build a tiny demo project so you can try pastbench without a real agent.

    python examples/demo.py /tmp/pastbench-demo
    cd /tmp/pastbench-demo
    pastbench mine && pastbench validate
    pastbench run --agent careful && pastbench run --agent hasty
    pastbench report

The demo repo has five past bug fixes, each with a test. The two "agents" are
small scripts that copy in a known answer: `careful` knows four of the five
fixes and `hasty` knows two. Needs pytest.
"""

from __future__ import annotations

import shlex
import subprocess
import sys
import textwrap
from pathlib import Path

BUGS = [
    # (name, buggy body, fixed body, test)
    ("add", "return a - b", "return a + b", "assert add(2, 3) == 5"),
    ("mul", "return a + b", "return a * b", "assert mul(2, 3) == 6"),
    ("neg", "return x", "return -x", "assert neg(4) == -4"),
    ("half", "return x // 2", "return x / 2", "assert half(3) == 1.5"),
    ("clamp", "return max(lo, x)", "return max(lo, min(hi, x))", "assert clamp(9, 0, 5) == 5"),
]
ARGS = {"add": "a, b", "mul": "a, b", "neg": "x", "half": "x", "clamp": "x, lo, hi"}


def source(fixed: set[str]) -> str:
    out = []
    for name, bad, good, _ in BUGS:
        out.append(f"def {name}({ARGS[name]}):\n    {good if name in fixed else bad}\n")
    return "\n\n".join(out)


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=demo",
                    "-c", "user.email=demo@example.invalid", "-c", "commit.gpgsign=false", *args],
                   check=True, capture_output=True)


def main(dest: str) -> None:
    root = Path(dest)
    repo = root / "mathlib"
    repo.mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "conftest.py").write_text("", encoding="utf-8")
    (repo / "mathlib.py").write_text(source(set()), encoding="utf-8")
    (repo / "tests").mkdir()
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "first version")
    fixed: set[str] = set()
    for name, _, _, test in BUGS:
        fixed.add(name)
        (repo / "mathlib.py").write_text(source(fixed), encoding="utf-8")
        (repo / "tests" / f"test_{name}.py").write_text(
            f"from mathlib import {name}\n\n\ndef test_{name}():\n    {test}\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", f"{name}() gives the wrong answer")

    answers = root / "answers"
    answers.mkdir()
    for agent, known in {"careful": {"add", "mul", "neg", "clamp"}, "hasty": {"add", "mul"}}.items():
        (answers / f"{agent}.py").write_text(textwrap.dedent(f"""
            # Pretend agent: reads the prompt, fixes the function if it "knows" it.
            import re, sys
            workdir, prompt = sys.argv[1], open(sys.argv[2], encoding="utf-8").read()
            KNOWN = {sorted(known)!r}
            GOOD = {{n: g for n, _, g, _ in {BUGS!r}}}
            path = workdir + "/mathlib.py"
            text = open(path, encoding="utf-8").read()
            for name in KNOWN:
                if name + "()" in prompt:
                    head = "def " + name + "("
                    start = text.index(head)
                    body = text.index("\\n    ", start) + 5
                    end = text.index("\\n", body)
                    text = text[:body] + GOOD[name] + text[end:]
            open(path, "w", encoding="utf-8").write(text)
        """), encoding="utf-8")

    def q(path: str) -> str:
        return shlex.quote(path) if sys.platform != "win32" else f'"{path}"'

    py = q(sys.executable)
    careful = q(str((answers / "careful.py").resolve()))
    hasty = q(str((answers / "hasty.py").resolve()))
    (root / "pastbench.toml").write_text(textwrap.dedent(f"""\
        [project]
        repo = "mathlib"
        tasks = "pastbench/tasks.jsonl"
        results = "pastbench/results"
        test = '''{py} -m pytest -q -p no:cacheprovider {{tests}}'''

        [agents.careful]
        command = '''{py} {careful} {{workdir}} {{prompt_file}}'''

        [agents.hasty]
        command = '''{py} {hasty} {{workdir}} {{prompt_file}}'''
    """), encoding="utf-8")
    print(f"demo ready in {root}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python examples/demo.py DEST_DIR")
    main(sys.argv[1])
