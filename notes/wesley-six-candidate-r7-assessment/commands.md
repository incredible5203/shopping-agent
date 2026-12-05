# Assessment command index

Working directory: `/work/_tensor/oro/private/oro`, on `master` at review commit
`6a94e86313a8a549b38fc6ecfea7e68468cef337`. All Python commands use
`PYTHONDONTWRITEBYTECODE=1`. Family entrypoint tests additionally use the offline
dependency shim and generated artifacts, as documented in the family records.

The immutable input inventory and independent Git-tree corpus audit were run
once before the final assessment record:

```bash
python3 notes/wesley-six-candidate-r7-assessment/snapshot_inputs.py
python3 notes/wesley-six-candidate-r7-assessment/verify_inputs.py
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 candidate_structure.py --output notes/wesley-six-candidate-r7-assessment/structure.json
```

The saved `snapshot-inputs`, `check-preservation`, `check-six`, `check-history`
and `check-structure` stdout/stderr pairs retain these runs. Family replay,
controlled counterexamples and exact commands are described in [SINGLE](single.md),
[MULTI](multi.md), [its command log](multi/commands.md) and [MIXED](mixed.md).
Some family helpers create result files: do not rerun them onto saved evidence.
The original published probe writers were isolated; originals are unchanged.

Final verification recomputes preservation without rewriting existing reports,
checks new Python/JSON/Markdown records and binds evidence in `manifest.json`:

```bash
python3 notes/wesley-six-candidate-r7-assessment/verify_inputs.py --check
python3 notes/wesley-six-candidate-r7-assessment/record_assessment.py
```

The 1082 existing focused MULTI regression tests passed. The prior 6968-test
complete artifact suite was preserved, not rerun or represented as covering the
new safety defects. No build, source repair, live inference or submission ran.
