"""Small builders that make fake repos for tests. No git needed.

repo = fake_repo(
    files={"app.py": "print('hi')\n", "README.md": "# Hello"},
    commits=[fake_commit("Add login page", hour=2)],
)
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from roast_my_repo.scan import Commit, FileInfo, Repo

_counter = 0


def fake_commit(
    subject: str = "Add a feature",
    *,
    hour: int = 14,
    day: int = 1,
    added: int = 10,
    deleted: int = 2,
    files_changed: int = 1,
    utc_offset_hours: float = 0,
) -> Commit:
    global _counter
    _counter += 1
    tz = timezone(timedelta(hours=utc_offset_hours))
    when = datetime(2026, 3, 1, hour, 0, tzinfo=tz) + timedelta(days=day - 1)
    return Commit(f"{_counter:040x}", when, subject, added, deleted, files_changed)


def fake_repo(
    files: dict[str, str] | list[FileInfo] | None = None,
    commits: list[Commit] | None = None,
    *,
    is_git: bool = True,
    name: str = "demo",
) -> Repo:
    if isinstance(files, dict):
        files = [FileInfo.from_text(path, text) for path, text in files.items()]
    return Repo(name=name, files=files or [], commits=commits or [], is_git=is_git)


def lines(count: int, text: str = "x = 1") -> str:
    """A file body with `count` lines."""
    return f"{text}\n" * count
