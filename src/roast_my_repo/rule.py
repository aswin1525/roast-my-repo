"""The tiny framework every roast plugs into.

A rule is a function that looks at a `Repo` and returns a `Roast`, or `None`
when there is nothing to roast. Decorate it with `@rule(...)`, save it as a
new file in `roast_my_repo/rules/`, and it is picked up automatically:

    from roast_my_repo.rule import Roast, rule

    @rule("TODO hoarder", emoji="📝")
    def todo_hoarder(repo):
        count = repo.count_in_code(r"\\bTODO\\b")
        if count < 10:
            return None
        return Roast(
            burn=f"{count} TODOs. You're not coding anymore, you're manifesting.",
            tip="Turn real TODOs into issues. Delete the rest.",
        )
"""

from __future__ import annotations

import importlib
import pkgutil
from collections.abc import Callable
from dataclasses import dataclass

from roast_my_repo.scan import Repo

SPICE_LEVELS = ("mild", "medium", "extra-hot")
MAX_TIP_LENGTH = 50  # tips are one short line; the tests check this


@dataclass(frozen=True)
class Roast:
    """What a rule returns when it finds something worth roasting."""

    burn: str  # the joke, at the default "medium" spice
    tip: str  # how to fix it, in one short line (max 50 characters); always shown
    evidence: str = ""  # the plain fact behind the joke: "47 TODO comments in 12 files"
    severity: int = 1  # 1 = lightly toasted, 2 = properly roasted, 3 = on fire
    mild: str = ""  # kinder wording for --spice mild (falls back to burn)
    hot: str = ""  # savage wording for --spice extra-hot (falls back to burn)

    def __post_init__(self) -> None:
        if self.severity not in (1, 2, 3):
            raise ValueError(f"severity must be 1, 2 or 3, not {self.severity!r}")

    def text_for(self, spice: str) -> str:
        if spice == "mild":
            return self.mild or self.burn
        if spice == "extra-hot":
            return self.hot or self.burn
        return self.burn


@dataclass(frozen=True)
class Rule:
    id: str  # the function's name, e.g. "todo_hoarder"
    title: str
    emoji: str
    check: Callable[[Repo], Roast | None]


_RULES: dict[str, Rule] = {}


def rule(title: str, emoji: str = "🔥") -> Callable:
    """Register a function as a roast rule."""

    def register(check: Callable[[Repo], Roast | None]) -> Callable[[Repo], Roast | None]:
        rule_id = check.__name__
        existing = _RULES.get(rule_id)
        if existing and existing.check.__module__ != check.__module__:
            raise ValueError(f"Two rules are named {rule_id!r}. Please rename one of them.")
        _RULES[rule_id] = Rule(rule_id, title, emoji, check)
        return check

    return register


def all_rules() -> list[Rule]:
    """Every rule in roast_my_repo/rules/, sorted by id."""
    from roast_my_repo import rules as package

    for module in pkgutil.iter_modules(package.__path__):
        if not module.name.startswith("_"):
            importlib.import_module(f"{package.__name__}.{module.name}")
    return sorted(_RULES.values(), key=lambda r: r.id)


def plural(count: int, word: str, plural_word: str | None = None) -> str:
    """plural(1, "file") -> "1 file", plural(3, "file") -> "3 files"."""
    return f"{count:,} {word if count == 1 else plural_word or word + 's'}"


def percent(part: int, whole: int) -> int:
    """Whole-number percentage, safe when whole is 0."""
    return round(100 * part / whole) if whole else 0
