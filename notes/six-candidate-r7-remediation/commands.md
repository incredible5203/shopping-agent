# Seventh-repair command and evidence index

Working directory: `/work/_tensor/oro/private/oro`, branch `master`.
All Python validation uses `PYTHONDONTWRITEBYTECODE=1`. Behavioral tests add
`PYTHONPATH=/tmp/oro-private-test-deps` and explicitly select source mode (`0`)
or generated-artifact mode (`1`) through `ORO_PARITY_ARTIFACTS`.

The immutable starting inventory was recorded with:

```bash
python3 notes/six-candidate-r7-remediation/integration.py snapshot
```

Family records describe exact focused/broad invocations and retained
intermediate failures. Their successful case counts overlap and are not added.
The shared final source gate and freeze use:

```bash
python3 notes/six-candidate-r7-remediation/integration.py preflight --label source-preflight
python3 notes/six-candidate-r7-remediation/integration.py source --label source-final
python3 notes/six-candidate-r7-remediation/integration.py freeze --label source-final
```

`source-final-invocation.json` and `source-final-result.json` bind the actual
command, mode, before/after source/test bytes, stdout, JUnit and exit code.
`source-freeze.json` binds those passing final bytes. Sources/tests/build
identities and source records are committed before primary generation:

```bash
python3 notes/six-candidate-r7-remediation/builds.py primary
```

After primary artifacts, registries and rendered READMEs are committed, the
six-candidate build uses that exact checkpoint:

```bash
python3 notes/six-candidate-r7-remediation/builds.py six
python3 notes/six-candidate-r7-remediation/integration.py artifact --label artifact-final
```

`build-checkpoints.json` records actual source and committed build-input
checkpoints. The wrapper invokes `prepare_miners.py`, then
`prepare_six_miners.py --source-commit` with the actual current committed
checkpoint, and validates source/test bytes against that commit. Primary/six
build stdout and stderr stay in their corresponding
new files. The complete generated-artifact invocation/result bind all current
sources, tests and six artifacts, with before/after equality and JUnit totals.

Read-only checks and new-path reporting use:

```bash
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 candidate_structure.py --output notes/six-candidate-r7-remediation/structure.json
python3 verify_strategy_delivery.py --output notes/six-candidate-r7-remediation/strategy-delivery-validation.json
```

The first archive check ran while family documentation links were still
unresolved; its failed stdout/stderr is retained as `archive-check.*`. It is
not a corruption of the archive or a final passing check. The final archive
check ran after those documents existed:

```bash
python3 winners/verify_archive.py
```

It passed, with stdout/stderr in `archive-final.*`. The verifier also writes
`winners/verification.json`; the first final-preservation invocation detected
that unauthorized historical report change and stopped before writing a
manifest. Its raw outputs are retained as `record-delivery-first.*`. The new
passing report is preserved as `archive-final-verification.json`. The historical
report was restored from the authenticated starting Git blob, as documented in
`archive-report-restoration.json`. No source, test or submission bytes changed
during this reporting correction. Do not rerun this verifier in place without
preserving its new report and restoring the historical output.

After restoration, the final recorder is run directly:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r7-remediation/record_delivery.py
```

Do not redirect its live output into the directory whose files it indexes.
The final recorder authenticates every original Git blob and current path,
compares the old model-policy ASTs, validates new records and binds the final
manifest. Never rerun a writer over saved evidence; use a new label/path for a
justified additional run. No archived winner is imported or executed.
