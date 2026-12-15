import pytest
from helpers import fake_commit, fake_repo, lines

from roast_my_repo.rule import MAX_TIP_LENGTH, SPICE_LEVELS, Roast, all_rules
from roast_my_repo.rules.lazy_messages import is_lazy
from roast_my_repo.scan import FileInfo

RULES = {r.id: r for r in all_rules()}


def check(rule_id, repo):
    return RULES[rule_id].check(repo)


# --- checks that every rule, including yours, must pass ----------------------


@pytest.mark.parametrize("rule", all_rules(), ids=lambda r: r.id)
def test_every_rule_stays_quiet_on_an_empty_repo(rule):
    assert rule.check(fake_repo()) is None
    assert rule.check(fake_repo(is_git=False)) is None


@pytest.mark.parametrize("rule", all_rules(), ids=lambda r: r.id)
def test_every_rule_copes_with_a_tiny_repo(rule):
    tiny = fake_repo({"main.py": "print('hi')\n"}, [fake_commit("Start")])
    result = rule.check(tiny)
    assert result is None or isinstance(result, Roast)


@pytest.mark.parametrize("rule", all_rules(), ids=lambda r: r.id)
def test_every_rule_has_a_title_and_an_emoji(rule):
    assert rule.title.strip() and rule.emoji.strip()


def test_roast_wording_falls_back_to_the_medium_burn():
    roast = Roast(burn="medium", tip="tip", hot="savage")
    assert [roast.text_for(s) for s in SPICE_LEVELS] == ["medium", "medium", "savage"]


def test_severity_must_be_one_to_three():
    with pytest.raises(ValueError):
        Roast(burn="x", tip="y", severity=4)


def assert_full_roast(roast, severity):
    """A triggered roast has all three spice levels, a short tip and evidence."""
    assert roast is not None
    assert roast.severity == severity
    assert roast.burn and roast.mild and roast.hot and roast.tip and roast.evidence
    assert len(roast.tip) <= MAX_TIP_LENGTH, f"Keep tips short and sweet: {roast.tip!r}"


# --- one block per rule ------------------------------------------------------


def test_todo_hoarder():
    assert_full_roast(check("todo_hoarder", fake_repo({"a.py": "# TODO\n" * 12})), 1)
    assert_full_roast(check("todo_hoarder", fake_repo({"a.py": "# FIXME\n" * 40})), 2)
    assert check("todo_hoarder", fake_repo({"a.py": "# TODO\n" * 9})) is None
    assert check("todo_hoarder", fake_repo({"NOTES.md": "TODO\n" * 50})) is None  # not code
    assert check("todo_hoarder", fake_repo({"a.py": "# a todo list app\n" * 50})) is None


def test_giant_file():
    roast = check("giant_file", fake_repo({"src/views.py": lines(1_200)}))
    assert_full_roast(roast, 1)
    assert "views.py" in roast.burn
    assert check("giant_file", fake_repo({"big.py": lines(5_000)})).severity == 3
    assert check("giant_file", fake_repo({"ok.py": lines(999)})) is None
    assert check("giant_file", fake_repo({"node_modules/x/big.js": lines(9_000)})) is None


def test_fix_addict():
    commits = [fake_commit("Fix crash")] * 4 + [fake_commit("Add page")] * 6
    assert_full_roast(check("fix_addict", fake_repo(commits=commits)), 1)
    calm = [fake_commit("Fix crash")] * 2 + [fake_commit("Add page")] * 8
    assert check("fix_addict", fake_repo(commits=calm)) is None
    assert check("fix_addict", fake_repo(commits=[fake_commit("fix")] * 9)) is None  # too few


def test_lazy_messages():
    subjects = ["wip", "wip", "update", "."] + ["Add search to the header"] * 6
    roast = check("lazy_messages", fake_repo(commits=[fake_commit(s) for s in subjects]))
    assert_full_roast(roast, 2)
    assert '"wip"' in roast.burn
    good = [fake_commit("Add search to the header")] * 10
    assert check("lazy_messages", fake_repo(commits=good)) is None


@pytest.mark.parametrize(
    ("subject", "lazy"),
    [("wip", True), (".", True), ("Update", True), ("asdf!!", True), ("ok", True),
     ("Refactor", False), ("Fix crash on login", False), ("Initial commit", False)],
)  # fmt: skip
def test_is_lazy(subject, lazy):
    assert is_lazy(subject) is lazy


def test_night_owl_uses_the_authors_local_time():
    late = [fake_commit(hour=2, utc_offset_hours=5.5)] * 3
    roast = check("night_owl", fake_repo(commits=late + [fake_commit(hour=14)] * 7))
    assert_full_roast(roast, 2)
    assert "02:00" in roast.evidence
    assert check("night_owl", fake_repo(commits=[fake_commit(hour=23)] * 10)) is None


def test_missing_readme():
    assert_full_roast(check("missing_readme", fake_repo({"app.py": "x"})), 3)
    assert_full_roast(check("missing_readme", fake_repo({"README.md": "# app"})), 1)
    good = {"readme.md": "word " * 60, "app.py": "x"}
    assert check("missing_readme", fake_repo(good)) is None
    nested_only = {"docs/README.md": "word " * 60}  # must be at the top level
    assert check("missing_readme", fake_repo(nested_only)).severity == 3


def test_no_tests():
    code = {f"src/m{i}.py": "x = 1\n" for i in range(5)}
    assert_full_roast(check("no_tests", fake_repo(code)), 2)
    for test_file in ["tests/test_app.py", "src/app.test.js", "AppTest.java", "spec/a.rb"]:
        assert check("no_tests", fake_repo({**code, test_file: "x"})) is None, test_file
    assert check("no_tests", fake_repo({"a.py": "x", "b.py": "x"})) is None  # too small


def test_secrets_alert():
    committed = fake_repo({".env": "API_KEY=abc", "app.py": "x"})
    roast = check("secrets_alert", committed)
    assert_full_roast(roast, 3)
    assert "API_KEY" not in roast.burn + roast.evidence  # never print what's inside
    untracked = fake_repo([FileInfo.from_text(".env.local", "KEY=1", tracked=False)])
    assert_full_roast(check("secrets_alert", untracked), 2)
    for harmless in [".env.example", ".env.production.sample", "android/app/debug.keystore"]:
        assert check("secrets_alert", fake_repo({harmless: "x"})) is None, harmless
    assert check("secrets_alert", fake_repo({".env": "x"}, is_git=False)) is None


def test_committed_junk():
    roast = check("committed_junk", fake_repo({"node_modules/react/index.js": "x"}))
    assert_full_roast(roast, 3)
    assert "node_modules" in roast.hot
    assert check("committed_junk", fake_repo({"src/__pycache__/a.pyc": "x"})).severity == 1
    untracked = fake_repo([FileInfo.from_text(".DS_Store", "x", tracked=False)])
    assert check("committed_junk", untracked) is None


def test_rabbit_hole():
    deep = "a/b/c/d/e/f/g/h/i/file.py"  # 9 folders
    assert_full_roast(check("rabbit_hole", fake_repo({deep: "x"})), 1)
    assert check("rabbit_hole", fake_repo({"a/b/c/d/e/f/g/h/file.py": "x"})) is None
    assert check("rabbit_hole", fake_repo({"node_modules/" + deep: "x"})) is None


def test_mega_commit_ignores_the_first_commit():
    first = fake_commit("Import project", added=50_000)
    assert check("mega_commit", fake_repo(commits=[first, fake_commit()])) is None
    huge = fake_commit("Rewrite everything", added=1_800, deleted=200)
    roast = check("mega_commit", fake_repo(commits=[first, huge]))
    assert_full_roast(roast, 1)
    assert "Rewrite everything" in roast.evidence


def test_no_git():
    assert_full_roast(check("no_git", fake_repo({"a.py": "x"}, is_git=False)), 3)
    assert check("no_git", fake_repo({"a.py": "x"})) is None
