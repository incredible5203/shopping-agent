# Fifth remediation command and evidence index

All commands run from `/work/_tensor/oro/private/oro` on `master`, starting at
`0b1e5a649c71b657c33cd8efdefcb2b0939710b2`. Python checks use
`PYTHONPATH=/tmp/oro-private-test-deps` and `PYTHONDONTWRITEBYTECODE=1`.
Source-focused pytest uses `ORO_PARITY_ARTIFACTS=0`; the complete artifact suite
uses `ORO_PARITY_ARTIFACTS=1`.

## Source validation

Family command/output indexes are [SINGLE](single/commands.md),
[MULTI](multi/commands.md) and [MIXED](mixed/commands.md). They preserve failed
intermediate runs separately from final passing gates and distinguish a broad
gate from extra new cases added afterwards without source changes. Family gates
overlap; never sum their counts as unique acceptance tests.

```sh
ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r5-remediation/validate_sources.py
ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_r3_recorded_tf6.py --tb=short --junitxml=notes/six-candidate-r5-remediation/common-source-tf6.xml -o junit_family=legacy
```

The standalone preflight checks actual family/implementation IDs, AST entrypoints,
strict source sizes, approved inference contracts and unchanged
`InferenceModelPolicy` ASTs against the starting commit. Shared TF6 tests retain
the complete recorded request/tools at 459 PHP with the explicitly synthetic
three-row catalog. They are not a complete historical trajectory replay.

Both shared commands exited 0: standalone preflight passed all six sources
(largest 435638 bytes), and shared TF6 passed all 18 cases. Their final stdout,
JSON and XML are stored beside this index. `source-freeze.json` binds the six
source byte hashes, three new test modules and every final family/shared gate.
No generated miner is edited by hand.

## Committed builds and artifact acceptance

The build order is primary generation, a committed primary-input checkpoint,
then six-candidate generation bound to that exact checkpoint:

```sh
python3 prepare_miners.py
python3 prepare_six_miners.py --source-commit e78fa25d08d8d2f0caa0e875965d4a752fcf73d4
ORO_PARITY_ARTIFACTS=1 python3 notes/six-candidate-r5-remediation/run_artifact_suite.py
```

The suite runner refuses to overwrite a prior run. It records the actual argv,
environment, committed test tree, all test-file hashes and six artifact hashes
in `artifact-suite-invocation.json`, then exit code and stdout/JUnit hashes in
`artifact-suite-result.json`. The complete pytest invocation is:

```sh
ORO_PARITY_ARTIFACTS=1 python3 -m pytest -q tests --tb=short --junitxml=notes/six-candidate-r5-remediation/full-suite.xml -o junit_family=legacy
```

The source checkpoint is `947c82fb8e34a83604896250315e1b92b8f0ad0f`.
Primary generation succeeded and its outputs were committed at the explicit
`e78fa25d08d8d2f0caa0e875965d4a752fcf73d4` checkpoint before the six-candidate
build. `build-primary.out` and `build-six.out` retain the actual builder output.
All six outputs match the frozen source hashes. The complete artifact suite
was invoked only after both builds succeeded.

The actual complete run exited 0: **5924 passed**, zero failures/errors/skips,
**423.85 seconds**. The JUnit case inventory authenticates all 5178 earlier
cases plus 298 SINGLE, 228 MULTI and 220 MIXED new cases. The runner's actual
invocation and result JSON bind all 62 test-file hashes, the committed test
tree, all six built-file hashes and the exact stdout/XML. This is the final
generated-artifact acceptance result; overlapping source gates are not added.

## Delivery and preservation

```sh
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 verify_strategy_delivery.py --output notes/six-candidate-r5-remediation/delivery-validation.json
python3 candidate_structure.py --output notes/six-candidate-r5-remediation/structure.json
python3 notes/six-candidate-r5-remediation/verify_preservation.py
python3 notes/six-candidate-r5-remediation/record_manifest.py
git diff --check -- '*.md' '*.py' '*.json'
```

The six-candidate check, preserved-review check, strategy-delivery verifier,
structural report and preservation verifier all exited 0. `check-*.out` keeps
their stdout. Preservation authenticates 4643 original paths and 3942 Git blobs,
with 4613 unchanged paths, exactly 30 authorized changes and zero violations.
The pinned public reference remains clean. Six normalized architectures and
all 15 pair comparisons are recorded in `structure.json`. Authored Python AST,
JSON, whitespace and local Markdown links are also checked separately from
unmodified raw output. Final evidence is bound by the new `manifest.json`.

The preservation verifier authenticates every original metadata record against
real immutable Git blobs, checks all protected history, exact frozen base/control
identities and the clean pinned public checkout. The sole existing-test edit
selects MIXED alternative v6 and leaves all behavioral assertions unchanged.
`early-preservation.json` is the interim protected-history check, not the final
artifact preservation result.

Run the final manifest writer only after the actual source freeze, built-file
suite, delivery outputs and final documentation are complete. Do not redirect
its console output into a file that it concurrently hashes. Earlier reviews,
assessments, probes, saved outputs and manifests are never overwritten. Static
pair metrics do not reproduce the server's integrity decision. No live/paid
inference, wallet operation, submission, external message or push is performed.
