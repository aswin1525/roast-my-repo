import re
from collections import Counter

from roast_my_repo.rule import Roast, percent, plural, rule

LAZY = frozenset(
    {
        "", "wip", "fix", "fixes", "fixed", "update", "updates", "updated", "change",
        "changes", "changed", "stuff", "things", "misc", "minor", "test", "testing", "tmp",
        "temp", "asdf", "commit", "save", "done", "ok", "oops", "more", "edit", "edits",
        "initial", "work", "final", "code", "new",
    }
)  # fmt: skip


def is_lazy(subject: str) -> bool:
    words = re.sub(r"[^\w\s]", "", subject.lower()).split()
    return len(words) <= 1 and (not words or words[0] in LAZY or len(words[0]) <= 3)


@rule("Zero-rizz commit messages", emoji="😴")
def lazy_messages(repo):
    total = len(repo.commits)
    lazy = [c.subject.strip() for c in repo.commits if is_lazy(c.subject)]
    share = percent(len(lazy), total)
    if len(lazy) < 3 or share < 10:
        return None
    favourite, times = Counter(lazy).most_common(1)[0]
    favourite = favourite or "(empty)"
    return Roast(
        burn=f'"{favourite}" shows up {plural(times, "time")} in your history. '
        "It's giving NPC dialogue.",
        mild=f"{plural(len(lazy), 'commit message')} are a bit mysterious. "
        "A few more words would slay.",
        hot=f'{len(lazy)} commits that just say "{favourite}". '
        "Your git log has negative rizz. -1000 aura.",
        tip='Say what changed: "Fix login crash", not "fix".',
        evidence=f"{len(lazy)} of {total} commit messages are a single vague word",
        severity=3 if share >= 50 else 2 if share >= 25 else 1,
    )
