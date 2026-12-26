import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from pastbench.workspace import quote

PY = quote(sys.executable)

BUGGY = "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return a + b\n"
FIXED = "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return a * b\n"


def git(repo, *args):
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True,
    )


def commit(repo, message, files):
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


@pytest.fixture
def repo(tmp_path):
    """A small Python project with one good task, one useless one and some noise."""
    r = tmp_path / "proj"
    r.mkdir()
    git(r, "init", "-q")
    commit(r, "initial", {
        "calc.py": BUGGY,
        "conftest.py": "",
        "test_calc.py": "from calc import add\n\n\ndef test_add():\n    assert add(2, 3) == 5\n",
    })
    commit(r, "Fix mul returning the sum", {
        "calc.py": FIXED,
        "test_calc.py": "from calc import add, mul\n\n\ndef test_add():\n    assert add(2, 3) == 5\n\n\n"
                        "def test_mul():\n    assert mul(2, 3) == 6\n",
    })
    commit(r, "Fix typo in README", {"README.md": "# calc\n"})
    commit(r, "fix: tidy add (tests already passed)", {
        "calc.py": FIXED.replace("return a + b\n\n\ndef mul", "return b + a\n\n\ndef mul"),
        "tests/test_more.py": "from calc import add\n\n\ndef test_add_negative():\n    assert add(-1, -2) == -3\n",
    })
    commit(r, "Add sub", {
        "calc.py": (r / "calc.py").read_text() + "\n\ndef sub(a, b):\n    return a - b\n",
        "tests/test_sub.py": "from calc import sub\n\n\ndef test_sub():\n    assert sub(5, 3) == 2\n",
    })
    return r


@pytest.fixture
def agents(tmp_path):
    """Fake agents written as small Python scripts."""
    d = tmp_path / "agents"
    d.mkdir()
    fixed = d / "fixed_calc.py"
    fixed.write_text(FIXED, encoding="utf-8", newline="\n")
    (d / "oracle.py").write_text(textwrap.dedent(f"""
        import shutil, sys
        shutil.copy({str(fixed)!r}, sys.argv[1] + "/calc.py")
    """), encoding="utf-8")
    (d / "cheater.py").write_text(textwrap.dedent("""
        import sys
        open(sys.argv[1] + "/test_calc.py", "w").write("def test_nothing():\\n    pass\\n")
    """), encoding="utf-8")
    (d / "sleeper.py").write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
    (d / "reads_prompt.py").write_text(textwrap.dedent(f"""
        import shutil, sys
        text = open(sys.argv[2], encoding="utf-8").read()
        if "Fix mul" in text:
            shutil.copy({str(fixed)!r}, sys.argv[1] + "/calc.py")
    """), encoding="utf-8")
    return d


@pytest.fixture
def cfg_file(tmp_path, repo, agents):
    a = agents
    text = f"""
[project]
repo = '{repo.as_posix()}'
tasks = "out/tasks.jsonl"
results = "out/results"
test = '''{PY} -m pytest -q -p no:cacheprovider {{tests}}'''
test_timeout = 120

[agents.oracle]
command = '''{PY} {quote(str(a / "oracle.py"))} {{workdir}}'''
timeout = 60

[agents.noop]
command = '''{PY} -c "pass"'''

[agents.cheater]
command = '''{PY} {quote(str(a / "cheater.py"))} {{workdir}}'''

[agents.sleeper]
command = '''{PY} {quote(str(a / "sleeper.py"))}'''
timeout = 1

[agents.reader]
command = '''{PY} {quote(str(a / "reads_prompt.py"))} {{workdir}} {{prompt_file}}'''
"""
    p = tmp_path / "pastbench.toml"
    p.write_text(text, encoding="utf-8", newline="\n")
    return p
