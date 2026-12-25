"""Turn a Report into colourful terminal output (and SVG/HTML/text files)."""

from __future__ import annotations

import json
from pathlib import Path

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.rule import Rule as Divider
from rich.text import Text
from rich.theme import Theme

from roast_my_repo import PROJECT_URL, __version__
from roast_my_repo.report import MAX_SHOWN, Report

HEAT = {1: "yellow", 2: "dark_orange", 3: "red"}
FLAMES = 5


# Override only the report's existing Rich styles. Leaving the theme unset
# preserves the original terminal colours and recorded export styles.
def _palette(title: str, mild: str, medium: str, hot: str, tip: str, info: str) -> Theme:
    return Theme(
        {
            "bold magenta": f"bold {title}",
            "bold yellow": f"bold {mild}",
            "bold dark_orange": f"bold {medium}",
            "bold red": f"bold {hot}",
            "bold cyan": f"bold {info}",
            "yellow": mild,
            "red": hot,
            "green": tip,
            "cyan": info,
        }
    )


THEMES = {
    "neon": _palette("#ff44ff", "#ffff00", "#ff8800", "#ff2255", "#39ff14", "#00ffff"),
    "pastel": _palette("#d8b4fe", "#fef08a", "#fdbaaa", "#fda4af", "#a7f3d0", "#bae6fd"),
    "mono": _palette("", "", "", "", "", ""),
}


def flame_meter(score: float) -> str:
    lit = round(score / 10 * FLAMES)
    return "🔥" * lit + "·" * (FLAMES - lit)


def render(
    report: Report, console: Console, spice: str = "medium", limit: int | None = MAX_SHOWN
) -> None:
    repo = report.repo
    title = Text.assemble(("Vibe-checking ", "bold"), (repo.name, "bold magenta"))
    subtitle = Text(f"spice: {spice}", style="dim")
    console.print(Panel(title, subtitle=subtitle, box=box.HEAVY, border_style="red", expand=False))
    console.print()

    shown = report.hottest(limit)
    if not shown:
        console.print(Text("  No notes. This repo ate. 💅", style="bold cyan"))
    for finding in shown:
        roast, rule = finding.roast, finding.rule
        color = HEAT[roast.severity]
        console.print(Text(f" {rule.emoji} {rule.title}", style=f"bold {color}"))
        console.print(Text(f"   {roast.text_for(spice)}"))
        if roast.evidence:
            console.print(Text(f"   {roast.evidence}", style="dim"))
        console.print(Text(f"   💡 {roast.tip}", style="green"))
        console.print()

    held_back = len(report.findings) - len(shown)
    if held_back:
        console.print(
            Text(
                f"  +{held_back} more {'roast' if held_back == 1 else 'roasts'} held back. "
                "We're not THAT mean. Run with --all to see everything.",
                style="dim italic",
            )
        )
        console.print()

    name, line = report.verdict
    score = Text.assemble(
        ("Roast score  ", "bold"),
        (f"{report.score:.1f} / 10  ", "bold red"),
        flame_meter(report.score),
        ("  " + name, "bold"),
    )
    console.print(Panel(Group(score, Text(line, style="italic")), border_style="red", expand=False))

    if repo.nested_repos:
        shown = ", ".join(repo.nested_repos[:5]) + (", ..." if len(repo.nested_repos) > 5 else "")
        console.print(
            Text(
                f"ℹ Skipped {len(repo.nested_repos)} separate git repo(s) in here: {shown}. "
                f"Roast them one at a time, e.g. roast {repo.nested_repos[0]}",
                style="cyan",
            )
        )
    for rule, error in report.crashed:
        console.print(
            Text(
                f"⚠ The '{rule.id}' roast crashed ({error}). "
                f"Please report it: {PROJECT_URL}/issues",
                style="yellow",
            )
        )
    console.print(Divider(style="dim"))
    console.print(
        Text(f"roasted by roast-my-repo · {PROJECT_URL.removeprefix('https://')}", style="dim"),
        justify="center",
    )


def to_dict(report: Report, spice: str = "medium", limit: int | None = MAX_SHOWN) -> dict:
    name, line = report.verdict
    shown = report.hottest(limit)
    return {
        "repo": report.repo.name,
        "spice": spice,
        "score": report.score,
        "verdict": name,
        "verdict_line": line,
        "roasts": [
            {
                "id": f.rule.id,
                "title": f.rule.title,
                "emoji": f.rule.emoji,
                "severity": f.roast.severity,
                "burn": f.roast.text_for(spice),
                "evidence": f.roast.evidence,
                "tip": f.roast.tip,
            }
            for f in shown
        ],
        "held_back": len(report.findings) - len(shown),
        "crashed": [{"id": r.id, "error": e} for r, e in report.crashed],
        "nested_repos": report.repo.nested_repos,
        "version": __version__,
    }


def to_json(report: Report, spice: str = "medium", limit: int | None = MAX_SHOWN) -> str:
    return json.dumps(to_dict(report, spice, limit), indent=2)


def save(console: Console, path: str | Path) -> None:
    """Save what was printed on a recording console as .svg, .html or .txt."""
    target = Path(path)
    suffix = target.suffix.lower()
    if suffix == ".svg":
        console.save_svg(str(target), title="roast-my-repo")
    elif suffix in (".html", ".htm"):
        console.save_html(str(target))
    elif suffix == ".txt":
        console.save_text(str(target))
    else:
        raise ValueError(f"Can't save as '{suffix or target.name}'. Use .svg, .html or .txt")
