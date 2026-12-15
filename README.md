<div align="center">

# 🔥 roast-my-repo

**Your code has been talking behind your back. Time to hear it.**

`roast` scans any project and roasts it with Gen Z energy: TODO hoarding, 3 AM commits,
zero-rizz commit messages, committed `.env` files. Then it tells you how to fix each one in a single short line.

[![CI](https://github.com/aswin1525/roast-my-repo/actions/workflows/ci.yml/badge.svg)](https://github.com/aswin1525/roast-my-repo/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-ff69b4)](CONTRIBUTING.md)
[![Good first issues](https://img.shields.io/github/issues/aswin1525/roast-my-repo/good%20first%20issue?label=good%20first%20issues&color=7057ff)](https://github.com/aswin1525/roast-my-repo/labels/good%20first%20issue)

<img src="docs/demo.svg" alt="roast-my-repo roasting a messy project at extra-hot spice" width="760">

</div>

## ⚡ Try it in 10 seconds

```bash
pip install git+https://github.com/aswin1525/roast-my-repo
cd your-project
roast
```

Works on git repos (it reads the history too), folders inside a repo, and plain folders.
Needs Python 3.10+ and git.

## 🌶️ Pick your spice

| Command | Vibe |
|---|---|
| `roast --spice mild` | Kind and safe for work. *"Healing era, we love to see it."* |
| `roast` | Medium. *"The bugs are living in your code rent free."* |
| `roast --spice extra-hot` | No mercy. *"Your git log has negative rizz. -1000 aura."* |

## 📸 Share your roast

```bash
roast --spice extra-hot --save my-roast.svg
```

Post it with **#roastmyrepo**. You can also save `.html` or `.txt`.

<details>
<summary>All options</summary>

```text
roast [folder]          roast a folder (default: the current one)
  -s, --spice LEVEL     mild | medium | extra-hot
  --save FILE           also save the roast as .svg, .html or .txt
  --all                 show every roast, not just the 8 hottest
  -r, --rule ID         run only this roast (repeat for more)
  --list-rules          list every roast
  --json                machine-readable output
  --max-commits N       only read the latest N commits (default 5,000)
```

</details>

## 🔥 The roasts

| | Roast | Fires when… |
|---|---|---|
| 📝 | TODO hoarder | 10+ TODO / FIXME / HACK comments |
| 🐘 | Main character file | a code file over 1,000 lines |
| 😴 | Zero-rizz commit messages | lots of `wip`, `fix`, `update`, `.` |
| 🦉 | 3 AM goblin mode | lots of commits between midnight and 5 AM |
| 📄 | Missing README | no README, or a tiny one |
| 🧪 | No tests, just vibes | 5+ code files and zero tests |
| 🙈 | Secrets alert | a `.env` or key file is committed, or not ignored |
| 🚮 | Committed junk | `node_modules`, `__pycache__`, `.DS_Store` in git |
| 🔧 | Fix addict | 30%+ of commits are fixes |
| 🐇 | Folder side quest | files 9+ folders deep |
| 💣 | Mega commit | one commit that changed 1,500+ lines |
| 😱 | No git, no backup | the folder isn't in git at all |

You see the 8 hottest (`--all` shows the rest). The **roast score** from 0 to 10 counts all of them,
from *Ate, no crumbs 💅* to *Absolutely cooked 💀*.

## 🔒 Roasts code, not people

- Never reads or shows author names.
- Never prints what's inside secret files, only their names.
- Runs 100% on your machine. Nothing is uploaded.

## 🤝 Add your own roast in 5 minutes

Every roast is one small file in [`src/roast_my_repo/rules/`](src/roast_my_repo/rules).
Drop a new one in and it's picked up automatically:

```python
from roast_my_repo.rule import Roast, rule


@rule("Console.log enjoyer", emoji="🪵")
def console_log(repo):
    count = repo.count_in_code(r"console\.log\(")
    if count < 20:
        return None  # nothing to roast
    return Roast(
        burn=f"{count} console.logs. Debugging on pure vibes, I see.",
        mild=f"{count} console.logs left behind. Quick cleanup?",
        hot=f"{count} console.logs. Your browser console is a group chat now.",
        tip="Delete them or use a real logger.",
        evidence=f"{count} console.log calls",
    )
```

👉 Read **[CONTRIBUTING.md](CONTRIBUTING.md)**, then grab a
[**good first issue**](https://github.com/aswin1525/roast-my-repo/labels/good%20first%20issue).
Never contributed to open source before? Perfect. This is a great first project.

## 💜 Contributors

<a href="https://github.com/aswin1525/roast-my-repo/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=aswin1525/roast-my-repo" alt="Everyone who has contributed">
</a>

## License

[MIT](LICENSE). Roast responsibly.
