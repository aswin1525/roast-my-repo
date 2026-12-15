from roast_my_repo.rule import Roast, plural, rule

MARKERS = r"\b(?:TODO|FIXME|HACK|XXX)\b"


@rule("TODO hoarder", emoji="📝")
def todo_hoarder(repo):
    per_file = repo.matches_in_code(MARKERS)
    count = sum(per_file.values())
    if count < 10:
        return None
    severity = 3 if count >= 100 else 2 if count >= 30 else 1
    return Roast(
        burn=f"{count} TODOs. You're not coding anymore, you're manifesting. 💀",
        mild=f"{count} TODOs on the list. Lowkey a W that you wrote them down.",
        hot=f"{count} TODOs and not one of them is getting done. Delulu is NOT the solulu.",
        tip="Turn real TODOs into issues. Delete the rest.",
        evidence=f"{plural(count, 'TODO/FIXME/HACK comment')} in {plural(len(per_file), 'file')}",
        severity=severity,
    )
