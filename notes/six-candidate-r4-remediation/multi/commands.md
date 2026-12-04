# MULTI fourth repair evidence index

Run from the private repository root. Acceptance commands use:

```sh
export ORO_PARITY_ARTIFACTS=0
export PYTHONPATH=/tmp/oro-private-test-deps
export PYTHONDONTWRITEBYTECODE=1
```

The final implementation identities are `multi_optimizer.constraint_table.v7`
and `multi_optimizer.basket_frontier.v5`. Final UTF-8 source sizes are 254,004
and 169,692 bytes. `source-sha256.txt` binds both source files and the new
acceptance test at this family handoff. No generated artifact was built here.

## Final acceptance

```sh
python3 -m pytest -q tests/test_multi_optimizer_v2.py tests/test_multi_round4_remediation.py tests/test_multi_alternate_contracts.py tests/test_multi_v2_remediation.py tests/test_multi_six_remediation.py tests/test_multi_r2_remediation.py tests/test_multi_r3_remediation.py tests/test_multi_semantic_update.py tests/test_multi_r4_remediation.py tests/test_specialist_candidate_parity.py -k 'multi or optimizer'
```

`final-source-family.stdout`: **1,347 passed, 202 deselected**. Stderr is empty.
This covers all earlier MULTI family gates and the corresponding specialist
source parity cases. Two subsequently added fact-versus-approval phase cases
passed in `fact-phase.stdout` (**2 passed, 392 deselected**); those cases change
no implementation bytes and are included in the complete new-file run below.

```sh
python3 -m pytest -q tests/test_multi_r4_remediation.py
python3 notes/six-candidate-r4-remediation/multi/replay_current_protocol.py
python3 notes/six-candidate-r4-remediation/multi/q08_corrected.py
```

`final-r4.stdout` records the complete new-file gate: **394 passed**. Stderr
is empty. The test loader honors source/artifact mode so the root's rebuilt
artifact suite exercises the same tests against both generated files.

`final-current.stdout`, `entrypoint-results.json` and `current-summary.json`
record **150** current-protocol actual-entrypoint episodes with exact expected
purchases, message reserves and scope checks; zero escaped errors or hangs.
Malformed string strictness additionally asserts zero tool actions. These
cases import the historical assessment read-only and change only this new
runner's expected result for schema-invalid strictness: no purchase.

`q08-corrected.stdout` and `q08-corrected-results.json` record **66** corrected
actual-query episodes: **54 minima and 12 infeasible outcomes**, across both
sources. Each row retains the request, seed, original omitted-objective mode,
corrected objective, expected minimum, actual payable and purchases. The pytest
counterpart independently enumerates the feasible totals rather than relying
on the old oracle's forgiving `OPT` label. The original fixture is untouched.

`diff-check.stdout` and `.stderr` are empty after `git diff --check`.

## Preserved development reports

The initial, intermediate, third and fourth test/replay outputs, their JSON
snapshots and all stderr files are retained. The initial current-protocol run
contains a draft primary regex-parenthesis error; the initial new pytest run
exposed a split refusal/navigation residue, and the next run corrected the new
TF6 test's output key from `variant_id` to the actual `sku`. These failed runs
are not acceptance. `source-family.stdout` (**955 passed, 202 deselected**)
and `before-suffix-complete-source-family.stdout` (**1,331 passed, 202
deselected**) are passing intermediate gates before later guards. The
`pre-suffix-source-family` copy was taken while its process was running; the
complete counterpart is preserved separately. The `suffix-money` run passed
148 selected monetary cases before the uppercase suffix twin was added.

All original reviews, probes, historical stdout/JSON, generated artifacts,
frozen baselines and controls remain outside this family's write scope.
Integration owns committed-input builds, complete rebuilt-artifact tests,
archive verification and central manifests.
