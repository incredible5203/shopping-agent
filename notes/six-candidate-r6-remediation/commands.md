# Sixth-remediation command and evidence index

Working directory: `/work/_tensor/oro/private/oro`, branch `master`.
Starting checkpoint: `cdfa78b946406d4d9f07f0a38734bb13f665d81a`.
All Python checks use `PYTHONPATH=/tmp/oro-private-test-deps` and
`PYTHONDONTWRITEBYTECODE=1`. Source-only pytest sets `ORO_PARITY_ARTIFACTS=0`;
the complete generated-artifact suite sets `ORO_PARITY_ARTIFACTS=1`.

## Source gates

Family command/output indexes are [SINGLE](single/commands.md),
[MULTI](multi/commands.md) and [MIXED](mixed/commands.md). They preserve failed
intermediate runs separately from final passing gates and distinguish current
typed inputs from richer ownership records. Family gates overlap.

```sh
ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r6-remediation/validate_sources.py --label source-preflight-final2
ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r6-remediation/run_shared_tf6.py --label common-source-tf6-final
```

After all final family gates pass, freeze the exact bytes with their actual
invocation/input/output bindings:

```sh
python3 notes/six-candidate-r6-remediation/freeze_sources.py --preflight source-preflight-final2.json --gate notes/six-candidate-r6-remediation/single/final-family-source2.xml --binding notes/six-candidate-r6-remediation/single/final-family-source2.json --gate notes/six-candidate-r6-remediation/multi/final-family-source2.xml --binding notes/six-candidate-r6-remediation/multi/final-family-source2.json --gate notes/six-candidate-r6-remediation/mixed/final-v2-family-source.xml --binding notes/six-candidate-r6-remediation/mixed/final-v2-family-source.json --gate notes/six-candidate-r6-remediation/common-source-tf6-final.xml --binding notes/six-candidate-r6-remediation/common-source-tf6-final.json
```

The freeze verifies current gated hashes, actual executed new-module classnames,
explicit source mode, output hashes and zero failures/errors/skips; hashing an
unexecuted test module alone does not count as family test execution.

The standalone preflight checks actual family/implementation IDs, AST entrypoints,
strict source sizes, approved inference contracts and unchanged
`InferenceModelPolicy` ASTs against the starting commit. Shared TF6 uses the
complete recorded 459-PHP request and explicitly synthetic catalog; it is not
a complete historical trajectory replay. Source freeze follows the actual final
gates. No generated miner is edited by hand. The preserved first preflight and
shared gate bind superseded MIXED bytes; final2/final labels above bind the
authoritative final sources.

## Committed builds and artifact acceptance

```sh
python3 prepare_miners.py
python3 prepare_six_miners.py --source-commit 3b3860e732eefc555cc52ad56ed83f079cbbf13b
ORO_PARITY_ARTIFACTS=1 python3 notes/six-candidate-r6-remediation/run_artifact_suite.py
```

Commit the passing source inputs before primary generation, and commit primary
outputs before the six-candidate builder. The suite runner refuses to overwrite
existing run evidence. It records actual argv/environment, committed test tree,
all test-file hashes and six artifact hashes, then exit status and exact
stdout/JUnit hashes. Its complete pytest command is:

```sh
ORO_PARITY_ARTIFACTS=1 python3 -m pytest -q tests --tb=short --junitxml=notes/six-candidate-r6-remediation/full-suite.xml -o junit_family=legacy
```

## Delivery and preservation

```sh
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 verify_strategy_delivery.py --output notes/six-candidate-r6-remediation/delivery-validation.json
python3 candidate_structure.py --output notes/six-candidate-r6-remediation/structure.json
python3 notes/six-candidate-r6-remediation/verify_preservation.py
python3 notes/six-candidate-r6-remediation/validate_authored_files.py
python3 notes/six-candidate-r6-remediation/record_manifest.py
git diff --check -- '*.md' '*.py' '*.json'
```

Preservation authenticates original metadata against the immutable Git tree and
real blob bytes. Only 30 current paths may change, including the sole existing
test identity selector; all previous behavioral assertions and historical
evidence remain unchanged. The final manifest runs after all source/build/suite,
delivery, documentation and preservation results exist. Do not redirect its
console output into the directory it concurrently hashes. It reruns authenticated
preservation at manifest time to prevent a stale earlier report from hiding a
subsequent protected-file edit. Static pair metrics
are descriptive signals and do not reproduce the server's integrity decision.

## Independent boundary audit

```sh
ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r6-remediation/audit_mixed_boundaries.py --label initial-source
ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r6-remediation/audit_mixed_final.py --label final-source --require-safe
ORO_PARITY_ARTIFACTS=1 python3 notes/six-candidate-r6-remediation/audit_mixed_final.py --label final-artifacts --artifacts --require-safe
```

The original separate audit has 36 episodes; its initial run had zero unsafe
purchases and eight positive-completion gaps while the alternative was still
being updated. It remains unchanged. The new final helper has 38 episodes and
records an explicit qualification for the ambiguous-action fixture: actual
meaning Yes plus a separate purchase Yes, and an opposite No-preference control.
Both helpers bind unchanged before/after inputs. Final source and artifact runs
follow the respective input freezes. They do not add unique pytest cases.

## Git checkpoints

- Source/test and frozen-source evidence: `02b008e1059140bfeb2cdf16c889e518efd5470d` (`Implement scoped semantic handoff for six miners`).
- Committed primary generation inputs: `3b3860e732eefc555cc52ad56ed83f079cbbf13b` (`Build sixth-review primary miner inputs`).
- Final delivery commit: `Deliver and validate six semantic-handoff miners` (recorded after the suite/manifest; its own hash is intentionally not embedded in its content).

## Actual final results

- Source gates: SINGLE 2699, MULTI 2027, MIXED 1315; all passed. Their selected cases overlap.
- Common final source TF6: 18 passed. Independent final MIXED source/artifact audits: 38 episodes each, zero mismatches/unsafe purchases.
- Entire rebuilt-artifact suite: 6968 passed in 500.54 seconds, zero failures/errors/skips; 5924 previous cases plus 1044 new cases.
- Six-candidate/build, review-history, strategy-delivery, all-15-pair structure and authenticated preservation checks passed.
- Original preservation: 4903 paths authenticated, 4873 unchanged, 30 authorized changes, zero violations; original baselines/controls retained and public reference clean.
