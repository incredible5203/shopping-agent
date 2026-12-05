# MULTI assessment commands

Run from `/work/_tensor/oro/private/oro` on assessment checkpoint
`68e8b5df79bb6b1613fbd349a50e6bb058d1e877`.

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=1 python3 notes/wesley-six-candidate-r9-assessment/multi/audit_multi.py
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=1 python3 notes/wesley-six-candidate-r9-assessment/multi/supplement_multi.py > notes/wesley-six-candidate-r9-assessment/multi/supplement-summary.out
```

`audit_multi.py` executes the inspected published R15 multi probes M1, M2 and
M3 with new stdout/result destinations. Its five-variant sweep reproduces only
the MULTI portion of published M4. Its explicitly marked runtime-only
intervention does not write or rebuild source/artifacts.

`supplement_multi.py` replays the inspected published R14 M1/M3 scripts to new
destinations, then runs 36 truthful-contract monetary controls. No archived
winner is imported, no original probe output is overwritten, and all inference
and store replies are scripted offline.

Count: R15 M1 140 + M2 280 + M3 48 + follow-up 120 + R14 M1 140 + M3 48 +
money 36 = 812 unchanged-artifact executions; separately 20 marked
gate-removal intervention executions. Every run completed without harness
error/hang. These are focused developmental repros, not race measurements.
