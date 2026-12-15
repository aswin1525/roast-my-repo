import re

from roast_my_repo.rule import Roast, plural, rule

TEST_FOLDERS = frozenset({"test", "tests", "spec", "specs", "__tests__", "testing"})
TEST_FILE = re.compile(
    r"(^test_.*\.py$|_test\.(py|go|rb|exs?)$|\.(test|spec)\.[jt]sx?$|Tests?\.(java|kt|cs|swift)$)"
)


def is_test_file(file) -> bool:
    return bool(TEST_FILE.search(file.name)) or any(
        folder.lower() in TEST_FOLDERS for folder in file.folders
    )


@rule("No tests, just vibes", emoji="🧪")
def no_tests(repo):
    code = repo.code_files
    if len(code) < 5 or any(is_test_file(f) for f in repo.files):
        return None
    count = plural(len(code), "code file")
    return Roast(
        burn=f"{count} and zero tests. You're really just trusting the vibes, huh?",
        mild="No tests yet. Adding a few would be a big W for future you.",
        hot=f"{count}, 0 tests. Shipping straight to prod on pure delulu energy. 💀",
        tip="Write one test for your main feature.",
        evidence=f"{count}, no test files or test folders found",
        severity=3 if len(code) >= 50 else 2,
    )
