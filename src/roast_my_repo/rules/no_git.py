from roast_my_repo.rule import Roast, rule


@rule("No git, no backup", emoji="😱")
def no_git(repo):
    if repo.is_git or not repo.files:
        return None
    return Roast(
        burn="No git?? One bad delete and it's all gone. Living life on hard mode.",
        mild="This folder isn't using git yet. `git init` takes two seconds, bestie.",
        hot="No git. No backup. No history. Just vibes and pure delulu. 💀",
        tip="Run `git init` and push to GitHub.",
        evidence="no .git folder here or in any parent folder",
        severity=3,
    )
