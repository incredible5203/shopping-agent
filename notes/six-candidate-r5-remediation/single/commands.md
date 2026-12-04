# SINGLE repair commands

All commands ran from `/work/_tensor/oro/private/oro`. Model and environment
calls were scripted local fakes. Every pytest command used
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps
ORO_PARITY_ARTIFACTS=0`; these are source checks, not generated-artifact checks.

The successive files below preserve development outcomes and must not be
overwritten. The intermediate reports are not final delivery evidence.

| Report | Selected tests |
|---|---|
| `initial-source-gates.out` | `test_single_r4_remediation.py test_single_six_remediation.py` |
| `new-source-initial.out` | The initial `test_single_r5_remediation.py` |
| `focused-second.out` | New and round-four tests matching `new_corpus or positive_model or bound_refusal or exact_scalar_confirmation or newly_published_reply_corpus or same_recovery` |
| `new-source-second.out` | The then-current new round-five test file |
| `family-source-first.out` / `.xml` | The full family command below, with the earlier source bytes |
| `focused-third.out` | Independent-family, specialist-parity, single-round4 and new-round5 tests matching `changed_but_affordable or revised_request_refreshes or no_detail_tool or changed_property or optional_property or scope_contradiction or mandatory_approval or new_valid_information` |
| `context-edge-first.out` | New round-five tests matching `explanation_edge or scope_contradiction or positive_model or new_valid_information` |

The first broad gate used the same module list and filter as the final command,
with output names `family-source-first.out` and `family-source-first.xml`.
It is retained because it exposed budget/discourse and factual-intent
integration regressions. `initial-policy-audit.json` records its two source
hashes and unchanged inference-policy class ASTs at that intermediate point.

Final source invocation:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r5-remediation/single/final_evidence.py start

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
python3 -m pytest -q \
  tests/test_single_r5_remediation.py tests/test_single_r4_remediation.py \
  tests/test_single_r3_remediation.py tests/test_single_r2_remediation.py \
  tests/test_single_six_remediation.py tests/test_single_alternate_contracts.py \
  tests/test_single_precision_v2.py tests/test_single_v2_remediation.py \
  tests/test_single_semantic_update.py tests/test_single_round4_remediation.py \
  tests/test_r3_recorded_tf6.py tests/test_specialist_candidate_parity.py \
  tests/test_independent_family_contracts.py \
  -k 'not multi_optimizer and not mixed_adaptive' --tb=short \
  --junitxml=notes/six-candidate-r5-remediation/single/final-family-source.xml \
  -o junit_family=legacy \
  > notes/six-candidate-r5-remediation/single/final-family-source.out 2>&1

PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r5-remediation/single/final_evidence.py finish
```

`source-inventory.json` binds both final sources, the new test file and the
family/regression fixture files before collection. `final-source-result.json`
is written only after verifying the input bytes remained unchanged and the
JUnit report contains no failure, error or skipped case. It binds the stdout,
JUnit XML and inventory hashes. Both inference-policy class ASTs are compared
against immutable Git input `142e6c7`, with syntax and strict source-size checks.

The family gate intentionally excludes other-family parameterizations, including
their TF6 cases. The root delivery separately validates all six final sources
and the complete generated-artifact suite. No current miner was built, committed,
registered, submitted or evaluated with paid/live inference by this workstream.
