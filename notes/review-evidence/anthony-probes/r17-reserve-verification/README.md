# R17 reserve-defect verification evidence

Reproductions behind [the verification response](../../../r17-reserve-defect-verification-response.md)
to [Kevin's request](../../../r17-reserve-defect-verification-request.md).
Everything ran offline with scripted inference. There were no network calls, paid
inference or submissions.

## Snapshots
- **Control:** `git archive 4519e72f implementations`. These are the delivered R16 sources, equal to the `e8bb2e5b` artifacts.
- **Current:** copies of the R17 working-tree sources, taken mid-repair at 12:59 UTC and
  again at 13:30 UTC on 2026-12-07.

The hashes and identities of both snapshots are in `outputs/*-snapshot-manifest.txt`.
The snapshots are not stored here. Recreate the control from Git.

## Contents
- `scripts/run_all.sh` regenerates every output in `outputs/`. It ran in a
  scratch directory (`B=` at the top); point `B` at a directory that holds `control/` and
  `current/` engine trees.
- `scripts/s1_repro.py` writes its reserve-gated counterfactual engine into the scratch
  directory only. No script writes into the repository.
- `candidate_tests_full.py` holds all 25 candidate cases, including the `test_d1_*`
  cases for items 1, 2 and 4(a). Those stay with follow-on D.1 and are not adopted.
- The R17 cases (items 3 and 4(b)) were adopted as
  `tests/test_six_candidate_r17_reserve_requests.py`.

The S1 reproduction uses the R16 live world `t-0040fbe66b`. M0 and M1 use Wesley's round-7
`h7` harness from `notes/review-evidence/wesley-probes/round7-5447b8e/multi/`, read-only.
Run with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`.
