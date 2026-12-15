"""Look at a project folder once and collect the facts every roast needs.

Rules never run git or open files themselves. They only read the `Repo`
object built here, which keeps each rule tiny and easy to test.

Author names are deliberately never collected: roast-my-repo roasts code,
not people.
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from fnmatch import fnmatch
from functools import cached_property
from pathlib import Path, PurePosixPath

MAX_TEXT_BYTES = 1_000_000  # bigger files are measured but their text is not kept
MAX_FILES = 20_000  # stop reading after this many files, so huge repos stay fast
DEFAULT_MAX_COMMITS = 5_000

# Lock files and minified bundles are written by tools, not people.
GENERATED_NAMES = frozenset(
    {
        "package-lock.json",
        "npm-shrinkwrap.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "bun.lockb",
        "poetry.lock",
        "uv.lock",
        "pipfile.lock",
        "cargo.lock",
        "composer.lock",
        "gemfile.lock",
        "go.sum",
    }
)
GENERATED_SUFFIXES = (".min.js", ".min.css", ".map")

# Folders full of other people's code or build output.
VENDOR_DIRS = frozenset(
    {
        "node_modules",
        "vendor",
        "third_party",
        "site-packages",
        ".venv",
        "venv",
        "dist",
        "build",
        "target",
        ".next",
        "__pycache__",
    }
)

# Folders we never walk into when looking at untracked files.
SKIP_DIRS = VENDOR_DIRS | {
    ".git",
    ".hg",
    ".svn",
    ".idea",
    ".vscode",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".gradle",
}

CODE_SUFFIXES = frozenset(
    {
        ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".java", ".kt", ".kts",
        ".go", ".rs", ".c", ".h", ".cpp", ".cc", ".hpp", ".cs", ".rb", ".php",
        ".swift", ".m", ".scala", ".dart", ".lua", ".r", ".jl", ".sh", ".bash",
        ".ps1", ".vue", ".svelte", ".sql", ".ex", ".exs", ".hs", ".clj", ".zig",
        ".pl", ".html", ".css", ".scss",
    }
)  # fmt: skip

_RECORD = "\x1e"
_UNIT = "\x1f"


class ScanError(Exception):
    """The folder could not be scanned (it does not exist, for example)."""


@dataclass(frozen=True)
class FileInfo:
    """One file in the project."""

    path: str  # relative to the scanned folder, always with "/" separators
    size: int = 0  # bytes
    lines: int = 0  # 0 for binary files
    is_binary: bool = False
    text: str = ""  # contents of text files up to MAX_TEXT_BYTES, otherwise ""
    tracked: bool = True  # committed to git (False for untracked files and non-git folders)

    @classmethod
    def from_text(cls, path: str, text: str, *, tracked: bool = True) -> FileInfo:
        """Build a FileInfo from a string. Handy in tests."""
        return cls(
            path=path,
            size=len(text.encode("utf-8")),
            lines=_count_lines(text),
            text=text,
            tracked=tracked,
        )

    @property
    def name(self) -> str:
        return PurePosixPath(self.path).name

    @property
    def suffix(self) -> str:
        return PurePosixPath(self.path).suffix.lower()

    @property
    def folders(self) -> tuple[str, ...]:
        """The folders this file sits in, outermost first."""
        return PurePosixPath(self.path).parts[:-1]

    @property
    def depth(self) -> int:
        """How many folders deep the file is (0 = top level)."""
        return len(self.folders)

    @property
    def is_generated(self) -> bool:
        name = self.name.lower()
        return name in GENERATED_NAMES or name.endswith(GENERATED_SUFFIXES)

    @property
    def is_vendored(self) -> bool:
        return any(folder.lower() in VENDOR_DIRS for folder in self.folders)

    @property
    def is_code(self) -> bool:
        """Hand-written source code: not binary, not generated, not vendored."""
        return (
            not self.is_binary
            and self.suffix in CODE_SUFFIXES
            and not self.is_generated
            and not self.is_vendored
        )


@dataclass(frozen=True)
class Commit:
    """One commit (merge commits are skipped)."""

    sha: str
    date: datetime  # when it was written, in the author's time zone, so .hour is local
    subject: str  # first line of the commit message
    added: int = 0  # lines added, not counting lock files and minified bundles
    deleted: int = 0
    files_changed: int = 0

    @property
    def changed(self) -> int:
        return self.added + self.deleted


@dataclass
class Repo:
    """Everything the roasts know about a project."""

    name: str
    files: list[FileInfo] = field(default_factory=list)
    commits: list[Commit] = field(default_factory=list)  # oldest first
    is_git: bool = True
    root: Path | None = None
    nested_repos: list[str] = field(default_factory=list)  # separate repos inside, not scanned

    @cached_property
    def code_files(self) -> list[FileInfo]:
        return [f for f in self.files if f.is_code]

    @cached_property
    def top_level(self) -> list[FileInfo]:
        return [f for f in self.files if f.depth == 0]

    def find(self, *patterns: str, top_level_only: bool = False) -> list[FileInfo]:
        """Files whose name matches any glob pattern, ignoring case: find("readme*")."""
        files = self.top_level if top_level_only else self.files
        lowered = [p.lower() for p in patterns]
        return [f for f in files if any(fnmatch(f.name.lower(), p) for p in lowered)]

    def matches_in_code(self, pattern: str, flags: int = 0) -> dict[str, int]:
        """How many times a regex matches in each code file (files with 0 are left out)."""
        regex = re.compile(pattern, flags)
        counts = {f.path: len(regex.findall(f.text)) for f in self.code_files}
        return {path: n for path, n in counts.items() if n}

    def count_in_code(self, pattern: str, flags: int = 0) -> int:
        """Total regex matches across all code files."""
        return sum(self.matches_in_code(pattern, flags).values())


def scan(path: str | os.PathLike[str] = ".", *, max_commits: int = DEFAULT_MAX_COMMITS) -> Repo:
    """Scan a folder (a git repo, part of one, or a plain folder) into a Repo."""
    folder = Path(path).expanduser().resolve()
    if not folder.is_dir():
        raise ScanError(f"'{path}' is not a folder.")
    name = folder.name or str(folder)

    if not _inside_git_repo(folder):
        return Repo(name=name, files=_walk(folder), is_git=False, root=folder)

    tracked = _git_paths(folder, "--cached")
    others = _git_paths(folder, "--others", "--exclude-standard")
    # git lists a separate repo inside this folder as one entry ending in "/"
    nested = sorted(p.rstrip("/") for p in others if p.endswith("/"))
    untracked = [p for p in others if not p.endswith("/") and not _in_skip_dir(p)]
    files = _read_files(folder, [(p, True) for p in tracked] + [(p, False) for p in untracked])
    return Repo(
        name=name,
        files=files,
        commits=_git_commits(folder, max_commits),
        is_git=True,
        root=folder,
        nested_repos=nested,
    )


# --- git -------------------------------------------------------------------


def _git(folder: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-C", str(folder), "-c", "core.quotepath=off", *args],
        capture_output=True,
        check=False,
    )


def _inside_git_repo(folder: Path) -> bool:
    try:
        result = _git(folder, "rev-parse", "--is-inside-work-tree")
    except FileNotFoundError:  # git is not installed
        return False
    return result.returncode == 0 and result.stdout.strip() == b"true"


def _git_paths(folder: Path, *options: str) -> list[str]:
    result = _git(folder, "ls-files", "-z", *options)
    if result.returncode != 0:
        return []
    return [p for p in result.stdout.decode("utf-8", "replace").split("\0") if p]


def _git_commits(folder: Path, max_commits: int) -> list[Commit]:
    if _git(folder, "rev-parse", "--verify", "--quiet", "HEAD").returncode != 0:
        return []  # a brand-new repo with no commits yet
    result = _git(
        folder,
        "-c",
        "i18n.logOutputEncoding=UTF-8",
        "log",
        "--no-merges",
        "--no-renames",
        "--numstat",
        "--relative",
        f"--max-count={max_commits}",
        f"--pretty=format:{_RECORD}%H{_UNIT}%aI{_UNIT}%s",
        "--",
        ".",
    )
    if result.returncode != 0:
        return []
    commits = [_parse_commit(r) for r in result.stdout.decode("utf-8", "replace").split(_RECORD)]
    return [c for c in reversed(commits) if c is not None]


def _parse_commit(record: str) -> Commit | None:
    header, _, numstat = record.strip("\n").partition("\n")
    fields = header.split(_UNIT, 2)
    if len(fields) != 3:
        return None
    sha, date, subject = fields
    if date.endswith("Z"):  # Python 3.10 can't parse a trailing Z
        date = date[:-1] + "+00:00"
    added = deleted = files_changed = 0
    for line in numstat.splitlines():
        parts = line.split("\t", 2)
        if len(parts) != 3 or FileInfo(parts[2]).is_generated:
            continue
        files_changed += 1
        added += int(parts[0]) if parts[0].isdigit() else 0  # "-" means a binary file
        deleted += int(parts[1]) if parts[1].isdigit() else 0
    return Commit(sha, datetime.fromisoformat(date), subject, added, deleted, files_changed)


# --- files -----------------------------------------------------------------


def _in_skip_dir(path: str) -> bool:
    return any(part.lower() in SKIP_DIRS for part in PurePosixPath(path).parts[:-1])


def _walk(folder: Path) -> list[FileInfo]:
    found: list[tuple[str, bool]] = []
    for current, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP_DIRS)
        for name in sorted(names):
            found.append((Path(current, name).relative_to(folder).as_posix(), False))
    return _read_files(folder, found)


def _read_files(folder: Path, paths: list[tuple[str, bool]]) -> list[FileInfo]:
    files = []
    for rel, tracked in paths[:MAX_FILES]:
        info = _read_file(folder / rel, rel, tracked)
        if info is not None:
            files.append(info)
    return files


def _read_file(full: Path, rel: str, tracked: bool) -> FileInfo | None:
    try:
        if not full.is_file():  # deleted since the last commit, or a broken link
            return None
        size = full.stat().st_size
        with full.open("rb") as handle:
            head = handle.read(MAX_TEXT_BYTES + 1)
            if b"\0" in head[:8000]:
                return FileInfo(rel, size=size, is_binary=True, tracked=tracked)
            newlines = head.count(b"\n")
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                newlines += chunk.count(b"\n")
    except OSError:
        return None
    if size > MAX_TEXT_BYTES:
        return FileInfo(rel, size=size, lines=newlines + 1, tracked=tracked)
    text = head.decode("utf-8", "replace")
    return FileInfo(rel, size=size, lines=_count_lines(text), text=text, tracked=tracked)


def _count_lines(text: str) -> int:
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)
