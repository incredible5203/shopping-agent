# fork_4 · v55 investigation

December 20, 2026 · [Decision and acceptance tests](../../update-plan-agent-v55-2026-12-20.md) · [Frozen control](../../agent_v54.json) · [Reproduction](replay.md) · [Offline verification](out/verified.json)

The frozen v54 distribution remains the working agent. X is the only selected experiment. It checks recovery cart receipts in the interval between recording the call and publishing the view. Separate rows can describe the same task under different controls.

| Question | Paired records |
| --- | --- |
| What did v54 preserve and where does it stop? | [Build](../v54-build/README.md), [first blocked conditions](out/anatomy.json), [worlds and mixes](out/coverage.json), [order sensitivity](out/mix-X.json) |
| Could selection change safely? | [First addition](out/first.json), [edits](out/edits.json), [timeline](out/timeline.json), [progression](out/progression.json), [ranking](out/rank.json), [candidate recovery](out/dispatch-X.json), [corrections](out/repairs.json), [first-only substitutions](out/choice-X.json) |
| Which representation is authoritative? | [Evidence history](out/track-X.json), [alias controls](out/aliases-X.json), [direct and ordinary proof](out/lineage-X.json), [type interventions](out/dtype-X.json), [global change](out/history-A.json), [loss of successful orders](out/history-AP.json) |
| What is the effect of replacing cart lines? | [Final snapshots](out/terminal.json), [one edit at a time](out/intervene.json), [both orders](out/sequence.json), [view before mutation](out/preflight.json) |
| When does a failed recovery read become current? | [Trace control](out/cartlog-base.json), [X](out/cartlog-X.json), [earlier alternative](out/cartlog-K.json), [three-field and replay controls](out/cartread-X.json), [paired real and fabricated changes](out/cartflow-X.json) |
| Does history exist during a real checkout? | [Control](out/live-base.json), [X](out/live-X.json), [history-only alternative](out/live-K.json), [excessive terminal holds](out/live-Z.json) |
| What distinguishes X from U? | [Branch control](out/branch-base.json), [X](out/branch-X.json), [U](out/branch-U.json), [ordinary reads affected by W](out/branch-W.json), [forced groups](out/ahead-X.json), [log retention in U](out/ahead-U.json) |
| Which other safety issues remain? | [Approval history](out/census-X.json), [reply substitutions](out/context-X.json), [depth](out/deep-X.json), [terminal budgets](out/close-X.json), [last independent panel](out/study54-X.json), [delivery](out/delivery-X.json), [matching duplicates](out/cache-X.json), [description changes](out/claim-X.json), [billing](out/extension-X.json) |
| Can past removals be reconstructed? | [Affected histories](out/grant-H.json), [missed endings](out/undo-H.json), [combined trial](out/undo-XH.json), [indistinguishable next steps](out/uncertain-HU.json) |
| What supports the scope? | [Capacity](out/capacity.json), [history](out/history-X.json), [preserved requests](out/receipts-X.json), [191 jobs](out/jobs-X.json), [controls](out/controls-X.json), [timing](out/timing.json), [local scan](out/scan-X.json) |

The first disposable trials used the committed source while the build checks ran. After freezing, the input switched to the archived v54 file. The replay repeated the source reconstruction, 132 recovery traces, cart and alias interventions, ordinary and direct X histories, v46–v54 controls and world analysis. Of 177 preliminary records, 176 match byte for byte and the capacity record adds the build and archive commits with identical alternative hashes. Added records cover held carts, the job matrix, resource measurements, originality and public comparisons. The manifest checks 185 evidence files.

Run the first two shell blocks in [replay.md](replay.md) together from the private repository to verify the evidence without regenerating the experiments. The verified manifest covers every other JSON record. Regeneration needs the prior local research inputs. Scratch variants live outside the fork. The scripts use local simulated responses and logged proposals. No new paid or sealed run, live credentials, registration or submission.
