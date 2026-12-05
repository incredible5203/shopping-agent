# R2 direction audit/correction commands

Run from `private/oro`, with all inference/store adapters offline:

```bash
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=/tmp/oro-private-test-deps
export ORO_PARITY_ARTIFACTS=0

python3 notes/six-candidate-specialization-update/single-common/lower-direction-audit.py
python3 notes/six-candidate-specialization-update/single-common/mixed-lower-direction-audit.py
python3 notes/six-candidate-specialization-update/single-common/negative-meaning-audit.py
```

Each audit's stdout/stderr/JSON has its corresponding base name. The source
hash in every episode is authoritative; `b75375b` identifies the provisional
common base, not an assertion that later working source equals that Git tree.
Original audit outputs are preserved unchanged.

After the finite SINGLE correction:

```bash
python3 notes/six-candidate-specialization-update/single-common/lower-direction-audit.py lower-direction-fixed.json
python3 -m pytest -q tests/test_single_partial_money_direction.py tests/test_single_specialization_common.py tests/test_single_r8_remediation.py --disable-warnings --maxfail=4
python3 notes/six-candidate-specialization-update/single-common/seal_inputs.py direction-source-freeze.json
```

The first development gate passed 1,098 cases (`direction-first.stdout`). The
source freeze additionally includes the actual negative-meaning regression.
The generic binder preserves its historical approved-policy anchor `60a8794`;
this direction correction's source base and imported hashes are independently
recorded by the audit and parent commit inventory.

The first frozen run used the broad selector `-k 'not multi'` and passed 1,296
cases (`direction-final.*`), inadvertently omitting SINGLE function names
containing `multiple`. The authoritative precise selection is:

```bash
python3 -m pytest -q \
  tests/test_single_partial_money_direction.py \
  tests/test_single_specialization_common.py \
  tests/test_single_r8_remediation.py \
  tests/test_specialist_candidate_parity.py \
  -k 'not multi_optimizer' --disable-warnings --maxfail=4 \
  --junitxml=notes/six-candidate-specialization-update/single-common/direction-final-v2.junit.xml \
  > notes/six-candidate-specialization-update/single-common/direction-final-v2.stdout \
  2> notes/six-candidate-specialization-update/single-common/direction-final-v2.stderr
```

The corresponding post-run binding is `direction-source-after.json`; it must
equal the entire 19-record pre-run `direction-source-freeze.json`. The final
JUnit attributes and equality check are retained in `direction-result.json`.
Neither the selector correction nor this documentation changes source/tests.
