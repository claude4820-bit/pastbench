from pastbench import config, runner
from pastbench.mine import mine
from pastbench.workspace import fill, run_shell


def _setup(cfg_file, repo):
    cfg = config.load(cfg_file)
    tasks = runner.validate(cfg, mine(str(repo)))
    return cfg, {t.subject: t for t in tasks}


def test_validate_marks_good_and_useless_tasks(cfg_file, repo):
    _, by = _setup(cfg_file, repo)
    assert by["Fix mul returning the sum"].status == "valid"
    assert by["fix: tidy add (tests already passed)"].status == "passes-before-fix"
    assert by["Add sub"].status == "valid"


def test_validate_repeated_passes(cfg_file, repo):
    tasks = runner.validate(config.load(cfg_file), mine(str(repo)), jobs=2, after_runs=2)
    by = {t.subject: t.status for t in tasks}
    assert by["Fix mul returning the sum"] == "valid"
    assert by["fix: tidy add (tests already passed)"] == "passes-before-fix"


def test_agents_are_scored_on_hidden_tests(cfg_file, repo):
    cfg, by = _setup(cfg_file, repo)
    task = by["Fix mul returning the sum"]
    oracle = runner.run_agent(cfg, cfg.agent("oracle"), [task])
    assert [r.passed for r in oracle] == [True]
    assert oracle[0].diff_lines == 2
    noop = runner.run_agent(cfg, cfg.agent("noop"), [task])
    assert [r.passed for r in noop] == [False]


def test_editing_tests_does_not_help(cfg_file, repo):
    cfg, by = _setup(cfg_file, repo)
    r = runner.run_agent(cfg, cfg.agent("cheater"), [by["Fix mul returning the sum"]])[0]
    assert r.touched_tests is True
    assert r.passed is False


def test_agent_timeout_is_recorded(cfg_file, repo):
    cfg, by = _setup(cfg_file, repo)
    r = runner.run_agent(cfg, cfg.agent("sleeper"), [by["Fix mul returning the sum"]])[0]
    assert r.agent_timed_out is True
    assert r.passed is False
    assert r.agent_seconds < 20


def test_prompt_reaches_agent(cfg_file, repo):
    cfg, by = _setup(cfg_file, repo)
    r = runner.run_agent(cfg, cfg.agent("reader"), [by["Fix mul returning the sum"]])[0]
    assert r.passed is True


def test_resume_skips_finished_runs(cfg_file, repo):
    cfg, by = _setup(cfg_file, repo)
    task = by["Fix mul returning the sum"]
    first = runner.run_agent(cfg, cfg.agent("oracle"), [task], repeats=2, jobs=2)
    assert len(first) == 2
    again = runner.run_agent(cfg, cfg.agent("oracle"), [task], repeats=3)
    assert [r.repeat for r in again] == [2]
    assert len(runner.read_results(runner.results_path(cfg, "oracle"))) == 3


def test_tasks_round_trip(tmp_path, repo):
    tasks = mine(str(repo))
    p = tmp_path / "t.jsonl"
    runner.write_tasks(p, tasks)
    assert [t.to_dict() for t in runner.read_tasks(p)] == [t.to_dict() for t in tasks]


def test_fill_quotes_values():
    import sys
    from pastbench.workspace import quote
    show = quote(sys.executable) + ' -c "import sys; print(sys.argv[1:])"'
    cmd = fill(show + " {a} {b} {unknown}", a="x y", b=["p q", "r"])
    out = run_shell(cmd, ".", 30).output
    assert "['x y', 'p q', 'r', '{unknown}']" in out


def test_render_prompt(cfg_file, repo):
    cfg, by = _setup(cfg_file, repo)
    text = runner.render_prompt(cfg, by["Fix mul returning the sum"])
    assert "Fix mul returning the sum" in text
    assert "{subject}" not in text


def test_hand_written_prompt_wins(cfg_file, repo):
    cfg, by = _setup(cfg_file, repo)
    task = by["Fix mul returning the sum"]
    task.prompt = "Multiplication is broken."
    assert runner.render_prompt(cfg, task) == "Multiplication is broken."
