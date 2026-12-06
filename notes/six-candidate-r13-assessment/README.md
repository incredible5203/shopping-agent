# Round 13 assessment evidence

This directory records independent offline review verification, not a miner update. Starting private `master` HEAD is `598ed4672c7641f4afc872a67f63fced0b6bcbbf`; the reviewed six-file delivery is `11fa34dbcec78102f0cec1ee11e06cd1d62ca1fc`.

The [decision and next update plan](../six-candidate-r13-update-plan.md) and [local reviewer feedback](../kevin-r13-feedback.md) distinguish confirmed defects, fixture qualifications, rejected remedies and unresolved external outcomes. Miner/source/test/builder/configuration files and all original review/probe/output records are unchanged.

## Reading the evidence

- [before.json](before.json) binds all 10770 original tracked paths, modes, sizes and Git blobs, exact source/artifact SHA-256 values, identity/size and policy-AST digests, and the clean pinned public reference.
- [single/assessment.md](single/assessment.md), [multi/assessment.md](multi/assessment.md) and [mixed/assessment.md](mixed/assessment.md) describe their commands, actual paths, fresh controls, historical comparisons and limitations. Each family retains raw stdout/stderr and binding/preservation records. Their counts overlap and must not be added into one success rate.
- [build-check.json](build-check.json), [history-check.json](history-check.json) and [structure-check.json](structure-check.json) bind read-only consistency/history/structure commands and raw logs. [structure.json](structure.json) is a new local report, not a server duplicate decision.
- [final-preservation.json](final-preservation.json) records the final unchanged-original check. [seal.json](seal.json) binds every new assessment file and the two decision documents except the seal itself, which cannot contain its own digest.

The unchanged full miner test suite and matrix were not rerun in a planning-only task. Historical R12 test/matrix records remain historical. Scripted offline model responses do not establish paid-model accuracy, billed cost, official score or live acceptance. No network, practice, paid inference, registration, submission, push, external message or baseline promotion was performed.

## Reproduce checks

Run from the private repository. Use a fresh output label for `run_check.py`; its records are exclusive-create and must not replace prior evidence.

```bash
env ORO_PARITY_ARTIFACTS=1 PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r13-assessment/checkpoint.py
python3 notes/six-candidate-r13-assessment/seal.py --check
python3 prepare_six_miners.py --check
python3 review_history.py --check
```

Family records identify the exact replay commands and local dependency stubs. Never run Kevin's restore scripts in the worktree. Historical controls are loaded from immutable Git objects in memory or automatically removed temporary directories; archived winner programs are not executed.
