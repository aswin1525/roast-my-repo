"""Run the rules against a repo and score the result."""

from __future__ import annotations

from dataclasses import dataclass, field

from roast_my_repo.rule import Roast, Rule, all_rules
from roast_my_repo.scan import Repo

MAX_SHOWN = 8  # show only the hottest roasts; the score still counts every one

# (lowest score, name, one-liner) from mildest to hottest
VERDICTS = [
    (0.0, "Ate, no crumbs", "Nothing to roast. This repo understood the assignment. 💅"),
    (0.1, "Lowkey mid", "A few L's, but the vibes are mostly immaculate."),
    (3.0, "It's giving chaos", "Some real burns in here. Fix a few and it's a W, fr."),
    (6.0, "Cooked", "This repo has been through it. Touch grass, then touch the code."),
    (8.5, "Absolutely cooked", "Call the fire department. Then call a code reviewer. 💀"),
]


@dataclass(frozen=True)
class Finding:
    rule: Rule
    roast: Roast


@dataclass
class Report:
    repo: Repo
    findings: list[Finding] = field(default_factory=list)
    crashed: list[tuple[Rule, str]] = field(default_factory=list)  # (rule, error message)

    def hottest(self, limit: int | None = MAX_SHOWN) -> list[Finding]:
        """The `limit` most severe findings (all if None), still mildest first."""
        if limit is None or len(self.findings) <= limit:
            return list(self.findings)
        by_heat = sorted(self.findings, key=lambda f: (-f.roast.severity, f.rule.id))
        keep = {id(f) for f in by_heat[:limit]}
        return [f for f in self.findings if id(f) in keep]

    @property
    def score(self) -> float:
        """0 to 10: how roasted the repo is, counting every finding (shown or not)."""
        total = sum(f.roast.severity for f in self.findings)
        return round(min(10.0, total / 1.5), 1)

    @property
    def verdict(self) -> tuple[str, str]:
        name, line = VERDICTS[0][1:]
        for lowest, verdict_name, verdict_line in VERDICTS:
            if self.score >= lowest:
                name, line = verdict_name, verdict_line
        return name, line


def roast(repo: Repo, rules: list[Rule] | None = None) -> Report:
    """Run every rule. A rule that crashes is reported, never fatal."""
    report = Report(repo)
    for current in all_rules() if rules is None else rules:
        try:
            result = current.check(repo)
        except Exception as error:  # noqa: BLE001 - one broken rule must not spoil the roast
            report.crashed.append((current, f"{type(error).__name__}: {error}"))
            continue
        if result is not None:
            report.findings.append(Finding(current, result))
    # Build up to the hottest burn, like a good comedy set.
    report.findings.sort(key=lambda f: (f.roast.severity, f.rule.id))
    return report
