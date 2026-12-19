# fork_4 v43 physical verification

December 19, 2026 · [Scope](../../update-plan-agent-v43-2026-12-19.md) · [Rebuild and verify](replay.md) · [Manifest](out/verified.json) · [Public comparison](out/gate.json)

[Source](../../agent.py) commit `c1521895a35e0a559b22f0ec423074f679d8d1b2` and [distribution](../../dist/agent.py) reproduce KVF from [frozen v42](../../agent_v42.py) and plan `49fb9164821d0632cd3ea4200fcda3252ace28ac`. Both contain 899,543 bytes, SHA-256 `c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad`. The 459-byte increase leaves 456 bytes under the strict limit. Check all 38 earlier archive triplets and the plan against the pinned tree.

## Change and rollback

[Runtime.act](../../agent.py#L2206) snapshots the expected next action number, [order key](../../agent.py#L10270), revision, request, charges, money and selected fields of the ordered rows. Sort held identifiers and object keys. Compare again [when attributing the response](../../agent.py#L2473) before [message_evidence](../../agent.py#L10812) can grant authority. The additional condition applies to a permission question with a nonempty basket. Keep the existing later-message checks, denial handling, notice handling, cart selection, message slots and terminal dispatch. A mismatch consumes the original question. It authorizes no retry. Roll the two local changes back together to v42 if required. Such a rollback also loses the new protection.

## Results per physical file

- [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each ran 191 jobs. The 146 retained families agree on 18,328 overlapping observations. [34 historical comparisons and 11 controls](out/controls-source.json) cover traces, costs, feature indices, timing, static origin and limits. Execution of the distribution queue resumed from the completed job files. The manifest requires an observation from the correct physical path for every job.
- Fifteen extra panels, [570 independent controls](out/fresh-source.json) and [three repetitions of 153](out/stability-source.json) preserve prior results. [Eight planning comparisons](out/panels-source.json) match the selected outputs, including 396 reply faults, 180 wording cases, 252 timing boundaries, nested mutations, nine store and ownership panels, early checkout, the no-read trial and interrupted delivery. In the 396-case test 81 altered-state purchases stop and all 54 clean purchases survive.
- [Ordinary observation](out/integrated-source.json) retains 329 orders, 88 justified refusals, 117 false refusals and six open outcomes on 540 single histories. All 163 rejected-group repeats match. [Direct hydration](out/history-source.json) preserves 328, 88, 118 and six, plus 38 repeated inputs. All wires, approvals, carts and counters agree with v42. The two paths overlap. [Held baskets](out/housed-source.json), [150 independent cases](out/unseen-source.json) and seven other panels are unchanged. [Archived requests](out/receipts-source.json) stop at the first divergence. 65 of 74 finish exactly, nine stop, 1,146 of 1,254 requests are used.

## Independent finding and disposition

[495 new cases](out/independent43-source.json) compare [v42](out/independent43-base.json) and both physical copies including [distribution](out/independent43-distribution.json). Cross one to three lines of vouchers, six-packs and replacement parts with different quantities, single reads, successful groups, partial delivery, rejected groups and renamed multilingual tools. These are 33 conditions repeated across 15 settings. Faults modify local state or delivery at controlled boundaries.

| Observation | Count | Interpretation |
| --- | ---: | --- |
| Changed order state during approval | 150 | Earlier purchases are withheld. No justified-decline credit. |
| Old step or changed quantity | 30 | Extra grants prevented. Neither version ordered. |
| Clean and benign controls | 90 | All still order. |
| Same price, different numeric representation | 15 | **Regression.** A price such as 1244.0 becomes 1244. The scope string changes and an otherwise valid purchase is lost. |
| Inherited exposure | 75 | 45 post-approval changes, 15 split shipping statements and 15 replay markers still reach purchase. |
| Other unchanged controls | 135 | Includes stop, missing contact, limits, stock and contradictory replies. |

**Hold release.** Preserve this exact implementation for diagnosis. The new price regression blocks promotion. The scope check ends when the reply arrives. The simulator can give credit on an injected inconsistency. These cases measure the decision and outgoing action, with no evidence of real charges or incident prevalence. They now belong to development. The first public comparison passed against 462 peer files. Archive only after a separate run on the committed build. No paid evaluation, sealed practice, registration, submission or live ranking prediction.
