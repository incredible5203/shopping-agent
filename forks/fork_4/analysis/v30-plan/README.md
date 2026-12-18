# v30 planning evidence · December 18, 2026

[Decision, causes and rollback gates](../../update-plan-agent-v30-2026-12-18.md) · [Frozen control](../../agent_v29.json) · [Verification summary](out/verified.json) · [Reproduction commands](replay.md)

The [trial definitions](trials.json) contain exact, single-occurrence replacements against the frozen v29 text. No trial is installed. `VFGMJ` is the proposed combination, SHA-256 `9a160c3897a793555493cebc445c255a5e7ad3d7a43b5f45ce1576e098c5fbe9`. All experimental agent copies live outside the source tree. No new Python script, new paid measurement, wallet operation or submission is part of the decision.

| Trial | Purpose | Disposition |
| --- | --- | --- |
| V, W | Full-field price-review and transaction pauses, or broad word matching | Select V. W affects unrelated subjects. |
| F | Local fabric vocabulary | Select F within existing eligibility checks. |
| A, D | Stop edits on an invalid first answer or on every cleared field | Reject both. See the [first interrupted prefix](out/strict-first.json), [broader interruption](out/strict-edit.json) and [loss of eight valid outcomes](out/test-groups.json). |
| B, R, G | Block unresolved baskets, require every associated row, or use a separate veto with fresh correction | Select G. B and R lose verified outcomes. |
| M, U | Use a validated cumulative read offset, or bypass alignment | Select M. U authorizes adverse orders. |
| P, X, T, J | Restrictive schema, unrestricted prefix, status shortcut or restricted transition | Select J only. Preserve the differences described below. |
| Z, N | Remove the end exception, or add a budgeted notice with receipt checking | Defer both. No reliable end path in every tested state. |
| O | Fill a missing owner from an exact aisle label | Reject. It opens a duplicate-category order and a non-cheapest order. |

## Reading the evidence

* The [index](out/audit-index.json) covers the selected methods, mutable fields, nested environment state and class bases before and after the edit. The static index is supported by on-wire observations.
* The 21 `test-*.json` panels pair the actual v29 control and each variant by case key. `before` and `changes` contain both sides of each changed row. Reconstruct the complete control for `frozen-*` from [v29 build reports](../v29-build/out) by overlaying `source.changes` on `base.rows`. For the other panels use [v29 plan reports](../v29-plan/out) named `chosen-*` and overlay `KVFRCAQ.changes`. The audit checks each complete digest, every stored delta and the candidate identity. `wrong`, `unknown_order`, `valid`, completion and calls have separate meanings. Each store retains its own grading. Do not combine counts across families.
* Eight `independent-*.json` reports retain their full controls and keyed differences. [Widths](out/independent-widths.json) and [follow-up clarification](out/independent-recheck.json) challenge the interaction. [Chain](out/independent-chain.json) reruns the previous malformed-group experiment. [Authority](out/independent-statements.json), [material](out/independent-materials.json), [contract](out/independent-contracts.json), [owner](out/independent-owner.json) and [disclosure](out/independent-quotes.json) cases include successful and harmful alternatives. These tests are now development inputs.
* [The inherited matrix](out/matrix85.json) preserves 50 full-row comparisons by digest and 35 legacy results. `matches_trial` verifies the four old deviations after normalizing file identity. The [payment failure](out/strict-payment15.json) is retained with [row-level isolation](out/diagnosis-payment15.json). The separate [trace failure](out/strict-trace.json) has [method and action comparisons](out/diagnosis-trace.json). The [prefix mismatch](out/audit-prefix.json) and `kept-challenge` result retain their older observed digests. No comparator was relaxed.
* [Single and rejected calls](out/audit-coverage.json), [accepted reads](out/audit-accepted.json), [cart evidence](out/audit-carts.json), [cheaper alternatives](out/audit-recovery.json), [ownership](out/audit-owners.json), [ready and missing approval](out/audit-reserve.json), [contact timing](out/audit-slots.json) and [proposed wording](out/audit-approval.json) use v26 recordings or simulated branches at visible prefixes. Compare these with the [74 older histories](out/check-history.json) and [payment paths](out/audit-paths.json). No score is assigned to an unobserved model continuation.
* [Contact and cost](out/audit-cost.json), [paired timing](out/audit-timing.json), [resource limits](out/check-limits.json), [reach and team checks](out/check-static.json) and [the shared gate](out/check-scan.json) are local. File identities, original assertions and per-case outcomes take precedence over totals.

Run the first two blocks of [the command reference](replay.md) in one Bash shell from the private repository to verify the saved result. Full regeneration uses the remaining commands in a disposable checkout. A new physical build needs its own fresh cases and current peers.
