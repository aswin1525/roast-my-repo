from roast_my_repo.rule import Roast, plural, rule

JUNK_FOLDERS = frozenset(
    {"node_modules", "__pycache__", ".venv", "venv", ".pytest_cache", ".mypy_cache", ".gradle"}
)
JUNK_NAMES = frozenset({".ds_store", "thumbs.db", "desktop.ini"})
JUNK_SUFFIXES = frozenset({".pyc", ".pyo", ".class", ".o", ".obj"})


def junk_kind(file) -> str | None:
    for folder in file.folders:
        if folder.lower() in JUNK_FOLDERS:
            return folder + "/"
    if file.name.lower() in JUNK_NAMES:
        return file.name
    if file.suffix in JUNK_SUFFIXES:
        return "*" + file.suffix
    return None


@rule("Committed junk", emoji="🚮")
def committed_junk(repo):
    kinds = {}
    for file in repo.files:
        kind = junk_kind(file) if file.tracked else None
        if kind:
            kinds[kind] = kinds.get(kind, 0) + 1
    if not kinds:
        return None
    total = sum(kinds.values())
    names = ", ".join(sorted(kinds, key=lambda k: -kinds[k])[:3])
    if "node_modules/" in kinds:
        hot = "node_modules is committed. Your repo is 99% other people's code. The ick. 🤢"
    else:
        hot = f"{plural(total, 'junk file')} committed. This repo is giving junk drawer."
    return Roast(
        burn=f"You committed {names}. Git is not your storage unit, bestie.",
        mild=f"{plural(total, 'generated file')} snuck into git ({names}). Easy cleanup!",
        hot=hot,
        tip="Add them to .gitignore, then `git rm -r --cached`.",
        evidence=f"{plural(total, 'tracked file')} that tools generate: {names}",
        severity=3 if "node_modules/" in kinds else 2 if total >= 50 else 1,
    )
