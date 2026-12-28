import json
import re

import pytest
from helpers import fake_repo

from roast_my_repo.cli import main
from roast_my_repo.report import roast
from roast_my_repo.rule import Roast, Rule


def make_rule(rule_id, severity=None, error=None):
    def check(repo):
        if error:
            raise error
        return Roast(burn=rule_id, tip="tip", severity=severity) if severity else None

    return Rule(rule_id, rule_id.title(), "🔥", check)


def test_findings_build_up_to_the_hottest_and_get_scored():
    rules = [make_rule("hot", 3), make_rule("warm", 1), make_rule("quiet"), make_rule("mid", 2)]
    report = roast(fake_repo(), rules)
    assert [f.rule.id for f in report.findings] == ["warm", "mid", "hot"]
    assert report.score == 4.0
    assert report.verdict[0] == "It's giving chaos"


def test_a_crashing_rule_is_reported_not_fatal():
    report = roast(fake_repo(), [make_rule("broken", error=KeyError("oops")), make_rule("ok", 1)])
    assert [f.rule.id for f in report.findings] == ["ok"]
    assert report.crashed[0][0].id == "broken" and "KeyError" in report.crashed[0][1]


def test_a_clean_repo_scores_zero():
    report = roast(fake_repo(), [make_rule("quiet")])
    assert (report.score, report.verdict[0]) == (0.0, "Ate, no crumbs")


def test_only_the_8_hottest_are_shown_but_all_are_scored():
    severities = [1, 1, 3, 2, 1, 3, 2, 2, 3, 1, 2]  # 11 findings
    report = roast(fake_repo(), [make_rule(f"r{i:02d}", s) for i, s in enumerate(severities)])

    shown = report.hottest()
    assert len(shown) == 8
    assert sorted(f.roast.severity for f in shown) == [1, 2, 2, 2, 2, 3, 3, 3]
    assert [f.roast.severity for f in shown] == sorted(f.roast.severity for f in shown)
    assert len(report.hottest(None)) == 11
    assert report.score == 10.0  # 21 severity points, all counted


def test_score_tops_out_at_ten():
    assert roast(fake_repo(), [make_rule(f"r{i}", 3) for i in range(9)]).score == 10.0


# --- the `roast` command, end to end ------------------------------------------


def messy_repo(git_repo):
    git_repo.write("app.py", "# TODO\n" * 15).write(".env", "PASSWORD=hunter2\n")
    for i in range(4):
        git_repo.write("app.py", "# TODO\n" * (15 + i)).commit("wip", f"2026-03-0{i + 1}T02:30:00")
    return git_repo


def run_json(capsys, *args):
    assert main([*args, "--json"]) == 0
    return json.loads(capsys.readouterr().out)


def test_roasts_a_real_git_repo(git_repo, capsys):
    result = run_json(capsys, str(messy_repo(git_repo).root))

    ids = {r["id"] for r in result["roasts"]}
    assert {"todo_hoarder", "secrets_alert", "missing_readme", "night_owl"} <= ids
    assert result["score"] > 0 and result["crashed"] == []
    assert "hunter2" not in json.dumps(result)


def test_spice_changes_the_wording(git_repo, capsys):
    path = str(messy_repo(git_repo).root)
    mild = run_json(capsys, path, "--spice", "mild")
    hot = run_json(capsys, path, "--spice", "extra-hot")
    assert mild["roasts"][0]["burn"] != hot["roasts"][0]["burn"]


def test_can_run_only_some_rules(tmp_path, capsys):
    (tmp_path / "a.py").write_text("x = 1\n")
    result = run_json(capsys, str(tmp_path), "--rule", "no_git")
    assert [r["id"] for r in result["roasts"]] == ["no_git"]


def test_prints_a_colourful_roast_and_saves_it(git_repo, tmp_path, capsys):
    target = tmp_path / "roast.svg"
    assert main([str(messy_repo(git_repo).root), "--save", str(target)]) == 0
    out = capsys.readouterr().out
    assert "Roast score" in out and "TODO hoarder" in out
    assert target.read_text(encoding="utf-8").startswith("<svg")


def very_messy_repo(git_repo):
    """Sets off 9 roasts, one more than the 8 that are shown."""
    messy_repo(git_repo)  # TODOs, .env, no README, 3 AM commits, lazy messages
    git_repo.write("big.py", "x = 1\n" * 1_200).write("node_modules/a/index.js", "1\n")
    git_repo.write("a/b/c/d/e/f/g/h/i/deep.py", "x = 1\n")
    for i in range(5):
        git_repo.write(f"m{i}.py", "x = 1\n")
    return git_repo.commit("wip", "2026-03-09T02:00:00")


def test_holds_back_roasts_beyond_8_unless_all(git_repo, capsys):
    path = str(very_messy_repo(git_repo).root)

    capped = run_json(capsys, path)
    everything = run_json(capsys, path, "--all")

    assert len(everything["roasts"]) > 8
    assert len(capped["roasts"]) == 8
    assert capped["held_back"] == len(everything["roasts"]) - 8
    assert everything["held_back"] == 0
    assert main([path]) == 0
    assert "held back" in capsys.readouterr().out


def test_bad_input_exits_with_code_2(tmp_path, capsys):
    assert main([str(tmp_path / "missing")]) == 2
    assert main([str(tmp_path), "--rule", "not_a_rule"]) == 2
    assert main([str(tmp_path), "--save", str(tmp_path / "roast.png")]) == 2


def test_lists_rules(capsys):
    assert main(["--list-rules"]) == 0
    assert "todo_hoarder" in capsys.readouterr().out


@pytest.mark.parametrize(
    "theme, accent", [("neon", "#ff2255"), ("pastel", "#fda4af"), ("mono", None)]
)
def test_report_themes(git_repo, tmp_path, capsys, monkeypatch, theme, accent):
    path = str(messy_repo(git_repo).root)
    target = tmp_path / "report.html"
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.delenv("NO_COLOR", raising=False)
    assert main([path, "--theme", theme, "--save", str(target)]) == 0
    output = capsys.readouterr().out
    assert "Roast score" in output
    html = target.read_text(encoding="utf-8")
    assert "TODO hoarder" in html
    if accent:
        assert accent in html
    else:
        # Bold and dim are fine, but even the saved file path should be uncoloured.
        assert not re.search(r"\x1b\[(?:[0-9]+;)*(?:3[0-8]|9[0-7])(?:;|m)", output)
        for color in re.findall(r"color: #([0-9a-f]{6})", html):
            assert color[:2] == color[2:4] == color[4:]


def test_theme_does_not_change_json(git_repo, capsys):
    path = str(messy_repo(git_repo).root)
    assert run_json(capsys, path, "--theme", "neon") == run_json(capsys, path)
