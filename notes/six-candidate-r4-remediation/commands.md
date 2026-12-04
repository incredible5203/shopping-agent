# Fourth remediation command and evidence index

All commands run from `private/oro` on `master`. Python commands use
`PYTHONPATH=/tmp/oro-private-test-deps` and `PYTHONDONTWRITEBYTECODE=1`.
Only the complete generated-artifact suite sets `ORO_PARITY_ARTIFACTS=1`;
source-focused pytest gates explicitly set it to `0`.

## Source gates and freeze

The immutable starting checkpoint is
`3eb15a75931a9a8c535152cc3806c599ab06a16e`.
[before.json](before.json) records its original Git paths and blob hashes.
Family commands, intermediate failures and final source results are indexed in
[single/commands.md](single/commands.md), [multi/commands.md](multi/commands.md)
and the [MIXED record](mixed.md).

```sh
ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r4-remediation/validate_sources.py
ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_r3_recorded_tf6.py --tb=short --junitxml=notes/six-candidate-r4-remediation/common-source-tf6.xml -o junit_family=legacy
```

The source preflight is saved in `source-preflight-final.{json,out,err}`;
the common TF6 gate in `common-source-tf6.{out,xml}` passes 18 cases.
[source-freeze.json](source-freeze.json) binds all six final sources after
their passing family gates and before committed-input builds.

## Committed builds

Source checkpoint:
`cc54c5b784308b54c593183e586cdd626110d168`
(`Repair clause ownership and monetary constraints in six miners`).

```sh
python3 prepare_miners.py
```

Its complete output is [build-primary.out](build-primary.out). The generated
primaries and their current documentation/registries were then committed as
`8c4a90fd5c94367da89169f5cff5d273b6a2c100`
(`Build repaired primary miner inputs`). This checkpoint contains all final
source and test inputs as well as the primary outputs required by the builder.

```sh
python3 prepare_six_miners.py --source-commit 8c4a90fd5c94367da89169f5cff5d273b6a2c100
```

[build-six.out](build-six.out) records the six exact identities and byte counts.
`miners/six-candidates.json` binds those sources/artifacts to the committed
build-input checkpoint. Generated files were not edited by hand.

## Complete artifact gate and delivery checks

```sh
ORO_PARITY_ARTIFACTS=1 python3 notes/six-candidate-r4-remediation/run_artifact_suite.py
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 verify_strategy_delivery.py --output notes/six-candidate-r4-remediation/delivery-validation.json
python3 candidate_structure.py --output notes/six-candidate-r4-remediation/structure.json
python3 notes/six-candidate-r4-remediation/verify_preservation.py
```

The suite runner saves the actual command, environment, committed test tree,
59 test-file hashes and six artifact hashes in
[artifact-suite-invocation.json](artifact-suite-invocation.json). It refuses to
overwrite a prior run. The actual exit code, output/XML hashes and totals are
saved in [artifact-suite-result.json](artifact-suite-result.json), alongside
[full-suite.out](full-suite.out) and [full-suite.xml](full-suite.xml).
The completed run passed 5178 tests in 342.56 seconds, with zero failures,
errors or skips and exit code 0. Its 1392 new cases comprise 734 SINGLE,
394 MULTI and 264 MIXED cases in addition to the prior 3786-case suite.

Read-only check outputs are `check-{six,history,delivery,structure,preservation}.out`.
Their structured reports are [delivery-validation.json](delivery-validation.json),
[structure.json](structure.json) and [preservation.json](preservation.json).
The preservation verifier compares all protected original bytes with the
authenticated starting Git objects, including the single permitted test
identity-selector edit, frozen baseline identities and the clean pinned public
reference. It does not import historical winner programs.

After the final documentation and check outputs are complete:

```sh
python3 notes/six-candidate-r4-remediation/record_manifest.py
git diff --check -- '*.md' '*.py' '*.json'
```

[manifest.json](manifest.json) binds the final sources, artifacts, tests,
documentation and new evidence without a self-hash cycle. Earlier failed
reports remain separate records; they are not passing delivery evidence.
The supplemental corrected-Q08 and current-protocol replays are in addition
to the whole-suite count, not added to it.
