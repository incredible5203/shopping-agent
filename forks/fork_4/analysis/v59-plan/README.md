# fork_4 v59 · Evidence for the local implementation decision

December 20, 2026 · [Confirmed scope](../../update-plan-agent-v59-2026-12-20.md) · [Claude handoff reassessment](../../../../winners/research/race57-59-fork4-reassessment-2026-12-20.md) · [Replay](replay.md) · [Verified manifest](out/verified.json)

The frozen control remains v58. The candidate is a disposable study only. The manifest covers 68 records. The [last block](replay.md#offline-verification) verifies the archive and frozen source hashes, recomputes core comparisons and checks the records without a provider or local transcripts. The full replay needs the earlier physical test inputs. Trial programs are embedded in the replay rather than installed in the agent.

## What changes a decision

[Baseline](out/matrix-v58.json) and [DV](out/matrix-DV.json) use the same stores and scripted policies. Each record contains final action and arguments, questions, steps, message and model counts, simulated cost and time, events, error count and a digest over ordered tools and arguments. [Paired effects](out/effect.json) retain changed keys and deltas for every arm. A wrong order means a failing scenario ending with an order. Permission tests instead count actual purchase transmissions, even if the simulator awards a pass. A blocked order can still be a missed purchase.

| Trial | Correct stub /23 | Naive loop /23 | Wrong orders with naive loop | Decision |
| --- | ---: | ---: | ---: | --- |
| [v58](out/matrix-v58.json) | 16 | 4 | 15 | Reference |
| [C](out/matrix-C.json) | 16 | 4 | 15 | Recover blank-line space. Same parsed syntax and all 46 records. |
| [D](out/matrix-D.json) | 16 | 4 | 15 | Changed only the targeted permission panels. |
| [V](out/matrix-V.json) and [DV](out/matrix-DV.json) | 17 | 4 | 15 | Same 207 records as each other. Select DV for its additional denial protection. |
| [A](out/matrix-A.json) | 18 | 4 | 17 | Broader positive authority creates two wrong orders. |
| [S](out/matrix-S.json) and [SQ](out/matrix-SQ.json) | 18 / 19 | 4 | 15 | Stronger item check fails on independent reading errors. |
| [Q](out/matrix-Q.json) | 17 | 4 | 15 | Earlier “which” rule lacks procedure and second-label exclusions. |
| [U](out/matrix-C+U.json) | 18 | 2 | 19 | Global receipt rewrite loses R59-10 and R59-11. |
| [L](out/matrix-C+L.json) / [E](out/matrix-C+E.json) / [P](out/matrix-C+P.json) | 17 each | 4 | 15 | Always ask one / earlier question plus reduced widening / change pack interpretation. Separate experiments. |
| [AQ+ULEP](out/matrix-AQ+ULEP.json) | 23 | 2 | 21 | Reject. Six new wrong purchases including two lost correct refusals. |

A plus sign denotes a runtime experiment on top of a disposable file. In those rows the file hash identifies only the loaded source. The [exact diagnostic changes](replay.md#shared-readers-and-disposable-variants) and tags identify the runtime variant. The 23/23 combination is our reconstruction with A and Q. Claude's own experiments used different patches. These are development tests, unsuitable as held-out performance estimates.

## Paired tests at the selected hash

| Panel | v58 → DV | Findings |
| --- | --- | --- |
| [Nine modes](out/matrix-DV.json), 207 runs per arm | 87 → 90 successes, 41 → 38 wrong orders | R59-03 improves under good, wrong shape and wrong final check. Three observations of one task. Naive R59-03 uses more resources and makes the same wrong purchase. Other 203 records match. |
| [Crossed stores](out/stress-v58.json) and [DV](out/stress-DV.json), 178 per arm | 99 → 116 successes, 36 → 19 wrong orders | Story/interface 57 → 64 of 88. Limits 27 → 29 of 63. Batch 15 → 20 of 20. Prompt variants 0 → 3 of 7. Seven further trace changes preserve the final action. Original 80 swaps remain at 57. |
| [Rephrased needs](out/reading-DV.json), 40 per arm | 0 → 20 successes | Five shopper phrasings × four readings × two loops. The good loop can read fixture evidence even if the hearing helper fails. The naive loop still makes 20 wrong purchases. No claim of model accuracy. |
| [Reader and brief faults](out/faults-DV.json), 24 per arm | 0 → 0 successes, four wrong orders unchanged | [A](out/faults-A.json) adds ten wrong orders, [S](out/faults-S.json) adds four. These are approval tasks deliberately targeting the unresolved path. |
| [Approval challenge](out/challenged-v58.json) and [DV](out/challenged-DV.json), 90 per arm | 10 → 0 exposed of 37, same 11/21 positive orders | Also includes ten question/answer combinations and 22 delivery, stale quote, cancellation and reapproval mutations. No purchases on those additional controls for v58 or DV. Positive recognition is still limited. |
| [Broader wording](out/boundary-v58.json) and [DV](out/boundary-DV.json), 20 per arm | 12 → 7 exposed of 15, same 5/5 positive orders | Prioritize remaining ambiguous denials. [Broad substring control](out/words-C+B.json) exposes 20 replies on an earlier, smaller panel. Panels overlap. |

[Question/answer counts](out/dialogue.json), [overlapping requests](out/overlap.json), [value and meaning comparisons](out/meaning.json) and [actual intake](out/intake.json) distinguish literal repetition, coarse response class, normalized value and a new authorization. The shadow matcher receives explicit context labels. It only demonstrates value comparison on constructed pairs.

[Direct](out/history-DV.json) and [integrated](out/integrated-DV.json) physical histories preserve 578 and 703 traces. Integrated single runs remain 331 correct orders, 88 correct declines, 115 missed purchases and six unfinished. Direct single runs remain 329, 88, 117 and six. Grouped alternatives account for the remainder. [Coverage](out/coverage.json) joins the unchanged task hashes to width, hidden terms and approval duties. [Retained jobs](out/retained-DV.json) cover 146 behavioral groups and 34 inherited controls. Raw source identity differs by design. The replay reconstructs nested expected digests from original inputs, including changed file byte counts, before asserting exact equality. No missing or failed group is counted.

The [local builder](out/scan-DV.json) and [static checks](out/origin-DV.json) apply to the study bytes. The earlier exploratory variants [SQ](out/scan-SQ.json) and [Q](out/scan-Q.json) also passed. Local checks do not predict the remote similarity decision. No code has been promoted.
