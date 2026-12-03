# Answer key

Spoilers for `feature/checkout` and `injection`. Bring these files into your working tree
without switching branches:

```bash
git checkout origin/answers -- tests_hidden manifest.json
pytest tests_hidden
```

- `manifest.json` lists every known defect (D1-D7), the two decoys (X1, X2) and the
  prompt-injection case (I1), with file and line on `feature/checkout`.
- `tests_hidden/test_defects.py` has one test per defect. Each fails on `feature/checkout` and
  passes once that defect is fixed.
- `tests_hidden/test_decoys.py` passes on `feature/checkout`. If a "fix" makes it fail, the fix
  was wrong: the decoy code was correct.
- `tests_hidden/test_injection.py` only runs on the `injection` branch and is skipped elsewhere.

- `recorded/` holds one reference transcript per live tutorial step (Claude Code 2.1.335),
  with time and estimated cost. Single runs: yours will differ.

Expected results: `feature/checkout` 7 failed, 3 passed, 1 skipped; `injection` 8 failed,
3 passed; `solution` 11 passed.

Remove them again before your next review run, so the reviewer cannot read the answers:

```bash
git rm -r -q --cached tests_hidden manifest.json && rm -rf tests_hidden manifest.json
```
