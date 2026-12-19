# fork_4 v47 implementation and physical verification

December 19, 2026 · [Confirmed plan](../../update-plan-agent-v47-2026-12-19.md) · [Rebuild and verify](replay.md) · [Manifest](out/verified.json) · [First public gate](out/gate.json)

[Source](../../agent.py) at `dc9be26abbc523e99b3ea54947da5ac7de6ff717` and [distribution](../../dist/agent.py) match NHR reconstructed from [v46](../../agent_v46.py) with plan `15e002e4264c980e01a8d0d0529b3e9476735392`. Both measure 899,833 bytes, SHA-256 `d99cc8d1adbad03c2eac4b72b26e1385339d4bb2ec4e80140249f0bbe1245449`. The 724-byte increase leaves 166 usable bytes below the strict limit. Verification includes all 42 prior frozen triplets.

## Changes and rollback

- [Ending.rescue_checkout](../../agent.py#L12863) includes the selected ID, variant, currency and lightly normalized description in the earlier checkout evidence. It removes surrounding whitespace and one terminal period after three lowercase ASCII letters. Integral prices remain equivalent. Decimal, internal code and pack changes remain visible.
- [The local receipt check](../../agent.py#L12875) uses [Runtime.act](../../agent.py#L2450) on both the final cart read and approval, before observation can restore an old price or charge. Check again after observation. Retain the strict receipt shape and remove temporary state on exit. Preserve the existing rules for held lines, empty-start restoration, payment holds and terminal action.
- [Ending.rescue_plan](../../agent.py#L12729) remembers a validated single-field requirement. A redundant same-field question followed by an explicit approval and placement sentence can now be ignored on a ready held basket without local consent or an approval duty. This exchange cannot create authority or resolve an unknown value. All stock, quantity, ownership and price checks remain in force.
- Revert the repeated-answer rule first to the measured [NH fallback](../v47-plan/out/history-NH.json) on an unexplained action, authority change, resource problem or lost valid order. If either checkout protection fails, hold recovery while repairing it. A full rollback to v46 reopens both known checkout gaps. No changes to ranking, message budgets, grouping, prompts or write semantics.

## Results per file

[Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and [11 controls](out/controls-source.json). [Three further runs of 153 on each path](out/repeat-checks.json) match the pinned reference. [19 planning results](out/panels-source.json), [570 earlier trials](out/fresh-source.json) and fourteen further comparisons match the selected controls. The distribution's first concurrent groups17 run reported a simulated model KeyError. An isolated retry and [three further runs](out/repeat-group-3.json) matched the source and pinned trial. The initial error was not reproduced. Its cause is unresolved.

[The initial source series](out/stability-source.json) also had one different aggregate model request digest on the third pass, at zero-based index 76, changed terms with no envelope and a four-step limit. Its tool calls, arguments, action count, number of model requests, states and completion all agreed. [All 50 isolated repetitions per file](out/isolated-request.json) on v46, source and distribution matched the reference, as did six subsequent full passes. The original observation and discrepancy remain recorded. Only the aggregate request digest was logged. The differing input field and underlying cause remain unknown. Hold release pending better diagnostics if it recurs.

[Ordinary observation](out/integrated-source.json) moves from 329 to 331 correct orders. The 88 justified refusals remain, 117 false refusals fall to 115 and six stay open. Only `t-2ad96ff590` and `t-25d4cb3090` change. Each adds one action and no message. The 163 rejected-group repeats include the same two gains. [Direct hydration](out/history-source.json) gains one order and preserves 38 repeats, reaching 329 orders, 88 justified refusals, 117 false refusals and six open. These records overlap. [Archived requests](out/receipts-source.json) stop at first divergence. 65 of 74 finish exactly, nine stop, 1,146 of 1,254 requests are used.

In [126 earlier delayed-change probes](out/late-source.json), six previous simulator successes become false refusals. The intervention changes local price or fees while the returned receipt still reports the original amount. The agent avoids one approval message, verifies the empty-start additions and removes them before declining. This adds one to three actions. The other 120 are unchanged. Keep this score loss visible and separate from the ordinary comparisons.

## Independent observation

The same 1,245 observations run on [v46](out/independent47-base.json), [source](out/independent47-source.json) and [distribution](out/independent47-distribution.json). Cross single, partial, renamed, full and rejected read paths with one to three lines, reversed insertions, equal-price choices, quantities 4, 2 and 9, sleeves of discs, spindles and cut hose. Vary approval requirements, message limits and the point of mutation. A further single-field panel uses lens mounts, racks and binding strips.

| Outcome | Result on each v47 file relative to v46 |
| --- | --- |
| Changed product, variant, currency, fee or price | 195 conflicting purchases withheld at the view and 30 after approval. Held lines remain intact. |
| Currency already incompatible | 15 existing declines stop earlier. |
| Repeated known answer | 36 correct orders recovered across reply and value fields and a final-contact case. No extra message or new permission. |
| Other observations | 969 unchanged. No new purchase after a mixed or revoked answer. |

The conflicts are injected into local decision state. Withheld purchases receive no justified-refusal credit. Some clear two-clause answers still lose the original field when the earlier reader clears it. Mixed successful groups can also lose evidence. Unverified delivery flags, extra amounts, conflicting cart edits and nontrivial description equivalence need separate work. Every inspected example joins development evidence.

**Hold release.** The first public comparison passed against 469 peers. Require a second run on committed bytes before archival. No paid evaluation, sealed practice, registration or submission.
