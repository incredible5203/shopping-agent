# MIXED common validation commands

Run from `private/oro`. All runs use scripted offline proxies and new evidence
paths; no historical output is overwritten. The common environment prefix is:

```bash
env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
```

The final stable source gate is:

```bash
env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q -p no:cacheprovider tests/test_mixed_r8_remediation.py tests/test_mixed_specialization_common.py tests/test_mixed_alternate_contracts.py tests/test_mixed_round4_remediation.py --tb=short
```

Its unedited stdout/stderr are `final-affected-source-gate.stdout` and `.stderr`:
1016 passed in 163.98 seconds. `source-freeze-v2.json` precedes that run;
`final-input-check.json` confirms all four inputs still match afterward.

The following earlier commands are retained as development attempts, each
with the matching named `.stdout`/`.stderr` files:

| Record | Pytest selection |
| --- | --- |
| first-regression | `test_mixed_r8_remediation.py test_mixed_alternate_contracts.py --tb=short` |
| focused-first-failure | `test_mixed_r8_remediation.py --tb=short -x` |
| focused-regression-v2/v3 | `test_mixed_r8_remediation.py --tb=short -x` |
| focused-regression-v4 | `test_mixed_r8_remediation.py test_mixed_specialization_common.py --tb=short -x` |
| common-first/common-v2 | `test_mixed_specialization_common.py --tb=short -x` |
| money-null-cap-first | `test_mixed_specialization_common.py -k money --tb=short -x` |
| profile-first | `test_mixed_specialization_common.py -k profile --tb=short` |
| generic-first | `test_mixed_specialization_common.py -k generic --tb=short -x` |
| later-debt-first/second/third | `test_mixed_specialization_common.py -k later_source --tb=short` |
| family-gate-first/final | `tests/test_mixed_*.py --tb=short` |

Every test filename in the table resolves under `tests/`. The first broad
family run passed 2817 tests, the second 2821; their source/test input sets
precede the final later-money change, so neither substitutes for the stable
final affected gate or the root's complete generated-artifact run.

The matrix adapter replays call `development_matrix.load`, `.scenarios` and
`.run` directly for X0/X1. `matrix-adapter-pilot-1` uses `scenarios()[::16]`;
the first/final full replays use all 96 scenarios for each candidate. The
final JSON includes the before/after SHA-256 of `development_matrix.py`, every
actual candidate hash and all returned actions/events. The decisions and
fixture correction are described in `../matrix-mixed-adapter.md`.

`matrix-state-first` runs C6/X0, C2/X0 and C2/X1 with subclasses that capture
the actual native state after the real entrypoint. `later-state-first` and
`later-state-second` capture the separate later-money failure. The first
later-state reporter attempted JSON with tuple-key dictionaries and failed;
the second prints `repr` without changing the execution. Both original raw
outputs are preserved. These debugging records are not extra scored episodes.
