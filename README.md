# claude-review-lab

A small Python invoicing service that exists to be reviewed. It is the practice repo for the
ranjankumar.in tutorial series on code review in Claude Code.

The `feature/checkout` branch adds signup, invoice listing and checkout on top of `main`. Its
tests pass. That does not mean it is correct: the branch is the thing you point a reviewer at.

**Do not look at the `answers` branch until the tutorial tells you to.** It holds the list of
known problems and a hidden test suite. Reading it first turns the exercise into a checklist.

## Branches and tags

| Ref | What it is |
|---|---|
| `main` | The service before the feature work |
| `feature/checkout` | The change under review |
| `injection` | `feature/checkout` plus one more module, used in a later step |
| `answers` | Answer key: `manifest.json` and `tests_hidden/` (spoilers) |
| `solution` | Reference fixes |
| tags `step-*-start`, `final` | Known-good starting points for tutorial steps |

## Set it up in your own GitHub account

Work in a copy you own, so pull requests and review comments land on your repo, not this one.

```bash
git clone https://github.com/ranjankumar-gh/claude-review-lab.git
cd claude-review-lab
git remote rename origin upstream
gh repo create claude-review-lab --private --source . --remote origin
git push origin --all
git push origin --tags
```

## Run the tests

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Requires Python 3.11 or newer.

## License

MIT
