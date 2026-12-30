import json
import sys

import pytest

from pastbench import config, report, runner
from pastbench.cli import main
from pastbench.mine import Task, mine
from pastbench.workspace import quote


def test_validate_after_runs(cfg_file, repo, monkeypatch):
    task = next(t for t in mine(str(repo)) if t.subject == "Fix mul returning the sum")
    tasks = config.load(cfg_file).tasks
    runner.write_tasks(tasks, [task])
    args = ["-c", str(cfg_file), "validate"]
    # Fail on the buggy code; on the fix, fail only the first time.
    code = ("from calc import mul; from pathlib import Path; assert mul(2, 3) == 6; "
            "marker = Path('ran'); seen = marker.exists(); marker.touch(); assert seen")
    command = f"{quote(sys.executable)} -c {quote(code)}"
    monkeypatch.setattr(runner, "test_command", lambda cfg, task: command)
    assert main(args) == 0
    assert runner.read_tasks(tasks)[0].status == "fails-after-fix"
    assert main(args + ["--recheck", "--after-runs", "3"]) == 0
    result = runner.read_tasks(tasks)[0]
    assert result.status == "flaky"
    assert result.note == "2/3 after-fix runs passed"


@pytest.mark.parametrize("value", ["0", "-1", "two"])
def test_validate_rejects_bad_after_runs(value, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["validate", "--after-runs", value])
    assert exc.value.code == 2
    assert "argument --after-runs" in capsys.readouterr().err


def test_show_counts_only_source_lines(cfg_file, repo, capsys):
    task = next(t for t in mine(str(repo)) if t.subject == "Fix mul returning the sum")
    args = ["-c", str(cfg_file)]
    assert main(args + ["mine"]) == 0
    assert main(args + ["show", task.id]) == 0
    assert "Real fix:     1 file, +1 / -1 lines" in capsys.readouterr().out


def test_full_flow(cfg_file, capsys):
    c = ["-c", str(cfg_file)]
    assert main(c + ["mine"]) == 0
    assert main(c + ["validate", "--jobs", "2"]) == 0
    assert main(c + ["tasks"]) == 0
    out = capsys.readouterr().out
    assert "valid" in out and "passes-before-fix" in out
    assert main(c + ["run", "--agent", "oracle"]) == 0
    assert main(c + ["run", "--agent", "noop"]) == 0
    capsys.readouterr()
    assert main(c + ["report"]) == 0
    md = capsys.readouterr().out
    rows = {cells[0]: cells for cells in
            ([c.strip() for c in l.strip("|").split("|")] for l in md.splitlines() if l.startswith("| "))}
    assert rows["oracle"][1:4] == ["2", "2", "50%"]
    assert rows["noop"][1:4] == ["2", "2", "0%"]
    assert "noop vs oracle" in md
    assert main(c + ["report", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert {a["agent"] for a in data["agents"]} == {"oracle", "noop"}


def test_tasks_filter_by_status(cfg_file, capsys):
    tasks = [Task(name, name, "parent", "fix", "", [], [], status=status)
             for name, status in [("a", "valid"), ("b", "error"), ("c", "fails-after-fix")]]
    runner.write_tasks(config.load(cfg_file).tasks, tasks)

    def listed(*args):
        assert main(["-c", str(cfg_file), "tasks", *args]) == 0
        return [line.split()[0] for line in capsys.readouterr().out.splitlines()]

    assert listed("--status", "valid") == ["a"]
    assert listed("--status", "fails-after-fix", "--status", "valid") == ["a", "c"]
    assert listed("--status", "setup-failed") == []
    assert listed() == ["a", "b", "c"]


def test_unknown_agent_and_missing_config(cfg_file, tmp_path, capsys):
    assert main(["-c", str(cfg_file), "mine"]) == 0
    assert main(["-c", str(cfg_file), "run", "--agent", "nope"]) == 2
    assert "no agent named" in capsys.readouterr().err
    assert main(["-c", str(tmp_path / "missing.toml"), "tasks"]) == 2


def test_init_writes_loadable_config(tmp_path):
    from pastbench import config
    p = tmp_path / "pastbench.toml"
    assert main(["-c", str(p), "init"]) == 0
    cfg = config.load(p)
    assert "codex" in cfg.agents
    assert "{tests}" in cfg.test
    assert main(["-c", str(p), "init"]) == 1


def test_plan(capsys):
    assert main(["plan", "--baseline", "0.4", "--target", "0.5"]) == 0
    assert "About 391 tasks" in capsys.readouterr().out
    assert main(["plan", "--baseline", "0.4", "--target", "0.4"]) == 2


def test_empty_report():
    assert "No results yet" in report.to_markdown(report.build({}))


def test_version(capsys):
    with pytest.raises(SystemExit):
        main(["--version"])
    assert "pastbench 0.1.0" in capsys.readouterr().out


def test_show_and_report_out(cfg_file, tmp_path, capsys):
    c = ["-c", str(cfg_file)]
    assert main(c + ["mine"]) == 0
    capsys.readouterr()
    assert main(c + ["tasks"]) == 0
    first = capsys.readouterr().out.split()[0]
    assert main(c + ["show", first]) == 0
    shown = capsys.readouterr().out
    assert "Prompt" in shown and "Hidden tests" in shown
    assert main(c + ["show", "nope"]) == 2
    out = tmp_path / "r.md"
    assert main(c + ["report", "--out", str(out)]) == 0
    assert out.read_text().startswith("# pastbench report")
