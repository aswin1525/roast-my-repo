"""Spots files that usually hold passwords or keys. It only looks at file names:
the contents of these files are never read out or printed."""

from roast_my_repo.rule import Roast, plural, rule

SAFE_ENV_ENDINGS = frozenset({"example", "sample", "template", "dist", "defaults", "test"})
KEY_NAMES = frozenset({"id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials.json"})
KEY_SUFFIXES = frozenset({".pem", ".key", ".p12", ".pfx", ".keystore", ".jks"})
HARMLESS_NAMES = frozenset({"debug.keystore"})  # Android's public, shared debug key


def looks_secret(file) -> bool:
    name = file.name.lower()
    if name == ".env":
        return True
    if name.startswith(".env."):
        return name.rsplit(".", 1)[1] not in SAFE_ENV_ENDINGS
    if name in HARMLESS_NAMES:
        return False
    if file.suffix == ".key" and file.is_binary:  # a Keynote slideshow, not a key
        return False
    return name in KEY_NAMES or file.suffix in KEY_SUFFIXES


@rule("Secrets alert", emoji="🙈")
def secrets_alert(repo):
    if not repo.is_git:
        return None
    secrets = [f for f in repo.files if looks_secret(f) and not f.is_vendored]
    committed = [f.path for f in secrets if f.tracked]
    if committed:
        shown = ", ".join(committed[:3])
        return Roast(
            burn=f"You committed {shown}. Hackers are eating good tonight. 🍿",
            mild=f"{shown} is in git. Let's get it out of there and keep your keys safe, bestie.",
            hot=f"{shown} is committed. You didn't leak your secrets, you posted them. "
            "Caught in 4K. 📸",
            tip="`git rm --cached` it, then change those keys.",
            evidence=f"{plural(len(committed), 'file')} that usually hold secrets are committed",
            severity=3,
        )
    exposed = [f.path for f in secrets]  # untracked and not ignored either
    if not exposed:
        return None
    shown = ", ".join(exposed[:3])
    return Roast(
        burn=f"{shown} isn't in .gitignore. One `git add .` and it's game over, no cap.",
        mild=f"{shown} isn't in .gitignore yet. Adding it keeps your secrets safe.",
        hot=f"{shown} isn't ignored. Your secrets are one `git add .` away from going viral. 🚩",
        tip="Add it to .gitignore now.",
        evidence=f"{plural(len(exposed), 'secret-looking file')} not covered by .gitignore",
        severity=2,
    )
