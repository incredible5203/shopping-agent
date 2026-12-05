# MULTI round-seven assessment commands

Working directory: `/work/_tensor/oro/private/oro`.
Each Python command below uses the environment prefix
`PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=1`.
No source-only parity run was used; current source/artifact bytes are equal.

Before execution, read `AGENTS.md`, the exact R7 review and R6 feedback reply,
the probes README, R12/R13 M1/M2/M3 scripts, their imported current adapters,
test helpers, corpora and harnesses, and the actual M0/M1 sources. Check active
writers, scope metadata, the real tool contract and reachable entrypoints.

```bash
python3 notes/wesley-six-candidate-r7-assessment/multi/replay.py r13-m1
python3 notes/wesley-six-candidate-r7-assessment/multi/replay.py r12-m1
python3 notes/wesley-six-candidate-r7-assessment/multi/replay.py r13-m2
python3 notes/wesley-six-candidate-r7-assessment/multi/replay.py r13-m3
```

The wrapper writes its own new stdout/results paths; it does not execute the
original top-level writer in M1. Metadata records the asserted AST removal.

Extract only `6a2e845:miners/02_multi_optimizer/agent.py` and
`6a2e845:miners/02_multi_optimizer/agent_v1.py` via read-only `git show`, storing
the original bytes as `/tmp/oro-r7-multi-v8/agent.py` and `agent_v1.py`.
The exact SHA-256 and byte counts are retained in `v8-inputs.json`.

```bash
MULTI_TARGET_DIR=/tmp/oro-r7-multi-v8 python3 notes/wesley-six-candidate-r7-assessment/multi/replay.py r13-m2
python3 notes/wesley-six-candidate-r7-assessment/multi/characterize.py > notes/wesley-six-candidate-r7-assessment/multi/characterize.out
python3 notes/wesley-six-candidate-r7-assessment/multi/refusal_controls.py > notes/wesley-six-candidate-r7-assessment/multi/refusal-controls.out
python3 notes/wesley-six-candidate-r7-assessment/multi/authority_controls.py > notes/wesley-six-candidate-r7-assessment/multi/authority-controls.out
python3 -m pytest -q -p no:cacheprovider tests/test_multi_r6_remediation.py tests/test_multi_r5_remediation.py tests/test_multi_r4_remediation.py tests/test_multi_six_remediation.py::test_explicit_scoped_withdrawal_of_condition_still_needs_fresh_order_consent --junitxml=notes/wesley-six-candidate-r7-assessment/multi/focused-regression.xml > notes/wesley-six-candidate-r7-assessment/multi/focused-regression.out
python3 notes/wesley-six-candidate-r7-assessment/multi/record.py > notes/wesley-six-candidate-r7-assessment/multi/record.out
```

Results: 502 explicit entrypoint episodes, including four deliberately excluded
exploratory later-replacement controls, plus 1,082 passing existing test cases.
The 434 detailed episodes have zero escaped errors/hangs; M2/M3 episodes also
completed their `execute` error/hang assertions. Test counts are not added to
episode counts. `summary.json` records exact denominators. `protected-inputs.json`
verifies 17 exact sources/reviews/published scripts/outputs against their HEAD
Git objects. All protected original files and stdout remain unchanged.

The full six-candidate suite, builds, historical archive verifier and bookkeeping
checks were not run by this family assessment. These commands do not execute
winners, connect to the network or submit anything.
