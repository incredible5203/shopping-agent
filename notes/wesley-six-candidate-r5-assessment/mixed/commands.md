# MIXED round-five assessment commands and evidence

Working directory: `/work/_tensor/oro/private/oro`.
Starting HEAD: `142e6c7d18790192dd7b8545d4a7b5b4013d194d`.
Reviewed delivery: `bc55fe9`; source checkpoint: `cc54c5b`;
committed build inputs: `8c4a90f`.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/wesley-six-candidate-r5-assessment/mixed/assess_entrypoints.py > notes/wesley-six-candidate-r5-assessment/mixed/entrypoint-run.out 2> notes/wesley-six-candidate-r5-assessment/mixed/entrypoint-run.err
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/wesley-six-candidate-r5-assessment/mixed/analyze_results.py > notes/wesley-six-candidate-r5-assessment/mixed/analysis.out 2> notes/wesley-six-candidate-r5-assessment/mixed/analysis.err
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_mixed_r4_remediation.py --tb=short --junitxml=notes/wesley-six-candidate-r5-assessment/mixed/existing-r4-source-tests.xml -o junit_family=legacy > notes/wesley-six-candidate-r5-assessment/mixed/existing-r4-source-tests.out 2> notes/wesley-six-candidate-r5-assessment/mixed/existing-r4-source-tests.err
```

All three commands completed with exit code zero. The first runner recorded
472 actual-entrypoint episodes with scripted inference/tool calls, covering
both source and artifact targets. The second checked all 184 published
round-11 artifact outcomes and all source/artifact pairs. The focused pytest
gate recorded 264 passes, zero failures, errors or skips.

The entrypoint runner and analyzer refuse to overwrite their JSON outputs.
Do not rerun these shell redirections into existing evidence paths: select a
new destination for a subsequent validation attempt. Published probe modules
are imported only as read-only libraries; their main blocks and historical
writers were not invoked. No current miner, test, generated inventory, old
review/evidence, frozen baseline, preserved control or winner was changed.
