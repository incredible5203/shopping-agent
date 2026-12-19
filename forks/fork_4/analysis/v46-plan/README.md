# fork_4 v46 planning evidence

December 19, 2026 · [Confirmed plan and dependency analysis](../../update-plan-agent-v46-2026-12-19.md) · [Frozen v45](../../agent_v45.json) · [Physical verification](../v45-build/README.md) · [Reproduction](replay.md) · [Verified manifest](out/verified.json)

**AEDF is the selected planning trial.** It contains 899,109 bytes with SHA-256 `8c0264d0e83bd7f2e1dc2c9402021e74621b3e01aa27b634c5de6b06c835f0ce`. Production stays at v45. Keep release on hold.

| Question | Evidence |
| --- | --- |
| Which change caused a different action? | [21 variants](out/capacity.json) include all subsets of E, D, F and R on formatting control A. [1,005 regressions](out/review-AEDF.json), [825 wording cases](out/wording-AEDF.json) and [540 interactions](out/cross-AEDF.json) distinguish stopping an unsupported transmission from withholding payment after a delivery error. [Global amount matching](out/wording-AB.json) and [blanket metadata rejection](out/wording-AW.json) also block valid requests. |
| Can a correct held basket be recovered? | [132 traced outcomes](out/anatomy.json), [history](out/history-AEDF.json) and [coverage by world](out/coverage.json) preserve the selected 417/540. Coverage labels `selected` for AEDF and `trial` for AEDFR. [Two gains](out/history-AEDFR.json) belong to the rejected experiment. [510 recovery](out/recover-AEDFR.json) and [204 grouped-read](out/groups-AEDFR.json) cases isolate the reply grammar and logical-step accounting. |
| Why reject R? | Compare [102 timed changes](out/drift-AEDFR.json), [expanded proof](out/drift-AEDFRS.json) and [pre-observation comparison](out/drift-AEDFRST.json). S and T close the measured conflicts but [six harmless description edits](out/neutral-AEDFRST.json) lose earlier valid orders. The [supported-answer control](out/neutral-base.json) also reveals a residual v45 weakness. |
| Why leave the cart writer alone? | [365 forced assignments](out/dispatch-AEDF.json) include 74 of 80 wrong selections. [No-read proof](out/shadow-AEDF.json) covers 60, while [first-proposal replacement](out/rank.json) would also affect four prior successes. |
| What was repeated? | [Jobs](out/jobs-AEDF.json), [controls](out/controls-AEDF.json), [archived requests](out/receipts-AEDF.json), [static checks](out/origin-AEDF.json) and [public comparison](out/scan-AEDF.json). Compare [the rejected alternative](out/jobs-AEDFR.json) on the same retained families. |

Run the first two shell blocks of [replay](replay.md) together from private/oro for offline verification. Later blocks regenerate measurements using the pinned baseline, earlier evidence and available local inputs. Timings and public peer counts can change. All inspected examples are development evidence. No paid request, registration, submission or live score.
