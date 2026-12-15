# fork_3 v6 plan review

15 December 2026 · [Draft at c9a4c000e](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md) · [Frozen v5](../../forks/fork_3/agent_v5.py) · [v5 review assessment](../fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v5-reviews.md)

**Recommendation — revise the draft before building.** Keep C1, C2 and C3. They cover the main v5 findings, and the proposed purchase assertions, opportunity counts and cost checks address real weaknesses in the previous evaluation. The remaining risk is at checkout. Each component can identify a problem correctly while the agent still orders the wrong cart. Two acceptance criteria also conflict with the underlying data.

I tested v5 offline. The results below distinguish observed behavior from predictions about the proposed design. There is no v6 binary in this review. The examples establish reachable paths, with no estimate of their frequency in a live race.

## P1 · Make the final order depend on verified state

[New probes](probes-Codex.py) · [Recorded results](probes-Codex.txt)

| Controlled case on v5 | Observed outcome | Required v6 behavior |
|---|---|---|
| One bowl and two cups requested. A single-line set tool holds one, two or three cups. Local counts are accurate. | `count_fixes` identifies both wrong counts. `finish` sends only `order` in all three cases. | Repair and verify, or stop without buying. Buy the correct control. |
| Explicit approval required. The first and only answer is “I need more time to decide.” | Native `agent_main` orders despite `done: false`. No hold was ever set. Yes orders and No declines. | No purchase until the shopper approves this cart. |
| The shopper approves one bowl and one cup. The gate then sets the cup count to two. | The order contains two cups. The agent still records one. A read-only stock check preserves the approved cart. | Reconcile every write and invalidate the old approval, or keep the gate read-only apart from messages. |
| The cart already holds an excluded multipack. A single is available. | `states_needs` is false and `_v16_fit` returns `None`. The only action is to buy the multipack. The allowed single control also orders. | Replace and verify, or decline. Keep the allowed purchase. |

**Add one last check shared by all buy paths.** Cover [planned orders](../../forks/fork_3/agent_v5.py#L10697), [model calls](../../forks/fork_3/agent_v5.py#L11406) and [wrap-up](../../forks/fork_3/agent_v5.py#L11618), including the last available step. Check the actual items and quantities against the active requirements, unresolved writes, known exclusions and any explicit approval obligation. Preserve normal orders where no approval is required. Test interactions such as a late exclusion causing replacement after approval.

### C1 · Record a discrepancy and prevent an incorrect checkout

[Draft lines 37–84](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md#L37)

- **A recorded difference can survive to purchase.** The draft relies on automatic repair after `other`. The [quantity guard](../../forks/fork_3/agent_v5.py#L593) returns early for a non-list tool, and [count_fixes](../../forks/fork_3/agent_v5.py#L8908) needs unambiguous ownership. A repair attempt can also fail. Assert the independent store's purchased map on all paths, including missing and residual lines. For a known correct cart require an order. Allowing a decline in every case would hide lost purchases.
- **An unknown write needs a settlement rule.** Preserve confirmed counts separately from pending intent. Blocking another addition prevents one double write, yet an unconfirmed request can still make a cart look complete. Pair two stores returning the same `{}` where one applied the write and one did nothing. Add partial application, failed reads, a read without counts, and a bare flag after a short or excess receipt. Resolve from a fresh authoritative view or a definitive receipt. When the outstanding change can affect what is bought and cannot be resolved, stop without ordering. A malformed ID must not replace the known cart or invalidate its last valid view.
- **Conflicting numbers need priority rules.** For a target of two, v5 correctly rejects `{id: C200, qty: 1, stock: 2}` and the variant with `requested: 2`. Draft lines 43–49 allow either 2 to confirm the line. Give explicit held counts precedence. Exclude metadata, echoes of intent and unrelated flags. Test equal price and count, failure plus an echoed ID, partial lists, a valid empty cart after removal, and wrapped receipts. A contradictory or unassignable response needs reconciliation.
- **One writer is missing from the list.** [The gate](../../forks/fork_3/agent_v5.py#L8132) offers every non-ending tool and [executes calls](../../forks/fork_3/agent_v5.py#L8186) without the receipt handling in [run_calls](../../forks/fork_3/agent_v5.py#L11461). The gate mutation in the table demonstrates the consequence.

### C2 · Require affirmative proof even before the first hold

[Draft lines 88–105](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md#L88) leave the no-hold path unchanged. Track whether approval is required independently of whether a model emitted `hold`. A messaging duty such as stating a total should retain its own completion rule.

[The existing proof check](../../forks/fork_3/agent_v5.py#L8155) iterates only the steps returned by the model. An omitted approval step can leave `unproven` empty. Match the response against every due step. Require an affirmative shopper reply to the approval question for the current cart, after its latest change and any refusal. A line about another requirement cannot prove approval. Test omitted or duplicate steps, unrelated replies, stale proof, no model answer, exhausted messages, one step left, and a genuine approval followed by a read-only call.

### C3 · Correct the labels and cover existing carts

[Draft lines 109–128](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md#L109) require at least 27 of 29 in-stock Cola singles accepted. Three of the 29 have contradictory size fields. `p-674f0aeb5015` says 24 pieces. `p-895d4bb366d9` and `p-a528611ac181` say 12 pieces. Applying the stated count rule leaves **at most 26 of 29**. Of those 26, 20 have no size field.

Prelabel the three conflicts separately. Set a retention floor on the remaining singles and a positive-control floor on the independent labels. Distinguish item counts from mass and volume. Define how `3 pin` differs from `2 pin` despite a shared word, as required by the [existing direct check](../../forks/fork_3/analysis/v5-build/checks_v5.py#L82). Test the actual order with an empty cart, an unrelated held item, an already-held excluded item and a valid held control. The original [exclusion probe](../review-fork3-v5-codex-2026-12-15/scripts/exclusions-Codex.py#L45) starts the partial case with a bowl.

## P1 · Make the historical test executable and discriminating

[Draft lines 64–80](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md#L64) · [Independent count](history-Codex.txt) · [Counting script](history-Codex.py)

1. **Correct the denominator.** The filter selects **40,814 total additions = 40,805 with positive evidence + 9 known failures**. Correct the same denominator in the [fork README](../../forks/fork_3/README.md#L41). A flag or ID echo is weaker evidence than an exact count. The two additional views in [Wesley's replay](../review-fork3-v5-wesley-2026-12-15/out/receipt_on_races.out#L8) both followed failures, E65 and E77. They do not measure the risk of ordering with an unresolved write. That replay substitutes a later recorded view for a hypothetical immediate read. Freeze the harness choice. V5 rejects 7 of 9 without a view and 5 of 9 under that substitution. Never credit an intervening write to the earlier request.
2. **Limit permutation invariance to equivalent requests.** In two tools alone, 347 race 50 `stashToCart` calls and 945 race 53 `SetToCart` calls repeat an ID with conflicting quantities. All **1,292** receipt maps match the final occurrence. Reversing the rows changes the target in all 1,292, consistent with [note_cart](../../forks/fork_3/agent_v5.py#L11031). For example, `A1, A2, B3` produced `A2, B3`. Reversing the two A rows asks for `A1, B3`. Require equal decisions when the target is unchanged. For changed targets, recompute the expected receipt. Independently permute receipt rows and key order, including price-first cases.
3. **Carry state across calls.** Of 32 race 53 partial removals with direct count replies, **20 specify units and 12 omit them**. All 32 agree with the prior balance minus the stated quantity or a default of one. The [old integer filter](../review-fork3-v5-wesley-2026-12-15/scripts/receipt_on_races.py) skips those 12. Replay with an explicit operation schema, prior state, known prices and view availability. Include complete removals with count zero and absent rows, missing quantities, and multi-line receipts wrapped with messages.
4. **Require positive outcomes.** A four-way reader can meet “zero refusals” by returning `unknown`. Require `taken` and the exact local map for all [9,861 unique exact controls](../review-fork3-v5-codex-2026-12-15/out/history.txt#L16), including the 1,541 v5 rejects. Count the duplicate cases separately. For all nine failures assert no false confirmation or state corruption through the final order. Publish four-way totals, read counts and every unexplained discrepancy.

## P1 · Freeze the candidate that actually passed

[Draft lines 130–181](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md#L130) and [work order](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md#L190)

- **Fix the old assertions before the build.** [V4 fixture 198](../../forks/fork_3/analysis/v4-build/guard_fixtures_v4.py#L198) expects a successful removal while its response still holds one unit. This explains [23/24 on v5](../review-fork3-v5-codex-2026-12-15/out/checks.txt#L5). Keep historical files intact. Register a v6 adapter with explicit expected verdicts, including this corrected case. A string such as `"refused"` evaluates to true in a boolean assertion.
- **If O1 is selected, run JC3 before J5.** The proposed J5 tests base v6. JC3 can later select v6c on seven single tasks alone. Test both arms offline, choose once, and run the 153 J5 episodes on the selected bytes. This keeps the same number of paid runs. Attribute optional C playback differences separately. Freeze only the tested SHA-256. Require matching candidate, script and input hashes, expected case counts, successful exit and outcome assertions. Reject stale or incomplete outputs. Define separate checklist states for unselected O1 and for a failed or incomplete experiment.
- **Keep checkout safety binding.** Restore the [v5 rule against premature orders](../../forks/fork_3/build-log-agent-v5.md#L67) for unresolved writes and standing refusals. Add the new direct cases above. Zero opportunities in J5 provide no safety evidence. The verified [checkout_events variant](../fork-diagnostics-2026-12-15/instrument-notice-fork2-v21-second-reply-fork3.md) can test recovery separately. Record its use or deferral. It forces a first checkout refusal and does not exercise every receipt or shopper-approval case.

## P2 · Separate performance, evidence and staging

- **J5.** The [v5 split](../../forks/fork_3/build-log-agent-v5.md#L104) is 91 single passes, 12 K2–K3 baskets and 4 K4–K5 baskets. Losing all four long baskets still gives 103, above 102. Require all 153 distinct cases, report paired gains, losses and unjudged counts by group, and investigate a complete group collapse before freezing. Keep the proposed last-call estimate check.
- **JC3.** Require 112 new complete pairs and identify the 112 prior pairs separately. The [JC2 reader](../../forks/fork_3/analysis/v5-build/jc2_read_v5.py#L62) can skip missing pairs. With [the prior gain of 3.20](../../forks/fork_3/analysis/v5-build/out/jc2_read_v5.out), the pooled threshold of 8 already requires a fresh gain of 4.80 on the same scale. Check for lower pass rates on seeds 4–7 separately as well. If the new arm gains four disclosures in P, loses four passes in N and ties elsewhere, its weighted disclosure gain reaches 8 after pooling. The weighted z for passes is −2.19 on the new seeds and −0.27 after pooling. Keep the original cell weights and disclose the change of baseline. This test cannot establish a gain on long baskets.
- **Main-race score.** Keep the proposed offline K4–K5 analysis on the work list now. Only [2 of 14 hidden requirements](../review-fork3-v5-codex-2026-12-15/out/outcomes.txt#L16) were disclosed. Record which question elicited each answer, whether the selection changed and whether the whole basket passed. Deferring a redesigned interview and the controlled thinking-cost experiment is reasonable.
- **Race readout.** [Public bodies](../../forks/fork_3/analysis/race55/preregistration-race55-v5.md#L79) expose observable actions and replies. Report internal verdicts as inferred or unavailable. Extend R12 to changed carts and distinguish v5 R13 triggers from observed v6 outcomes. Check [race 55 validator stops](../../forks/fork_3/analysis/race55/preregistration-race55-v5.md#L30) when available before staging, alongside R13.
- **Staging.** Reference the [full fork checks](../../AGENTS.md#L1028) including the source release and all applicable unpublished candidates, beyond the current fork_2 and the six. Record size after each change and [combined agent and validator projections](../../AGENTS.md#L1581) for qualifying and the race. A per-episode estimate check alone does not establish run-level cost.

## Reproduction

Run from `private/oro`. The probes reuse the v5 review's local proxy and catalogue. History requires the six local data roots listed in the script. The two reports matched on repeat runs. No model calls, shared replica edits, build, freeze or submission occurred.

```bash
set -euo pipefail
review=notes/review-fork3-v6-plan-codex-2026-12-15
for name in probes history
do
    python3 -I -B "$review/$name-Codex.py" | cmp - "$review/$name-Codex.txt"
done
```
