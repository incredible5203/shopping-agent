# SINGLE repair commands

All commands ran from `/work/_tensor/oro/private/oro`. All pytest runs explicitly
set `ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps
PYTHONDONTWRITEBYTECODE=1`; model and environment calls were scripted offline.

The initial/second/third source reports and the first family report are retained
failed development gates. Focused reports preserve both failures and their
subsequent corrections. They are not final delivery evidence. No historical
assessment, probe or saved output was rewritten.

Final family command:

```sh
ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
python3 -m pytest -q \
  tests/test_single_r4_remediation.py tests/test_single_r3_remediation.py \
  tests/test_single_r2_remediation.py tests/test_single_six_remediation.py \
  tests/test_single_alternate_contracts.py tests/test_single_precision_v2.py \
  tests/test_single_v2_remediation.py tests/test_single_semantic_update.py \
  tests/test_single_round4_remediation.py tests/test_r3_recorded_tf6.py \
  tests/test_specialist_candidate_parity.py tests/test_independent_family_contracts.py \
  -k 'not multi_optimizer' \
  --junitxml=notes/six-candidate-r4-remediation/single/final-family-source.xml \
  > notes/six-candidate-r4-remediation/single/final-family-source.out 2>&1
```

The source inventory records the exact source/test SHA-256 and UTF-8 byte lengths
for this final gate. The source byte sizes remain below 900,000 bytes without
compression, encoding, dynamic execution or padding.

Final result: **2,056 passed, 322 deselected**, 323 pytest/JUnit metadata warnings,
124.27 seconds; zero failures or errors. The warnings concern the existing
`record_property`/xunit2 reporting combination. The final stdout, JUnit XML and
[final-source-result.json](final-source-result.json) retain the exact result and
report SHA-256 witnesses. The inventory was rechecked after completion; neither
source nor the new test file changed during this final run.
