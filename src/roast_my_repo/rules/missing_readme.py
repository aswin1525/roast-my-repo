from roast_my_repo.rule import Roast, plural, rule


@rule("Missing README", emoji="📄")
def missing_readme(repo):
    if not repo.files:
        return None
    readmes = repo.find("readme", "readme.*", top_level_only=True)
    if not readmes:
        return Roast(
            burn="No README?? Visitors are just supposed to vibe and guess what this is.",
            mild="No README yet. A quick intro would be a total W for visitors.",
            hot="No README. Giving 'trust me bro' energy. Massive red flag. 🚩",
            tip="Add a README: what it is, how to run it.",
            evidence="no README file at the top level",
            severity=3,
        )
    readme = max(readmes, key=lambda f: f.size)
    words = len(readme.text.split())
    if words >= 40 or readme.is_binary:
        return None
    return Roast(
        burn=f"Your README is {plural(words, 'word')}. That's not docs, that's a tweet.",
        mild=f"Your README is a bit short ({plural(words, 'word')}). Lowkey add a little more?",
        hot=f"A {plural(words, 'word')} README. Your situationship explains more than this.",
        tip="Add install steps and an example.",
        evidence=f"{readme.path} has {plural(words, 'word')}",
        severity=1,
    )
