from roast_my_repo.rule import Roast, rule

LIMIT = 1_500


@rule("Mega commit", emoji="💣")
def mega_commit(repo):
    # The very first commit often imports a whole project at once, so skip it.
    later = repo.commits[1:]
    if not later:
        return None
    biggest = max(later, key=lambda c: c.changed)
    if biggest.changed < LIMIT:
        return None
    lines = f"{biggest.changed:,}"
    subject = biggest.subject if len(biggest.subject) <= 50 else biggest.subject[:47] + "..."
    return Roast(
        burn=f"One commit changed {lines} lines. Your reviewer saw it and left you on read.",
        mild=f"Your biggest commit changed {lines} lines. Smaller ones are easier to review.",
        hot=f"{lines} lines in ONE commit. That's not a commit, that's a whole season finale.",
        tip="One idea per commit.",
        evidence=f'{biggest.sha[:7]} "{subject}": +{biggest.added:,} / -{biggest.deleted:,} '
        f"lines in {biggest.files_changed} files",
        severity=3 if biggest.changed >= 20_000 else 2 if biggest.changed >= 5_000 else 1,
    )
