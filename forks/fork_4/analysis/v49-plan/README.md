# fork_4 · v49 planning evidence

December 19, 2026 · [Decision and dependency review](../../update-plan-agent-v49-2026-12-19.md) · [Frozen program](../../agent_v48.py) · [Physical verification](../v48-build/README.md) · [Reproduction](replay.md) · [Manifest](out/verified.json)

The frozen source, distribution and archive have SHA-256 `23f3b9471e2357ee55240482690292803001619aed7e08e0afdc5c44a4279ebd` at `037a1517d7f804326556d51cf0ee62e8b99d6041`. The selected disposable program is AC, 899,342 bytes, SHA-256 `48425e45f86368336b87c63d1a5fde73f4db041f1f1529991c8fe08bb7e13dc6`. The working version remains v48. Hold release. No external evaluation or submission.

## What the evidence can establish

The [capacity and syntax record](out/capacity.json) covers seventeen alternatives. A saves 528 bytes without a syntax-tree change. C adds a narrowly defined charge check. [C alone](out/history-C.json) and [AC](out/history-AC.json) preserve the fixed histories and agree in eight further panels of 6,330 overlapping observations. ACB adds a different reserve for held orders. B is rejected. The fallback is v48.

| Investigation | Records | Result |
| --- | --- | --- |
| Frozen baseline | [Exits](out/anatomy.json), [coverage](out/coverage.json), [order of execution](out/mix-AC.json), [archived requests](out/receipts-AC.json) | 419 correct in 540 fixed tasks. All 18 worlds, 6 races and 816 computed combinations preserve the ordinary outcome. Two actual execution orders give the same task results. Stop archived reuse at nine changed requests. |
| Selection | [First addition](out/first.json), [timeline](out/timeline.json), [progression](out/progression.json), [alternatives](out/edits.json), [no-read comparison](out/rank.json), [forced execution](out/dispatch-AC.json) | 80 wrong selections. Eighteen start with an agreeing row. Acting on every unknown or conflicting addition with a unique fit changes 13 earlier successes. No automatic substitution. |
| Unsupported amounts | [Old inputs](out/study48-AC.json), [claims](out/claim-AC.json), [boundaries](out/bounds-AC.json), [question endings](out/forms-AC.json), [broad veto](out/forms-AQ.json) | AC blocks only the specified additional expressions in these tests. Prior simulator credit is lost. No demonstrated improvement in ordinary outcomes. |
| Product scope | [Control](out/claim-base.json), [raw description](out/claim-AW.json), [normalized description](out/claim-AP.json), [combined changes](out/claim-APCS.json) | Whole descriptions can change for harmless reasons. Protect material facts independently. |
| Reserves and contacts | [Incomplete](out/window-ACB.json), [second page](out/covered-ACB.json), [near limit](out/margin-ACB.json), [all pages](out/full-ACB.json), [grant exception](out/grant-AG.json) | ACB recovers 135 synthetic orders and adds 20 open endings on the all-page panel. AG reaches another transcript stop. Neither is selected. |
| Response sequence | [Baseline](out/step-base.json), [stop](out/step-AJ.json), [substitute](out/step-AK.json), [repeats](out/dialogue-AC.json), [group attribution](out/groups-AC.json) | Thirty proposals with wrong sequence numbers are contained by the experiment. No safe normalization established. |

## Validation and repeatability

Run the first two shell blocks of [replay.md](replay.md) together from the repository root for offline verification. They check the Git inputs, candidate reconstruction, analytic joins, behavioral differences, retained results, timing and file digests. The remaining blocks provide regeneration instructions for a disposable copy. The output directory contains the full per-case comparisons, including failed alternatives. Compare observations by task, mode and intervention. Case counts across panels cannot be added to estimate race performance.

Initial screening used the committed v48 source while archival checks were running. After the freeze we rebuilt the candidates from the archive and reran the exit, edit, progression, grant, history, order, boundary, question and all-page comparisons. The repeated files agreed byte for byte. The capacity record gained the freeze and build revisions, followed by the standalone C trial. Early control jobs started before the physical control file existed. They were rerun for AC after it was available. The discarded ACS screening run has no full-deck claim.

[AC jobs](out/jobs-AC.json) and [ACB jobs](out/jobs-ACB.json) each contain 191 completed checks, including 146 exact retained families, 34 historical comparisons and eleven other controls. [Method index](out/controls-AC.json), [three paired resource checks](out/timing.json), [originality](out/origin-AC.json) and [public comparison](out/scan-AC.json) pass. [Changing peer checks](out/peer-change.json) hold the pre- and post-freeze distributions of the two changing lines fixed in turn. None raises the prior worst unpublished similarity. Rerun the public set and independent challenge cases on the actual next build.
