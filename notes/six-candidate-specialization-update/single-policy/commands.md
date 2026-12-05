# SINGLE policy validation commands

All commands ran from `private/oro` with offline scripted inference/store
adapters. The shared test prefix was:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
```

The successive new native test runs used:

```bash
python3 -m pytest -q tests/test_single_specialization_policy.py --tb=short
```

Their separate stdout/stderr records are `first`, `oracle`, `unit-first`,
`unit-second`, `boolean-first`, `hidden-first`, `hidden-second` and
`hidden-third`. These correspond respectively to 24, 24, 34, 34, 40, 42,
42 and 42 collected paired cases. The unit/hidden development assertion
failures and the demonstrated intermediate source defects are explained in
`../single-policy.md`; no output or historical assertion was rewritten.

Input binding and the authoritative native record:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-specialization-update/single-policy/seal_inputs.py source-freeze-v4.json
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps:tests ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-specialization-update/single-policy/record_native_comparison.py notes/six-candidate-specialization-update/single-policy/native-final-v4.json
```

The native recorder's stdout/stderr are `native-final-v4.stdout` and
`native-final-v4.stderr`. It reads exact common source bytes with `git show`
at `d90ceede6513bab0a37c72b6f77636b3f3343eef` and validates their SHA-256
before loading. Its earlier runs/output names `native-comparison`,
`native-final` and `native-final-v3` remain developmental records.

The final focused gate ran after all broad development processes exited:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q \
  tests/test_single_specialization_policy.py \
  tests/test_specialist_candidate_parity.py \
  tests/test_single_precision_v2.py \
  tests/test_single_alternate_contracts.py \
  tests/test_single_six_remediation.py::test_observed_question_priority_is_stable_and_uses_actual_hints \
  tests/test_single_r3_remediation.py::test_restatement_preserves_the_actual_formula_polarity \
  tests/test_single_specialization_common.py \
  tests/test_single_partial_money_direction.py \
  -k 'not multi_optimizer' --disable-warnings --maxfail=8 \
  --junitxml=notes/six-candidate-specialization-update/single-policy/focused-final-v4.junit.xml \
  > notes/six-candidate-specialization-update/single-policy/focused-final-v4.stdout \
  2> notes/six-candidate-specialization-update/single-policy/focused-final-v4.stderr
```

It exited 0: **805 passed, 210 other-family cases deselected**, zero failures,
errors or skips. The exact selector preserves SINGLE tests whose names contain
ordinary words such as `multiple`. The 210 warnings are pytest's existing
`record_property`/JUnit-family warnings, not behavioral failures.

Post-gate input binding:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-specialization-update/single-policy/seal_inputs.py source-after-v4.json
```

All 25 input path/hash/byte records and both model-policy AST checks equal
`source-freeze-v4.json`. No further source/test/helper edit followed this gate.

Earlier broad developmental runs collected all `test_single*` family history,
the common/direction/policy tests, source parity, external family contracts
and the full recorded TF6 tests. `family-first` used `not multi_optimizer`;
`family-final` and `family-final-v3` used
`not multi_optimizer and not mixed_adaptive`. The first two exited 0 while
confirmed corrections arrived during execution. The third was interrupted
after the confirmed hint-priority repair. Their raw stdout/stderr/JUnit files
remain; none is a stable-source certificate. The root coordinator will run
its six-source gate followed by the entire rebuilt-artifact suite covering
all old assertions before delivery. No test was removed from that final gate.

The two root probes and this worker's hidden-priority probe were copied
unchanged into this directory. They are evidence only, not a test runtime
dependency. This worker performed no build, commit, paid inference, online
request, practice race, wallet or submission action.
