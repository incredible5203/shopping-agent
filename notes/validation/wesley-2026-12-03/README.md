# Wesley implementation validation

This directory retains the final offline output and the exact previous
validation reports before the new implementation replaced their current
paths. It does not replace the original Wesley counterexample evidence.

- [Current implementation](../../wesley-remediation.md) explains behavior,
  authority requirements, conflicts and remaining semantic limits.
- [Current offline record](../../offline-validation.json) contains the exact
  command, environment, 657-test result, per-file counts, source hashes and
  candidate hashes/sizes.
- [Pytest output](pytest-output.txt) and [JUnit results](pytest-results.xml)
  retain the final successful run, **657 passed in 9.39s**.
- [Current delivery verification](../../strategy-delivery-validation.json)
  binds exact rebuilds, family identities, preserved bases and donor hashes.
- [Archive verification](../../../winners/verification.json) records the
  separate read-only source/link consistency checks; source execution is false.
- [Previous offline record](previous-offline-validation.json) is the original
  344-test report, preserved byte for byte from the parent commit.
- [Previous delivery record](previous-strategy-delivery-validation.json) is
  the preceding delivery report, preserved byte for byte from the parent.

The parent commit is `7235cee`. Existing evidence under
`notes/review-evidence/wesley-2026-12-03` and
`notes/review-evidence/wesley-reply-2026-12-03` remains unchanged and describes
the reviewed historical snapshots. Current candidates are development
outputs, not promoted v1 bases.

The full suite includes 12 tests of the three actual rebuilt candidates and
six guarded budget traces across those families. The positive trace searches
25 hits, opens one, obtains the mandatory complete quote, asks exact approval,
and buys in five actions. Its synthetic tool explicitly supplies the scoped
price guarantee. Removing that guarantee leaves 24 unresolved hits and
withholds purchase. These traces are not a model or live performance result.

Validation commands, from `private/oro`:

```bash
python3 prepare_miners.py
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests
python3 verify_strategy_delivery.py
python3 winners/verify_archive.py
git diff --check
```

`/tmp/oro-private-test-deps` was an existing offline dependency directory used
for this session. A normal development environment can instead install
`requirements-dev.txt` in its virtual environment. The JSON record retains
the exact interpreter, temporary base directory and JUnit arguments used.

No network, paid inference, practice evaluation, wallet action, submission or
archived winner execution occurred. Offline checks do not establish server
acceptance, hidden-needs recall, race scores or provider timing adequacy.
