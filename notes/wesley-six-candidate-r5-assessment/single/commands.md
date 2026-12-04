# SINGLE assessment commands

All commands below ran from `/work/_tensor/oro/private/oro` at assessment HEAD
`142e6c7d18790192dd7b8545d4a7b5b4013d194d`. These are the actual command
forms used for the diagnostic runners and unmodified published reruns. They
are recorded for reproducibility; do not rerun them onto the existing output
paths because the evidence must remain preserved.

`ORO_PRIVATE_ROOT` and `ORO_PUBLIC_ROOT` were unset. The published `base7.py`
resolves the private root from its own file location and the public root as
`<private-root>/../../public/oro`. The new runners explicitly prepend the
published round-11 `single/` directory to `sys.path`, then load that existing
harness. No source-only pytest gate or generated-artifact pytest gate was run
by this family assessment; therefore no `ORO_PARITY_ARTIFACTS` mode was needed.
Every entrypoint call used the local scripted fake `ProxyClient`.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/review-evidence/wesley-probes/round11-bc55fe9/single/r11_s1_heldout_replies.py > notes/wesley-six-candidate-r5-assessment/single/r11-s1-rerun.out 2>&1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/wesley-six-candidate-r5-assessment/single/assess_entrypoints.py > notes/wesley-six-candidate-r5-assessment/single/entrypoints.out 2>&1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/review-evidence/wesley-probes/round11-bc55fe9/single/r11_s4_heldout_property_labels.py > notes/wesley-six-candidate-r5-assessment/single/r11-s4-rerun.out 2>&1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/review-evidence/wesley-probes/round11-bc55fe9/single/r11_s2_heldout_budget.py > notes/wesley-six-candidate-r5-assessment/single/r11-s2-rerun.out 2>&1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/wesley-six-candidate-r5-assessment/single/assess_legacy_controls.py > notes/wesley-six-candidate-r5-assessment/single/legacy-controls.out 2>&1
```

All five processes exited zero. Exit status establishes that the diagnostic
completed; it does not turn its deliberately failing episodes into passed
behavioral assertions.

The first new runner also writes `entrypoints.json` and captures the transitive
property helper's printed controls in `property-import-controls.out`. Its 232
current episodes include the published corpus, one-message controls, repeated
ordinary approvals, property ownership variants, Q04 and Q08b. It saves exact
current source/artifact and imported-input SHA-256 identities. The legacy
runner writes `legacy-controls.json` and records 16 exact prior-style controls;
its previous implementations are loaded read-only from `git show 06c1461:...`
into temporary files, with their identities and hashes retained in JSON.

An additional inline offline consistency check parsed both new runner scripts,
checked all 232 current episodes and 16 legacy controls had no exceptions,
revalidated the saved input hashes, asserted published requirement blocking
and correct `w2` rejection recovery, asserted the prior/current Q04 outcome
distinction and verified the report's local file links. Its result is
`assessment-check.json`; that snapshot binds the evidence files that existed
when the check ran. This later command record and the report's portable
`#L...` link adjustment were added afterward, without altering the bound raw
outputs, scripts or JSON evidence.
