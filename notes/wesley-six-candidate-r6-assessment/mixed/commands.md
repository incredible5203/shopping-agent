# MIXED sixth-review assessment commands

Working directory: `/work/_tensor/oro/private/oro`.
Starting HEAD: `ad1bc90abf92de1a95741a5de8f855a69c98a226`.
Reviewed delivery: `6a2e845`; source checkpoint: `947c82f`;
committed build inputs: `e78fa25`.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/wesley-six-candidate-r6-assessment/mixed/assess_entrypoints.py > notes/wesley-six-candidate-r6-assessment/mixed/entrypoint-run.out 2> notes/wesley-six-candidate-r6-assessment/mixed/entrypoint-run.err
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/wesley-six-candidate-r6-assessment/mixed/analyze_results.py > notes/wesley-six-candidate-r6-assessment/mixed/analysis.out 2> notes/wesley-six-candidate-r6-assessment/mixed/analysis.err
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/wesley-six-candidate-r6-assessment/mixed/helper_pairs.py > notes/wesley-six-candidate-r6-assessment/mixed/helper-pairs.out 2> notes/wesley-six-candidate-r6-assessment/mixed/helper-pairs.err
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_mixed_r5_remediation.py --tb=short --junitxml=notes/wesley-six-candidate-r6-assessment/mixed/existing-r5-source-tests.xml -o junit_family=legacy > notes/wesley-six-candidate-r6-assessment/mixed/existing-r5-source-tests.out 2> notes/wesley-six-candidate-r6-assessment/mixed/existing-r5-source-tests.err
```

All commands exited zero. The first runner records 576 actual-entrypoint
episodes; the analyzer matches all 184 original round-12 artifact rows and
the 288 source/artifact pairs. Helper inspection records 52 direct calls
and explicitly distinguishes those calls from entrypoint outcomes. The
unchanged existing fifth-repair module passes 220 source-mode tests.

The three new runners refuse to overwrite their JSON outputs. Use new output
destinations for any subsequent attempt. The original published scripts'
writer/main blocks were not executed; their data/adapters were imported or
read only. No current source, test, builder, artifact, historical record,
frozen baseline or preserved control was changed. No live inference, network,
build, commit or archived-winner execution occurred.
