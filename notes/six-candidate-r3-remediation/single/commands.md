# Single round-three command and evidence index

All commands ran from `private/oro`. Inference and environment calls were
scripted local proxies. No build, commit, archived-agent execution or live call
was performed by this family owner.

## Final source gate

```bash
ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests/test_single_six_remediation.py tests/test_single_r2_remediation.py tests/test_single_r3_remediation.py tests/test_single_v2_remediation.py tests/test_single_precision_v2.py tests/test_single_alternate_contracts.py tests/test_single_round4_remediation.py tests/test_single_semantic_update.py tests/test_specialist_candidate_parity.py tests/test_independent_family_contracts.py tests/test_r3_recorded_tf6.py -k single -o junit_family=xunit1 --tb=short --junitxml=notes/six-candidate-r3-remediation/single/family-final.xml > notes/six-candidate-r3-remediation/single/family-final.out 2>&1
```

Result: **1,315 passed, 329 deselected**, 80.42 seconds. This is the final frozen
source run. `family-final.xml` records the six clock measurements as testcase
properties and includes all 360 new family cases plus six root common TF6 cases.

`preflight-final.json` was produced without importing/executing agent source:

```python
import json
from pathlib import Path
import prepare_miners

result = {}
for name in ("agent.py", "alternate.py"):
    payload = (Path("implementations/single_precision") / name).read_bytes()
    preflight = prepare_miners.preflight_source(payload)
    result[name] = {
        "sha256": preflight["sha256"], "bytes": len(payload),
        "preflight": preflight,
        "model": prepare_miners.validate_model_contract(payload),
    }
Path("notes/six-candidate-r3-remediation/single/preflight-final.json").write_text(
    json.dumps(result, indent=2) + "\n"
)
```

Both preflight and approved-model checks pass. These are local static checks,
not evidence of server acceptance. The final JSON binds the exact two source
hashes documented in `../single.md`.

## Focused and intermediate runs

| Evidence | Actual outcome / purpose |
| --- | --- |
| `new-controls-before.out` | First 288 cases before source changes: 67 failed, 221 passed. Copied byte-for-byte from `/tmp/single-r3-before.out`. |
| `new-controls-after-first-edit.out` | Intermediate: 20 failed, 268 passed. |
| `new-controls-first-288-pass.out` | Original 288 cases pass after first repair iteration. |
| `ownership-before.out` | Extra subordinate/coordinate ownership controls before repair: 10 failed, 2 passed. |
| `family-intermediate.out` | Earlier partial family selection: 2 failed, 1,012 passed, 317 deselected. |
| `family-first-complete.out`, `.xml` | First complete family selection: 14 failed, 1,297 passed, 329 deselected. Preserved after implementation regressions were repaired. |
| `family-first-failure.out` | Bounded `-x` reproduction of the first represented-arrival regression. |
| `family-regressions-after.out` | First targeted old-regression check: 1 failed, 26 passed. |
| `family-regressions-second.out` | Corrected targeted old/new safety subset: 191 passed, 1,184 deselected. |
| `money-cache-intermediate.out` | A new test initially expected no reuse even after the changed raw record was later repeated. Actual source correctly reinterpreted the changed record and then reused its settled witness; the new assertion was corrected to require that behavior. |
| `clock.out`, `.xml` | Six truthful clock cases pass; this first XML uses xunit2 and emits only the record_property formatting warning. The final family XML uses xunit1. |
| `set-ownership.out` | All four whole-OR versus partial-AND ownership controls pass. |
| `focused-pre-final.out` | 353 passed and three real new provenance/completeness failures before their repair. |
| `focused-final.out`, `.xml` | Previous focused source checkpoint: 362 passed, 12 deselected. The four later set-ownership cases are present in the authoritative final family run. |
| `tf6-standalone-path-error.out` | Six import failures before the root common test prepended the public SDK source path. |
| `tf6-intermediate.out` | Five TF6 cases passed; graph stockout frontier-reacquisition failure remained. |
| `tf6-first-pass.out` | Six single TF6 cases passed, 12 other-family cases deselected. |
| `tf6-provenance-after.out` | Twenty single cases passed. A broad selection additionally found twelve other-family adapters not yet present; those are not single-family behavioral failures. |
| `preflight-intermediate.json` | Prior source hashes/static checks; deliberately separate from final frozen hashes. |

The initial red/green commands used:

```bash
ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests/test_single_r3_remediation.py --tb=short
ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests/test_single_r3_remediation.py -k subordinate --tb=short
```

The final targeted regression selection was:

```bash
ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests/test_single_r3_remediation.py tests/test_single_v2_remediation.py tests/test_single_six_remediation.py tests/test_single_alternate_contracts.py tests/test_single_round4_remediation.py tests/test_specialist_candidate_parity.py tests/test_independent_family_contracts.py -k 'single and (condition_installed or hidden_need or soft_add or no_detail or numeric_relations or subordinate or actual_initial_money or live_bound)' --tb=short
```

Only new test expectations introduced by this repair were corrected while
developing them. No existing test expectation was edited by the family owner.
The root's later complete rebuilt-artifact suite remains the final delivery gate.
