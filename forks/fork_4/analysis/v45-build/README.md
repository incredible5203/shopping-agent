# fork_4 v45 implementation and physical verification

December 19, 2026 · [Confirmed plan](../../update-plan-agent-v45-2026-12-19.md) · [Rebuild and verify](replay.md) · [Manifest](out/verified.json) · [First public gate](out/gate.json)

The [source](../../agent.py) at `70a49a1b9496790a420ba1e77f08c753ea834287` and [distribution](../../dist/agent.py) reproduce AIKFJ from [v44](../../agent_v44.py) following plan `00e77e6ea7455a47a83ed6ef9a13dcaaa57bc3f2`. Each has 899,927 bytes, SHA-256 `551dda1e6f2a7aeb3a6478db9c2800bf42b8ea471c6138d517f67a778719c69a`. The net increase is 20 bytes, leaving 72 bytes under the strict limit. The preliminary indentation change preserved the syntax tree and saved 1,090 bytes across 545 lines. The verification checks all 40 prior version triplets.

## Changes and rollback

- [Runtime.act](../../agent.py#L2174) checks the grant before ordering. [Before contact](../../agent.py#L2209) and [on response](../../agent.py#L2474) it uses [CartGate.approval_scope](../../agent.py#L10271). Bind selected row ID and variant. Bind trimmed descriptive text for the newly recognized order-total question. Preserve the v44 integer normalization. Invalidate a changed grant before a purchase attempt, including edits that may be purely descriptive.
- [CartGate.send_allowed](../../agent.py#L10301) suppresses an explicit unsupported additional shipping, delivery, service or tax amount in the narrow US-cent quote form. Waivers, inclusion and recorded charges need separate evidence.
- [CartGate.message_evidence](../../agent.py#L10817) recognizes the exact order-total question only with a current single-answer delivery. It reuses the [grant checks](../../agent.py#L10607). No change to model requests, inventory selection, recovery policy or contact limits.
- If the new wording misfires, disable the alias with its text binding. Retain the identity binding across the reader and writer. The extra charge check can be reverted separately. Full rollback to v44 loses the new identity and charge protections. Repeat the two-path verification on any changed bytes.

## Results per file

[Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and [11 controls](out/controls-source.json). [Three runs of 153](out/stability-source.json) agree. [Eighteen planning results](out/panels-source.json) reproduce AIKFJ, including permission, numeric lifetime, dispatch, interruption, route and proof controls. The [570 earlier trials](out/fresh-source.json) and fourteen additional comparisons preserve the selected controls.

[Ordinary observation](out/integrated-source.json) preserves 329 correct orders, 88 justified refusals, 117 false refusals and six unfinished among 540 histories. All 163 rejected-group repeats agree. [Direct hydration](out/history-source.json) preserves 328, 88, 118 and six, plus 38 repeats. The modes overlap. [Archived requests](out/receipts-source.json) stop at first divergence. 65 of 74 finish exactly, nine stop, 1,146 of 1,254 requests are used. [Held baskets](out/housed-source.json), [150 other cases](out/unseen-source.json) and seven other continuity panels agree.

## Independent observation

The same 67 conditions on [v44](out/independent45-base.json), [source](out/independent45-source.json) and [distribution](out/independent45-distribution.json) each yield 1,005 observations. Cross one to three lines of mosaic sheets, drain inserts and sealing mesh with quantities 4, 1 and 6, single reads, successful groups, partial delivery, rejected groups and renamed tools.

| Observation | Result on each v45 file relative to v44 |
| --- | --- |
| Valid exact order-total approvals | 90 correct orders recovered across six form and state combinations. |
| Selected row ID or variant changed after a basket grant | 30 previously issued purchases blocked. |
| Unsupported additional fee, service charge or tax | 45 previously issued purchases blocked before sending. |
| Eleven subsequent scope changes with the new wording | 165 purchases remain withheld. Old permission is cleared. |
| Active hold | 15 purchases remain withheld. The grant remains on hold. |
| Exposures | Legacy basket approvals can survive a delivery error, replay or pack description change. Different claims about the amount due and a fee inconsistent with recorded charges can still proceed. |

All other rows agree. A prevented order has no justified-refusal credit. This panel is now development evidence. No estimate of live improvement follows from these counts.

**Hold release.** The first public comparison passed against 466 peers. Require a second run on committed bytes for archival. No paid evaluation, sealed practice, registration or submission.
