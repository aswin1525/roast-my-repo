# Contributing to roast-my-repo 🔥

Thank you for being here! Whether this is your first pull request ever or your
thousandth, you're welcome. No question is too small.

## Ways to help

- 🔥 **Add a new roast.** The most fun one. See the guide below.
- 😂 **Make a roast funnier.** Better lines are always welcome.
- 🐛 **Fix a bug** or ✍️ **improve the docs.**
- 💡 **Suggest an idea** with a [New roast idea](https://github.com/aswin1525/roast-my-repo/issues/new/choose) issue.

New here? Pick an issue labelled
[`good first issue`](https://github.com/aswin1525/roast-my-repo/labels/good%20first%20issue)
and comment *"I'd like to work on this"* so nobody else picks it up at the same time.

## Set up (about 5 minutes)

1. **Fork** the repo on GitHub (button at the top right), then clone your fork:

   ```bash
   git clone https://github.com/<your-username>/roast-my-repo
   cd roast-my-repo
   ```

2. **Create a virtual environment and install** the project with its dev tools:

   ```bash
   python -m venv .venv
   # Windows:      .venv\Scripts\activate
   # macOS/Linux:  source .venv/bin/activate
   pip install -e ".[dev]"
   ```

3. **Check that it works:**

   ```bash
   pytest      # all tests should pass
   roast .     # roast this very repo
   ```

## Write your first roast

### 1. Create one file

Make `src/roast_my_repo/rules/<your_roast>.py`. The function name becomes the roast's id
(`roast --rule <your_roast>`). Nothing else needs to change: new files are found automatically.

```python
from roast_my_repo.rule import Roast, plural, rule


@rule("Console.log enjoyer", emoji="🪵")
def console_log(repo):
    count = repo.count_in_code(r"console\.log\(")
    if count < 20:
        return None  # nothing to roast: stay quiet
    return Roast(
        burn=f"{count} console.logs. Debugging on pure vibes, I see.",  # medium
        mild=f"{count} console.logs left behind. Quick cleanup?",  # --spice mild
        hot=f"{count} console.logs. Your browser console is a group chat now.",  # extra-hot
        tip="Delete them or use a real logger.",  # one short line, max 50 characters
        evidence=f"{plural(count, 'console.log call')}",  # the plain fact behind the joke
        severity=1,  # 1, 2 or 3 (see below)
    )
```

### 2. What `repo` gives you

| What | Contains |
|---|---|
| `repo.files` | every file: `.path`, `.name`, `.suffix`, `.lines`, `.text`, `.depth`, `.tracked` |
| `repo.code_files` | only hand-written code (no `node_modules`, lock files or minified files) |
| `repo.commits` | oldest first: `.subject`, `.date` (author's local time), `.added`, `.deleted`, `.changed` |
| `repo.find("readme*")` | files whose name matches a pattern (ignores case) |
| `repo.count_in_code(regex)` | total regex matches across code files |
| `repo.matches_in_code(regex)` | the same, per file |
| `repo.is_git` | `False` for plain folders |

Helpers in `roast_my_repo.rule`: `plural(3, "file")` gives `"3 files"`, `percent(1, 4)` gives `25`.

### 3. The house rules ✅

- **Return `None`** when there's nothing to roast, including on an empty repo.
- **Three spice levels:** `mild` is kind and safe for work, `burn` is medium, `hot` is extra-hot.
- **Gen Z voice is welcome:** *it's giving*, *no cap*, *we're cooked*, *-1000 aura*.
- **`tip` is one short line, 50 characters max.** The tests check this.
- **`severity`:** 1 = lightly toasted, 2 = properly roasted, 3 = on fire (security problems, missing basics).
- **Roast code, never people.** No names, and no jokes about anyone's identity, looks, gender,
  race, religion or background. Funny, not mean.
- **Never print the contents of files that could hold secrets.** File names only.

### 4. Test it

Add a test to `tests/test_rules.py`. `fake_repo` builds a pretend repo, so no git is needed:

```python
def test_console_log():
    noisy = fake_repo({"app.js": "console.log(1)\n" * 25})
    assert_full_roast(check("console_log", noisy), 1)
    assert check("console_log", fake_repo({"app.js": "console.log(1)\n"})) is None
```

Then run:

```bash
pytest                          # everything passes, including the checks every roast gets
ruff check . && ruff format .   # lint and format
roast --rule console_log --all  # see your roast for real
```

### 5. Open a pull request

1. Commit with a clear message. (Yes, we will roast `wip`. 😉)
2. Push to your fork and open a pull request. The template has a short checklist.
3. A maintainer will review it, usually within a few days. Small follow-up changes are normal!

## Project layout

```text
src/roast_my_repo/
├── rules/       ⭐ one file per roast — this is where you'll work
├── rule.py      Roast, @rule and helpers
├── scan.py      reads files and git history into a Repo
├── report.py    runs the rules and works out the score
├── render.py    colourful output, SVG/HTML/text export
└── cli.py       the `roast` command
tests/           pytest tests; helpers.py has fake_repo and fake_commit
scripts/         make_demo.py regenerates docs/demo.svg
```

## Code of Conduct

Everyone taking part agrees to our [Code of Conduct](CODE_OF_CONDUCT.md). In short: we roast
code, never people.
