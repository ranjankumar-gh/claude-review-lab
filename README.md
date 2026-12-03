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

Work in a private copy you own, so pull requests and review comments land on your repo,
not this one. This copies every branch and tag (a plain clone-and-push would copy only `main`):

```bash
gh repo create claude-review-lab --private
git clone --bare https://github.com/ranjankumar-gh/claude-review-lab.git lab-mirror.git
git -C lab-mirror.git push --mirror "https://github.com/$(gh api user -q .login)/claude-review-lab.git"
rm -rf lab-mirror.git        # PowerShell: Remove-Item -Recurse -Force lab-mirror.git
gh repo clone claude-review-lab
cd claude-review-lab
git switch feature/checkout
git rev-parse --abbrev-ref origin/HEAD   # should print origin/main
```

If it prints anything else, run `gh repo edit --default-branch main` and then
`git remote set-head origin --auto`. `/security-review` compares against `origin/HEAD`.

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
