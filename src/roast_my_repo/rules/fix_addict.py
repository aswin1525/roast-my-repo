import re

from roast_my_repo.rule import Roast, percent, rule

FIX_WORDS = re.compile(r"\b(?:fix(?:e[sd]|ing)?|bug(?:fix)?|hotfix|patch(?:ed)?)\b", re.IGNORECASE)


@rule("Fix addict", emoji="🔧")
def fix_addict(repo):
    total = len(repo.commits)
    if total < 10:
        return None
    fixes = sum(1 for c in repo.commits if FIX_WORDS.search(c.subject))
    share = percent(fixes, total)
    if share < 30:
        return None
    return Roast(
        burn=f"{share}% of your commits are fixes. The bugs are living in your code rent free.",
        mild=f"{share}% of your commits are fixes. Healing era, we love to see it.",
        hot=f"{share}% fixes?? The bugs have more screen time than the features. We're so cooked.",
        tip="Add a test with every fix.",
        evidence=f"{fixes} of {total} commit messages mention a fix, bug or patch",
        severity=3 if share >= 60 else 2 if share >= 45 else 1,
    )
