from roast_my_repo.rule import Roast, plural, rule

LIMIT = 1_000


@rule("Main character file", emoji="🐘")
def giant_file(repo):
    giants = sorted((f for f in repo.code_files if f.lines >= LIMIT), key=lambda f: -f.lines)
    if not giants:
        return None
    biggest = giants[0]
    lines = f"{biggest.lines:,}"
    others = len(giants) - 1
    evidence = f"{biggest.path}: {lines} lines"
    if others:
        evidence += f" (plus {plural(others, 'other file')} over {LIMIT:,} lines)"
    return Roast(
        burn=f"{biggest.name} is {lines} lines. That's not a file, that's the whole cinematic "
        "universe.",
        mild=f"{biggest.name} is {lines} lines. Splitting it up would be a W.",
        hot=f"{biggest.name}: {lines} lines of pure brainrot. Opening it is a jump scare. 💀",
        tip="Split it into smaller files.",
        evidence=evidence,
        severity=3 if biggest.lines >= 5_000 else 2 if biggest.lines >= 2_000 else 1,
    )
