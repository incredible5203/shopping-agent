# SINGLE common validation commands

All commands ran from `private/oro` on master. Every inference/store adapter is
offline. The shared prefix was:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
```

Development runs (their outputs are immutable records, not final certificates):

```bash
python3 -m pytest -q tests/test_single_r8_remediation.py --disable-warnings --maxfail=4
python3 -m pytest -q tests/test_single_specialization_common.py --disable-warnings --maxfail=5
python3 -m pytest -q tests/test_single_specialization_common.py --disable-warnings --maxfail=4
python3 -m pytest -q tests/test_single_specialization_common.py -k refusal --disable-warnings --maxfail=4
python3 -m pytest -q tests/test_single_specialization_common.py tests/test_single_r8_remediation.py --disable-warnings --maxfail=4 --junitxml=notes/six-candidate-specialization-update/single-common/focused-final.junit.xml
python3 notes/six-candidate-specialization-update/single-common/replay_suite_shape.py
```

Outputs are named `r8-first`, `new-first`, `new-second`, `refusal-whole`,
`focused-final`, `new-third`, `suite-shape` and `suite-shape-second` respectively.
The focused-final filename predates a subsequent fixture correction and is
explicitly developmental. The suite reporter's first strict BUY assertion was
incorrect for global cheapest on incomplete BM25 search. Its original stderr
is retained; the second output reports all four episode outcomes and requires
actual successful compilation. The original plain requests complete normally.

The first long family run used the same file selection as the final command
below, with `family-first` output paths. It collected the earlier new fixture
that wrongly called `not reaching` uncertain. That fixture was corrected;
its five stopped failures and 3,761 passes are preserved unchanged. Source
edits during that developmental run also mean it is not a stable-input gate.

Stable input binding:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-specialization-update/single-common/seal_inputs.py source-freeze.json
```

The complete native family/parity selection after the input binding:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q \
  tests/test_single_precision_v2.py tests/test_single_alternate_contracts.py \
  tests/test_single_semantic_update.py tests/test_single_v2_remediation.py \
  tests/test_single_round4_remediation.py tests/test_single_six_remediation.py \
  tests/test_single_r2_remediation.py tests/test_single_r3_remediation.py \
  tests/test_single_r4_remediation.py tests/test_single_r5_remediation.py \
  tests/test_single_r6_remediation.py tests/test_single_r7_remediation.py \
  tests/test_single_r8_remediation.py tests/test_single_specialization_common.py \
  tests/test_specialist_candidate_parity.py -k 'not multi' --disable-warnings \
  --maxfail=5 --junitxml=notes/six-candidate-specialization-update/single-common/family-final.junit.xml \
  > notes/six-candidate-specialization-update/single-common/family-final.stdout \
  2> notes/six-candidate-specialization-update/single-common/family-final.stderr
```

An initial `python3 -m py_compile` check failed because Python attempted to
write into the pre-existing nonwritable `__pycache__`. Source syntax was checked
through `ast.parse` in the input binder and through the actual imports/tests
instead. No cache permission, existing test or source assertion was changed
to work around that environment behavior.

After the final pytest process exited 0:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-specialization-update/single-common/seal_inputs.py source-after-final.json
```

All 18 path/hash/byte records equalled `source-freeze.json`; `result.json`
retains the actual JUnit totals (4,109 passes, zero failures/errors/skips).
