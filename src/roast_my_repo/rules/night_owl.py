from collections import Counter

from roast_my_repo.rule import Roast, percent, plural, rule


@rule("3 AM goblin mode", emoji="🦉")
def night_owl(repo):
    total = len(repo.commits)
    late = [c.date.hour for c in repo.commits if c.date.hour < 5]  # midnight to 4:59 AM
    share = percent(len(late), total)
    if len(late) < 3 or share < 10:
        return None
    peak = Counter(late).most_common(1)[0][0]
    count = plural(len(late), "commit")
    return Roast(
        burn=f"{count} between midnight and 5 AM. Main character energy, sleep-deprived edition.",
        mild=f"{count} after midnight. Night owl era, it's giving dedication.",
        hot=f"{count} between midnight and 5 AM. Bestie, that's not a grind, that's a cry for "
        "help. Go to sleep. 😭",
        tip="Review late-night code the next morning.",
        evidence=f"{share}% of commits were made between 00:00 and 04:59 "
        f"(busiest: {peak:02d}:00, in the author's local time)",
        severity=3 if share >= 35 else 2 if share >= 20 else 1,
    )
