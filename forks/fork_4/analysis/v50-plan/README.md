# fork_4 v50 planning evidence

December 19, 2026 · [Decision and implementation order](../../update-plan-agent-v50-2026-12-19.md) · [Frozen control](../../agent_v49.py) · [Build checks](../v49-build/README.md) · [Verified manifest](out/verified.json) · [Reproduction](replay.md)

F changes the two alternatives of the existing charge check in `CartGate.send_allowed`. The measured candidate is 899,375 bytes, SHA-256 `dd41ddcf1c337be03a408489e02f98d976d9fdd1544e735e1d36794aa3c6cd10`. Roll back to the full v49 bytes on any unexplained change. The working agent and the distribution remain v49.

## Read the evidence

| Question | Saved inputs and results |
| --- | --- |
| Where does recovery stop? | [132 histories](out/anatomy.json), [417 first decisions](out/first.json), [802 edits](out/timeline.json), [additions](out/edits.json), [later deviations](out/progression.json) |
| Could a different product have worked? | [Early execution](out/dispatch-F.json), [available information](out/shadow-F.json), [zero-read choices](out/rank.json), [single and mixed worlds](out/coverage.json), [execution order](out/mix-F.json) |
| Does the fee check preserve valid messages? | [v49](out/extension-base.json), [rates L](out/extension-L.json), [surcharges P](out/extension-P.json), [combined F](out/extension-F.json), [broad J](out/extension-J.json), [v49 cases under F](out/study49-F.json) |
| Can an affirmative answer be trusted? | [Original delivery](out/delivery-base.json), [D](out/delivery-D.json), [N](out/delivery-N.json), [strict E](out/delivery-E.json), [step S](out/delivery-S.json), [paired control](out/cache-base.json), [combined DF](out/cache-DF.json), [step conflicts](out/step-F.json) |
| Can a previously edited cart be recovered? | [Original](out/undo-base.json), [strict H](out/undo-H.json), [relaxed T](out/undo-T.json), [combined DFH](out/undo-DFH.json), [H histories](out/history-H.json), [grant G](out/grant-G.json), [interaction V](out/grant-V.json) |
| Are earlier successes stable? | [Full histories](out/history-F.json), [requests](out/receipts-F.json), [held carts](out/fresh-F.json), [normalized comparisons](out/matched-F.json), [continuity](out/continuity-F.json), [retained jobs](out/jobs-F.json), [controls](out/controls-F.json), [timing](out/timing.json) |
| What blocks adoption? | [Rejected combination](out/adverse-deck-DF.json), [withheld notices](out/delta-physical-notices-DF.json), [conflicting replies](out/delivery-DNF.json), [remaining wording risk](out/change-wording-F.json) |
| Are the candidates reproducible? | [17 byte profiles](out/capacity.json), [F originality](out/origin-F.json), [F public check](out/scan-F.json), [DF public check](out/scan-DF.json) |

## Method and interpretation

The first experiments used the committed v49 source. The build, archive and frozen source were then checked for byte equality. Construction, traces, ranking, coverage, charged language, response pairs, removal scenarios and the F histories were rerun with the frozen source. The identity record now includes the freeze and build commits. Only observations tied to those exact program hashes are used. A disposable scan interrupted during temporary file handling was discarded and rerun from scratch for both candidates.

Read the plan before treating a count as a score. Historical replay, diagnostic action substitution and synthetic faults use different assumptions. Group repeats and world combinations overlap the original 540 tasks. The paired cache test reuses the repository replica's exact-envelope branch, then changes the hidden approval fact while keeping visible evidence equal. It demonstrates a limit on inference. The retained DF experiment stopped in 15 jobs. Six gave different row sets, five broke an explicit payment precondition and four stopped on further assertions. Differences on the six sets are saved on both paths. No unvisited payment assertion counts as a pass.

For offline verification, run the first two shell blocks of [replay.md](replay.md) together from `private/oro`. Regeneration requires earlier development artifacts and the original local histories. Check the [manifest](out/verified.json) to detect a changed record. No paid inference, sealed practice, release, registration or submission is authorized by the plan.
