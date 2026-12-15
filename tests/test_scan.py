from datetime import timedelta

import pytest

from roast_my_repo.scan import FileInfo, ScanError, scan


def test_sees_tracked_and_untracked_files_but_not_ignored_ones(git_repo):
    git_repo.write(".gitignore", "secret.txt\n").write("app.py", "a = 1\nb = 2\nc = 3\n")
    git_repo.commit("Add app")
    git_repo.write("notes.md", "todo\n").write("secret.txt", "hidden\n")
    git_repo.write("node_modules/lib/index.js", "module.exports = 1\n")

    files = {f.path: f for f in scan(git_repo.root).files}

    assert files["app.py"].tracked and files["app.py"].lines == 3
    assert not files["notes.md"].tracked
    assert "secret.txt" not in files  # ignored by .gitignore
    assert "node_modules/lib/index.js" not in files  # untracked junk folders are skipped


def test_reads_commits_oldest_first_in_the_authors_time_zone(git_repo):
    git_repo.write("a.py", "x = 1\n").commit("First", when="2026-01-01T10:00:00+05:30")
    git_repo.write("a.py", "x = 1\ny = 2\nz = 3\n").commit("Second", "2026-01-02T23:15:00+05:30")

    commits = scan(git_repo.root).commits

    assert [c.subject for c in commits] == ["First", "Second"]
    assert commits[1].date.hour == 23
    assert commits[1].date.utcoffset() == timedelta(hours=5, minutes=30)
    assert (commits[1].added, commits[1].deleted, commits[1].files_changed) == (2, 0, 1)


def test_lock_files_do_not_count_as_changed_lines(git_repo):
    git_repo.write("package-lock.json", "{}\n" * 500).write("app.js", "let a = 1\n" * 5)
    git_repo.commit("Add app")

    assert scan(git_repo.root).commits[0].added == 5


def test_binary_files_are_flagged_and_have_no_lines(git_repo):
    git_repo.write("logo.png", b"\x89PNG\x00\x00binary").commit("Add logo")

    (logo,) = scan(git_repo.root).files

    assert logo.is_binary and logo.lines == 0 and logo.text == ""


def test_unicode_commit_messages_and_paths_survive(git_repo):
    git_repo.write("café/menü.py", "x = 1\n").commit("Añadir menú 🍕")

    repo = scan(git_repo.root)

    assert repo.files[0].path == "café/menü.py"
    assert repo.commits[0].subject == "Añadir menú 🍕"


def test_a_brand_new_repo_has_files_but_no_commits(git_repo):
    git_repo.write("app.py", "x = 1\n")

    repo = scan(git_repo.root)

    assert repo.is_git and repo.commits == [] and len(repo.files) == 1


def test_scanning_a_subfolder_only_sees_that_subfolder(git_repo):
    git_repo.write("api/server.py", "x = 1\n").commit("Add api")
    git_repo.write("web/index.html", "<p>hi</p>\n").commit("Add web")

    repo = scan(git_repo.root / "api")

    assert repo.name == "api"
    assert [f.path for f in repo.files] == ["server.py"]
    assert [c.subject for c in repo.commits] == ["Add api"]


def test_separate_repos_inside_are_listed_not_scanned(git_repo):
    git_repo.write("README.md", "hi\n").commit("Start")
    inner = type(git_repo)(git_repo.root / "projects" / "inner")
    inner.write("app.py", "x = 1\n").commit("Inner start")

    repo = scan(git_repo.root)

    assert repo.nested_repos == ["projects/inner"]
    assert [f.path for f in repo.files] == ["README.md"]


def test_a_plain_folder_is_walked_without_git(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("print('hi')\n")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "x.js").write_text("1\n")

    repo = scan(tmp_path)

    assert not repo.is_git
    assert [f.path for f in repo.files] == ["src/main.py"]


def test_a_missing_folder_is_an_error(tmp_path):
    with pytest.raises(ScanError):
        scan(tmp_path / "nope")


def test_file_info_helpers():
    deep = FileInfo.from_text("src/app/core/models.py", "a\nb")
    assert (deep.name, deep.suffix, deep.depth, deep.lines) == ("models.py", ".py", 3, 2)
    assert deep.is_code
    assert not FileInfo.from_text("node_modules/react/index.js", "x").is_code
    assert not FileInfo.from_text("static/app.min.js", "x").is_code
    assert FileInfo.from_text("yarn.lock", "x").is_generated
    assert not FileInfo.from_text("README.md", "x").is_code
