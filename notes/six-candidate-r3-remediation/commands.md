# Final build and validation commands

Working directory: `private/oro`, branch `master`.
Committed build inputs: `8adfae7b8a47f3a76ef51344b94ed2bb49eba55e`.
The six repaired sources and new test files are frozen. No future held-out
corpus was inspected. The exact artifact-suite command, environment and
input hashes are in `artifact-suite-invocation.json`.

## Build

```sh
python3 prepare_miners.py
python3 prepare_six_miners.py --source-commit 8adfae7b8a47f3a76ef51344b94ed2bb49eba55e
```

The first incomplete input checkpoint was rejected before alternate outputs;
`build-six-first-failure.out` preserves the error. The subsequent build uses
all committed source and generated per-family registry inputs.

## Complete artifact suite

```sh
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=1 python3 -m pytest -q tests --tb=short --junitxml=notes/six-candidate-r3-remediation/full-suite.xml -o junit_family=legacy
```

Stdout is captured verbatim in `full-suite.out`; final JUnit in `full-suite.xml`.
The temporary dependency directory supplies pytest and requests already present
locally. No package installation or paid inference was performed.

## Read-only delivery checks

```sh
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 verify_strategy_delivery.py --output notes/six-candidate-r3-remediation/delivery-validation.json
python3 candidate_structure.py --output notes/six-candidate-r3-remediation/structure.json
python3 notes/six-candidate-r3-remediation/verify_preservation.py
```

The checks save new reports in this directory; old reports are unchanged.
The preservation verifier authenticates original hash/size metadata against
immutable Git blobs and the previous candidate inventory against its original
Git bytes. No archived winner is imported or executed.

## Final evidence binding

```sh
python3 notes/six-candidate-r3-remediation/record_manifest.py
```

The manifest checks current sources against committed/frozen bytes, artifacts
against source/inventory/preservation hashes, invocation test/artifact hashes,
and green complete JUnit counts. It binds the final authored records and raw
intermediate/final evidence without a self-hash cycle. The final Git delivery
commit binds the manifest itself. Source-family commands and known limits are
recorded separately in each family note and evidence index.
