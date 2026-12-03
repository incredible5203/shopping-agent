# Evidence for the final reply assessment

This directory records the offline review of Wesley's C1–C8 reply at
`fc01a8f`. It supports the [final assessment](../../wesley-reply-assessment.md)
and updated [decisions](../../wesley-review-decisions.md).
Production candidates remain the `b7d8c6c` sources.

| Script | Output | Meaning |
|---|---|---|
| [membership_probes.py](membership_probes.py) | [membership-results.jsonl](membership-results.jsonl) | Twelve observations across the three current bundles: carrying-case membership, ungrounded remapping, reserve arithmetic and an existing positive decline path. The color-only plan is manually supplied; no model error rate is measured. |
| [binding_proposal_probes.py](binding_proposal_probes.py) | [binding-proposal-results.json](binding-proposal-results.json) | Twelve explicit C3/C4/C5 checks/counterexamples. Proposed C3/C5 rules are emulated for audit only; helper results come from the current literal comparator. This is not a production implementation or twelve new passing regression tests. |
| [compare_reruns.py](compare_reruns.py) | [rerun-comparison.json](rerun-comparison.json) | Compares the five earlier historical outputs with the preserved rerun captures. Set order inside `CandidateState` representations is normalized using AST parsing, without evaluating/executing those strings. |

The [rerun](rerun/) directory preserves stdout from successful executions of
the five scripts in [the earlier evidence directory](../wesley-2026-12-03/README.md).
Four outputs are byte-identical to their earlier results. Nine ledger
representation strings differ only in unordered-set iteration; the full
data agrees after that narrow normalization. Preserve both snapshots and
their hashes. Future audit serialization should emit sorted typed arrays.

From the private repository root, with the development dependencies installed:

```bash
python3 notes/review-evidence/wesley-reply-2026-12-03/membership_probes.py
python3 notes/review-evidence/wesley-reply-2026-12-03/binding_proposal_probes.py
python3 notes/review-evidence/wesley-reply-2026-12-03/compare_reruns.py
```

The comparison command reads the preserved captures; it does not rerun an
episode. To obtain a fresh audit, run the five earlier scripts separately
and retain new outputs in a new snapshot. Exact ledger hashes can vary with
Python hash randomization while the represented sets remain equivalent.

[manifest.json](manifest.json) records commands, the independent **344 passed
in 4.32s** suite rerun, source/artifact identities and evidence hashes.
The proposed positive budgeted traces are acceptance specifications for
future implementation; the existing suite does not validate them.
All activity was offline with private current code and scripted transports.
No live service, paid inference, practice scoring, submission or archived
winner execution was used. Historical evidence files remain unchanged.
