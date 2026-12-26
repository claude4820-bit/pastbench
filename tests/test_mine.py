from pastbench import gitutil
from pastbench.mine import FIX_WORDS, MineOptions, matches_any, mine, DEFAULT_TEST_PATTERNS


def test_test_patterns():
    for p in ["tests/a.py", "pkg/tests/b.py", "test_x.py", "src/test_y.py", "x_test.go",
              "web/a.test.ts", "src/FooTest.java", "spec/a_spec.rb"]:
        assert matches_any(p, DEFAULT_TEST_PATTERNS), p
    for p in ["calc.py", "src/latest.py", "contest.py"]:
        assert not matches_any(p, DEFAULT_TEST_PATTERNS), p


def test_mine_finds_fix_commits_with_tests(repo):
    tasks = mine(str(repo))
    subjects = [t.subject for t in tasks]
    assert "Fix mul returning the sum" in subjects
    assert "fix: tidy add (tests already passed)" in subjects
    assert "Fix typo in README" not in subjects  # no source or test change
    assert "Add sub" in subjects  # message filter is off by default
    t = next(t for t in tasks if t.subject.startswith("Fix mul"))
    assert t.source_files == ["calc.py"]
    assert t.test_files == ["test_calc.py"]
    assert t.status == "unvalidated"
    assert gitutil.commit_info(repo, t.commit)[0] == [t.parent]


def test_mine_match_and_limit(repo):
    assert "Add sub" not in [t.subject for t in mine(str(repo), MineOptions(match=FIX_WORDS))]
    assert len(mine(str(repo), MineOptions(limit=1))) == 1


def test_root_commit_is_skipped(repo):
    tasks = mine(str(repo), MineOptions(match=None))
    assert "initial" not in [t.subject for t in tasks]


def test_export_has_no_history(repo, tmp_path):
    sha = gitutil.list_commits(repo)[-1]
    dest = tmp_path / "snap"
    gitutil.export_tree(repo, sha, dest)
    gitutil.init_snapshot(dest)
    log = gitutil.git_text(dest, "log", "--all", "--format=%s").split("\n")
    assert [l for l in log if l] == ["pastbench base"]
    assert "a + b" in (dest / "calc.py").read_text()
