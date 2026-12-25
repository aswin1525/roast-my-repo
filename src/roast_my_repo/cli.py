"""The `roast` command."""

from __future__ import annotations

import argparse
import sys

from rich.console import Console
from rich.table import Table

from roast_my_repo import __version__
from roast_my_repo.render import THEMES, render, save, to_json
from roast_my_repo.report import MAX_SHOWN, roast
from roast_my_repo.rule import SPICE_LEVELS, all_rules
from roast_my_repo.scan import DEFAULT_MAX_COMMITS, ScanError, scan


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="roast",
        description="Roasts your codebase (no cap), then tells you how to fix it. 🔥",
    )
    parser.add_argument("path", nargs="?", default=".", help="folder to roast (default: here)")
    parser.add_argument(
        "-s", "--spice", choices=SPICE_LEVELS, default="medium", help="how hard to roast"
    )
    parser.add_argument(
        "--theme", choices=THEMES, help="colour palette for the terminal and saved reports"
    )
    parser.add_argument(
        "--save", metavar="FILE", help="also save the roast as .svg, .html or .txt to share"
    )
    parser.add_argument("--json", action="store_true", help="print the results as JSON")
    parser.add_argument(
        "--all",
        action="store_true",
        help=f"show every roast, not just the {MAX_SHOWN} hottest",
    )
    parser.add_argument(
        "-r",
        "--rule",
        action="append",
        metavar="ID",
        help="only run this rule (repeat for more); see --list-rules",
    )
    parser.add_argument("--list-rules", action="store_true", help="show every roast rule")
    parser.add_argument(
        "--max-commits",
        type=int,
        default=DEFAULT_MAX_COMMITS,
        metavar="N",
        help=f"look at the latest N commits only (default: {DEFAULT_MAX_COMMITS:,})",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _make_output_safe()
    theme = THEMES.get(args.theme)
    no_color = True if args.theme == "mono" else None
    console = Console(record=bool(args.save), theme=theme, no_color=no_color)
    errors = Console(stderr=True, theme=theme, no_color=no_color)

    rules = all_rules()
    if args.list_rules:
        table = Table("id", "roast", title="Roast rules")
        for current in rules:
            table.add_row(current.id, f"{current.emoji} {current.title}")
        console.print(table)
        return 0

    if args.rule:
        known = {r.id: r for r in rules}
        unknown = [r for r in args.rule if r not in known]
        if unknown:
            errors.print(f"[red]Unknown rule: {', '.join(unknown)}[/]. Try --list-rules.")
            return 2
        rules = [known[r] for r in args.rule]

    try:
        repo = scan(args.path, max_commits=args.max_commits)
    except ScanError as error:
        errors.print(f"[red]{error}[/]")
        return 2

    report = roast(repo, rules)
    limit = None if args.all else MAX_SHOWN
    if args.json:
        print(to_json(report, args.spice, limit))
        return 0

    render(report, console, args.spice, limit)
    if args.save:
        try:
            save(console, args.save)
        except (ValueError, OSError) as error:
            errors.print(f"[red]Couldn't save: {error}[/]")
            return 2
        console.print(
            f"[green]Saved your roast to {args.save}[/]. Post it, no cap: #roastmyrepo 🔥"
        )
    return 0


def _make_output_safe() -> None:
    """Old Windows consoles can't print emoji: show '?' instead of crashing."""
    for stream in (sys.stdout, sys.stderr):
        encoding = (getattr(stream, "encoding", None) or "").lower().replace("-", "")
        if encoding != "utf8" and hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
