from roast_my_repo.rule import Roast, rule

LIMIT = 9  # Java's src/main/java/com/company/app/... is already 7 deep, so be generous


@rule("Folder side quest", emoji="🐇")
def rabbit_hole(repo):
    files = [f for f in repo.files if not f.is_vendored]
    if not files:
        return None
    deepest = max(files, key=lambda f: f.depth)
    depth = deepest.depth
    if depth < LIMIT:
        return None
    return Roast(
        burn=f"Your deepest file is {depth} folders down. Finding it is a whole side quest.",
        mild=f"Some files live {depth} folders deep. A flatter layout would hit different.",
        hot=f"{depth} folders deep. That's not a folder structure, that's lore. "
        "Nobody who goes in comes back.",
        tip="Flatten folders that hold just one folder.",
        evidence=deepest.path,
        severity=3 if depth >= 15 else 2 if depth >= 12 else 1,
    )
