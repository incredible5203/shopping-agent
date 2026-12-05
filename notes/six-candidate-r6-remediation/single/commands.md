# SINGLE R6 reproduction commands

Run from `/work/_tensor/oro/private/oro`. All runs used offline scripted proxy and
tool fixtures, with `PYTHONDONTWRITEBYTECODE=1`,
`PYTHONPATH=/tmp/oro-private-test-deps` and `ORO_PARITY_ARTIFACTS=0`.

Focused increments used:

```sh
python3 -m pytest -q tests/test_single_r6_remediation.py --tb=short --junitxml=notes/six-candidate-r6-remediation/single/increment1.xml -o junit_family=legacy > notes/six-candidate-r6-remediation/single/increment1.out 2>&1
python3 -m pytest -q tests/test_single_r6_remediation.py tests/test_single_r5_remediation.py --tb=short --junitxml=notes/six-candidate-r6-remediation/single/increment2.xml -o junit_family=legacy > notes/six-candidate-r6-remediation/single/increment2.out 2>&1
```

The same first command with output prefixes `increment3` and `increment5`
recorded subsequent focused runs; original outputs were retained. These were
intermediate development bytes, not final-source validation. The explicit
historical source command used the same test list and `-k` selector recorded in
`run_source_gate.py`, writing `family-increment4.{out,xml}`.

The final source command is:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r6-remediation/single/run_source_gate.py final-family-source2 > notes/six-candidate-r6-remediation/single/final-family-source2-runner.out 2>&1
```

Its JSON manifest records the expanded pytest command, exact selected inputs,
unchanged policy AST hashes, raw stdout/JUnit hashes and before/after stability.
The preceding `final-family-source` label is superseded: the final independent
material-context check changed while it was running, so its stability audit
must not be treated as final validation.

The unchanged published fixture replay is adapted only by replacing its agent
map with the two current implementation sources before any episode runs:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 ORO_PRIVATE_ROOT=/work/_tensor/oro/private/oro python3 notes/six-candidate-r6-remediation/single/replay_entrypoints.py frozen-entrypoints > notes/six-candidate-r6-remediation/single/frozen-entrypoints.out 2>&1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r6-remediation/single/probe_unit_boundary.py frozen-unit > notes/six-candidate-r6-remediation/single/frozen-unit.out 2>&1
```

Earlier replay outputs `entrypoints.json`, `source-entrypoints.out` and
`final-entrypoints.{json,out}` retain their intermediate source hashes. The unit
probe initially wrote `probe_unit_boundary.json`/`unit-before.out`; its updated
command requires a fresh output label and preserves `unit-after.{json,out}`.
Do not overwrite existing output labels when reproducing. No original published
probe, review, assessment, test or raw output was modified.
