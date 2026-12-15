"""Regenerate docs/demo.svg, the roast shown at the top of the README.

It roasts a made-up, deliberately messy repo, so no real project gets exposed.

    python scripts/make_demo.py
"""

from __future__ import annotations

import io
from datetime import datetime, timedelta, timezone
from pathlib import Path

from rich.console import Console

from roast_my_repo.render import render, save
from roast_my_repo.report import roast
from roast_my_repo.scan import Commit, FileInfo, Repo

OUT = Path(__file__).resolve().parent.parent / "docs" / "demo.svg"


def messy_repo() -> Repo:
    files = [FileInfo.from_text("src/app.py", "# TODO: fix later\n" * 40 + "x = 1\n" * 2360)]
    files += [FileInfo.from_text(f"src/page{i}.py", "x = 1\n") for i in range(6)]
    files += [FileInfo.from_text(".env", "PASSWORD=not-a-real-one\n")]
    files += [FileInfo.from_text("node_modules/left-pad/index.js", "module.exports = 1\n")]
    files += [FileInfo.from_text("a/b/c/d/e/f/g/h/i/j/why.py", "x = 1\n")]

    tz = timezone(timedelta(hours=5, minutes=30))
    subjects = ["Initial commit"] + ["fix", "wip", "fix bug", "update", "Add login"] * 4
    commits = []
    for i, subject in enumerate(subjects):
        when = datetime(2026, 3, 1, 2 if i % 3 == 0 else 15, tzinfo=tz) + timedelta(days=i)
        added = 6_000 if i == 5 else 20
        commits.append(Commit(f"{i:07x}e5f0", when, subject, added, 5, 2))
    return Repo(name="my-messy-app", files=files, commits=commits)


def main() -> None:
    console = Console(record=True, width=92, file=io.StringIO(), force_terminal=True)
    render(roast(messy_repo()), console, spice="extra-hot")
    OUT.parent.mkdir(exist_ok=True)
    save(console, OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
