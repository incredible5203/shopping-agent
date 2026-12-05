# MULTI sixth-review assessment commands

Working directory: `/work/_tensor/oro/private/oro`.
Assessment checkout: `ad1bc90`; reviewed delivery `6a2e845`.
Both drivers import old published adapters/corpora read-only and write only
inside this new assessment directory.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/wesley-six-candidate-r6-assessment/multi/replay.py > notes/wesley-six-candidate-r6-assessment/multi/replay.out 2>&1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/wesley-six-candidate-r6-assessment/multi/legacy.py > notes/wesley-six-candidate-r6-assessment/multi/legacy.out 2>&1
```

Both commands exited 0. Main:432 actual-entrypoint episodes plus separate
method-level checks; legacy:20 episodes. Total452 episodes, zero escaped errors
and zero hangs. Sources and artifacts were supplied explicitly; their exact
before/after hashes matched. The `ORO_PARITY_ARTIFACTS=0` environment is explicit
for source-focused work and does not redirect those explicitly named artifact
paths.

No existing test, source, artifact, review, probe, saved output, baseline,
control or build-input file was changed. No build, Git commit, external message,
network/paid inference, wallet action, submission or archived miner execution
was performed by this family assessment. These are scripted offline fixtures,
not live model/race measurements or server acceptance results.
