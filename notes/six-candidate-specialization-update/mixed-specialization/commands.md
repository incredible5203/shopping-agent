# MIXED specialization commands

Working directory: `private/oro`.

All pytest commands used `PYTHONDONTWRITEBYTECODE=1`,
`PYTHONPATH=/tmp/oro-private-test-deps`, `ORO_PARITY_ARTIFACTS=0`, and
`python3 -m pytest -q -p no:cacheprovider`. Inference and environment calls were
scripted recording proxies; no paid or live call was made.

The immutable accepted control input is Git commit
`d90ceede6513bab0a37c72b6f77636b3f3343eef`, with both exact source hashes checked
by the new test fixture and comparison runner. Accepted export availability is
not required to reproduce the tests.

## Full source-family gate before the final X1 reserve correction

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q -p no:cacheprovider tests/test_mixed_alternate_contracts.py tests/test_mixed_round4_remediation.py tests/test_mixed_v2_remediation.py tests/test_mixed_semantic_update.py tests/test_mixed_six_remediation.py tests/test_mixed_r2_remediation.py tests/test_mixed_r3_remediation.py tests/test_mixed_r4_remediation.py tests/test_mixed_r5_remediation.py tests/test_mixed_r6_remediation.py tests/test_mixed_r7_remediation.py tests/test_mixed_r8_remediation.py tests/test_mixed_specialization_common.py tests/test_mixed_specialization_policy.py tests/test_mixed_candidate_parity.py > notes/six-candidate-specialization-update/mixed-specialization/family-gate-1.stdout 2> notes/six-candidate-specialization-update/mixed-specialization/family-gate-1.stderr
```

Result: 3,003 passed in 438.76 seconds. Inputs are checkpoint-1 X0/X1 hashes.
The policy file subsequently gained interacting-field/reserve cases. No claim
is made that this run collected those later cases or used final X1 bytes.

## Final affected source gate

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q -p no:cacheprovider tests/test_mixed_specialization_policy.py tests/test_mixed_alternate_contracts.py tests/test_mixed_specialization_common.py tests/test_mixed_r8_remediation.py tests/test_mixed_round4_remediation.py tests/test_mixed_candidate_parity.py > notes/six-candidate-specialization-update/mixed-specialization/final-affected-source-gate.stdout 2> notes/six-candidate-specialization-update/mixed-specialization/final-affected-source-gate.stderr
```

Source/test manifests before this gate are in `final-source-freeze.json`;
the final result/hash comparison is in `final-source-check.json`. Result:
1,229 passed in 164.42 seconds, with every owned source/test hash unchanged.

## Final native causal episode record

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-specialization-update/mixed-specialization/native-policy-comparisons.py > notes/six-candidate-specialization-update/mixed-specialization/native-policy-comparisons-final.stdout 2> notes/six-candidate-specialization-update/mixed-specialization/native-policy-comparisons-final.stderr
```

The runner records 68 actual entrypoint episodes and four native-state witnesses
with source hashes before/after, exact actions, owner telemetry, and explicit
mock-model limitations. Earlier comparison JSON files are retained as historical
prior-source / smaller-corpus outputs. The final JSON is authoritative.

Syntax was checked with `ast.parse`; the `InferenceModelPolicy` AST was compared
against the accepted Git source with `ast.dump(...,include_attributes=False)`.
Both trial sources are below 900,000 UTF-8 bytes. `git diff --check` was scoped to
the two owned sources and authorized current identity assertion.
