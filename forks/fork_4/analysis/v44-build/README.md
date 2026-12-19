# fork_4 v44 implementation and physical verification

December 19, 2026 · [Plan](../../update-plan-agent-v44-2026-12-19.md) · [Rebuild and verify](replay.md) · [Manifest](out/verified.json) · [First public gate](out/gate.json)

[Source](../../agent.py) commit `ab803c80cc67ba2591ccdf3275ff04865a2bd29a` and [distribution](../../dist/agent.py) reproduce NZ from [v43](../../agent_v43.py) and plan `14d14f4a37092c4bc3815141780166109d6ec9ce`. Each is 899,907 bytes, SHA-256 `914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152`. The 364-byte increase leaves 92 usable bytes under the strict limit. Check all 39 earlier archive triplets against the pinned tree.

## Change and rollback

[Runtime.act](../../agent.py#L2174) checks a live grant against the current scope before a purchase, clears stale permission and rejects the attempt. The earlier guard can change the first diagnostic. [Before sending](../../agent.py#L2209) and [on response](../../agent.py#L2474) it uses [CartGate.approval_scope](../../agent.py#L10271), which also maps integral float prices to the equivalent integer. No rounding of fractional prices or conversion of textual amounts. [CartGate.message_evidence](../../agent.py#L10816) records the scope at the grant writer. Search, model prompts, recovery, contact limits and tool transport are unchanged. Revert the guard and scope writer together if the lifetime check breaks a control. Retain the numeric correction independently if it still passes. Full rollback to v43 loses both protections.

## Repeated results per physical path

- [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and [11 controls](out/controls-source.json). All retained outputs match the selected trial. [Three repeats of 153](out/stability-source.json) agree. [Twelve planning comparisons](out/panels-source.json) reproduce the selected results, including the 495-case price panel, approval faults, wording, interrupted checkout and isolated read-free evidence.
- [Ordinary observation](out/integrated-source.json) retains 329 orders, 88 justified refusals, 117 false refusals and six open outcomes on 540 histories. All 163 rejected-group repeats agree. [Direct hydration](out/history-source.json) preserves 328, 88, 118 and six, plus 38 repeats. The modes overlap. All carts, messages, action arguments, steps and outcomes on those histories agree with v43. [Archived requests](out/receipts-source.json) stop at first divergence. 65 of 74 finish exactly, nine stop, 1,146 of 1,254 requests are used. [Held baskets](out/housed-source.json), [150 independent cases](out/unseen-source.json) and seven other continuity panels agree.
- The initial exact comparison flagged [crossed payments and endings](out/later-source.json). Six of 216 and six of 972 change only the first diagnostic from `required step pending` to `order not verified`. All 64 other endings agree. Verify each differing record after replacing that single value and require unchanged decisions and counters. Fourteen other extra comparisons pass.
- A separate [570-case panel](out/fresh-source.json) flagged 24 stock changes. Rerunning [v43 and v44](out/fresh-distribution.json) with the same inputs shows those earlier orders stop after the approved row loses stock. Verify the affected rows and require exact preservation elsewhere. This is a prevented purchase, with no justified-refusal credit.

## Independent observation

[705 cases on v43](out/independent44-base.json), [source](out/independent44-source.json) and [distribution](out/independent44-distribution.json) cross 47 conditions with 15 settings. Vary one to three lines of refill cards, lamp sets and replacement panels, quantities, single reads, successful groups, partial delivery, rejected groups and renamed tools.

| Observation | Result per file |
| --- | --- |
| Integral price represented as a float | 15 valid orders recovered. |
| Post-grant facts, label, request or revision change | 60 previously issued orders blocked. |
| Stock, option, cost or fee change already vetoed | 60 vetoes preserved and stale grants cleared. |
| Voluntary approval followed by drift | 15 first attempts withheld. In separate retries, 15 fresh approvals work and 15 repeat attempts without a required duty can still order. Check actual customer requirements before classifying a repeat. |
| Remaining openings | Changed row ID, variant or descriptive text, replay markers and separate fee statements can still reach purchase. A descriptive edit can be harmless. These cases do not establish incident rates. |

**Hold release.** This is a reproducible diagnostic build. The first public comparison passed against 464 peer files. Require a second run on the committed build for archival. All panels now belong to development. No paid evaluation, sealed practice, registration, submission or live ranking prediction.
