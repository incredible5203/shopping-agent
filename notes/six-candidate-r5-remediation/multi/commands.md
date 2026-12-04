# MULTI fifth-repair validation commands

Working directory: `/work/_tensor/oro/private/oro`.
All commands use local scripted inference and existing published fixtures.

The preserved evolving-source runs were:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_multi_r5_remediation.py --tb=short > notes/six-candidate-r5-remediation/multi/first-new-tests.out 2>&1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_multi_r5_remediation.py tests/test_multi_r4_remediation.py --tb=short > notes/six-candidate-r5-remediation/multi/second-source-tests.out 2>&1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_multi_r5_remediation.py tests/test_multi_r4_remediation.py --tb=short > notes/six-candidate-r5-remediation/multi/third-source-tests.out 2>&1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_multi_r5_remediation.py tests/test_multi_r4_remediation.py --tb=short > notes/six-candidate-r5-remediation/multi/fourth-source-tests.out 2>&1
```

The first broad command used the same `final-family-source` destination before
that failed run's complete stdout/XML were preserved as
`first-broad-family-source-failed.out` and `.xml`. No failed bytes were discarded.
The final source run used the commands below, after restoring the omitted
acquisition head and correcting negative-courtesy direction:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r5-remediation/multi/validate_sources.py > notes/six-candidate-r5-remediation/multi/source-validation.out
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_multi*.py tests/test_specialist_candidate_parity.py -k 'not single_precision' --tb=short --junitxml=notes/six-candidate-r5-remediation/multi/final-family-source.xml -o junit_family=legacy > notes/six-candidate-r5-remediation/multi/final-family-source.out 2>&1
```

The pre-guard 1565-pass stdout, XML, source-validation and result files were
preserved as `pre-payable-guard-*`. Four focused boundary-state fault-injection
cases then checked changed payable, literal unit, quantity/epoch and expiry.
Their first expiry fixture left a valid retained measurement; its failed output
is preserved as `payable-guard-focused-fixture-failed.out`. The corrected focused
run is `payable-guard-focused.out` (4 passed). These injections are guard tests,
not purported new store receipts. The full command above was then repeated from
new source preflight on stable final source bytes.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_multi_r5_remediation.py -k saved_frontier_refusal --tb=short > notes/six-candidate-r5-remediation/multi/payable-guard-focused.out 2>&1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r5-remediation/multi/record_final_source.py > notes/six-candidate-r5-remediation/multi/final-source-record.out
```

Final result: **1569 passed, 210 other-family cases deselected**, 109.50 seconds,
exit 0; zero failures, errors or skips. This includes **228** new entrypoint
cases. Source hashes in `source-validation.json` matched after the complete gate;
`final-source-result.json` authenticates the output/XML and new test bytes.

The family worker performed no build or Git commit and changed no historical
test/review/probe/output/baseline/control. Joint generated-artifact acceptance
must follow the root's committed-input build process.
