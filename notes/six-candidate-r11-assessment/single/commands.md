# Read-only R11 SINGLE verification commands

All commands ran from `/work/_tensor/oro/private/oro`. No external model, network,
practice race or paid inference was used. All original probe bodies and imported
helpers were inspected before execution. Original probes print only to stdout;
historical module imports use temporary Git source copies that are cleaned up.
Bytecode was disabled throughout.

```bash
PYTHONDONTWRITEBYTECODE=1 python notes/six-candidate-r11-assessment/single/run_probes.py \
  > notes/six-candidate-r11-assessment/single/replay.stdout \
  2> notes/six-candidate-r11-assessment/single/replay.stderr
```

The launcher sets `PYTHONPATH=/tmp/oro-private-test-deps` and
`ORO_PARITY_ARTIFACTS=1`, clears miner/provider overrides, and invokes33 original
scripts in isolated subprocesses with separate NEW stdout/stderr paths. Exact
commands, return codes and92 original input path/hash/byte bindings are in
`replay-manifest.json`; all processes exit0 and before/after inputs match.
Those bindings cover current sources/artifacts, original reviews, Kevin S0/S1
and Wesley R17 SINGLE probes/outputs, and selected shared test fixtures. Public
TF5/TF6 fixture hashes are additionally in `summary.json`.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
  python notes/six-candidate-r11-assessment/single/native_controls.py \
  > notes/six-candidate-r11-assessment/single/native-controls.stdout \
  2> notes/six-candidate-r11-assessment/single/native-controls.stderr
```

Exit0. Its22 finite native controls load exact unchanged Git sources at
`7a65782`, `9130718` and `d90ceede6513bab0a37c72b6f77636b3f3343eef` into a
temporary directory. They capture native state, preserve `returned` in the
top-k control, demonstrate current approximate bare-relation recovery and
retained lower-bound behavior, and reach the malformed list-target failure
through an actual response/action path. Source before/after hashes match.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
  python -m pytest -q tests/test_single_specialization_policy.py \
  > notes/six-candidate-r11-assessment/single/specialization-policy.stdout \
  2> notes/six-candidate-r11-assessment/single/specialization-policy.stderr
PYTHONDONTWRITEBYTECODE=1 python notes/six-candidate-r11-assessment/single/summarize.py \
  > notes/six-candidate-r11-assessment/single/summary.stdout \
  2> notes/six-candidate-r11-assessment/single/summary.stderr
```

The policy gate passes42 tests in6.07s. The summarizer exits0 and records source
method lineage and actual replay denominators. No full old suite, all141 prior
scripts, current build or commit was performed in this assessment. All writes
are confined to this NEW assessment directory.
