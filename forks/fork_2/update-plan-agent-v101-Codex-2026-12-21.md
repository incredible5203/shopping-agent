# fork_2 v101 decision · Preserve buyer conditions through a revision

21 December 2026 in Berlin · [Frozen control](freeze-agent-v100-Codex-2026-12-21.md) · [Failure analysis](analysis/v101-plan/review-Codex.md) · [Reproduction](analysis/v101-plan/README.md) · [Independent recount](analysis/v101-plan/verified-Codex.json)

## Scope and priorities

Select the **combined** experiment for the next implementation. The frozen control has 899,658 bytes and SHA-256 `ba07566ddf0710dd1c822b2cbefe08a9c43f93628ab566804267935ea372442e`. The [disposable reconstruction](analysis/v101-plan/trials-Codex.py) produces 899,564 bytes, SHA-256 `0a00e39505a4e19b4fb206af4ccd3171eb45a0d31d95afbd2f09208a9365e831`. This is a plan. The working agent, distribution and numbered v100 stay unchanged. No v101 release, paid evaluation or submission is authorized by this decision.

Start with the buyer's changing choice and price. An earlier approval can survive a correction while its price limit disappears, so the same defect can cause either a premature sale or an overcharge. Then protect the existing contents after a non-authorizing answer or a failed reply. These decisions are upstream of both direct checkout and recovery. Their expected value across changing stores comes from preventing irreversible actions without sacrificing verified purchases. The number of deliberately repeated fixtures is not an estimate of race frequency.

## Implementation order and individual rollback

### 0. Recover room

Shorten only the private list-of-strings alias _Strs to _L at Python name tokens. The existing helper checks for name collisions. Reverse the changes byte for byte and restore the old abstract syntax tree. Check public interfaces, introspection, imports, annotations, schemas and prompts. This saves 726 bytes, leaving a base of 898,932. Require zero changes in all observed fields on the 1,130 paired visits. Stop and revert the alias if any differ. Recalculate room before adding behavior.

### 1. Retain the price and renew the wait on an explicit product correction

At [note_reply, immediately after eligible](agent_v100.py#L8214), require a direct in-scope answer, an order question, no order events, no prescribed process and an active amount recorded before [record_spending](agent_v100.py#L2395). Match the complete polite instruction to use the specified item instead and wait for approval or permission. Preserve the active amount and strictness in pay_term. Set delivery_turn to this turn and delivery_term to active. Do not select an item or infer approval from this text. Demand the normal later authorization for the actual current basket and apply the existing payable amount check, including fees. Never copy a grant from the old variant.

The 230-byte change gains 145 in the focused comparison. Retaining only the price gains 24. Retaining only the wait also gains 145 here, but leaves pay_term empty on the next revision. The independent [132-case continuation](analysis/v101-plan/continuity-Codex.json) distinguishes the two. A second change followed by permission at 905 against a 900 cap fails with the wait alone. Both fields prevent the charge. Across that panel correct outcomes rise from 44 to 77 with the wait alone and 99 with both. All 33 authorized purchases remain. There are still 22 strict-bound and 11 comma-separated failures. In the first group the opening price term never existed. In the second the complete correction did not match. Do not broaden the match or invent a missing amount in this step.

Rollback this whole assignment on a stale price after a genuine waiver, a newly missed authorized lower-priced replacement, an overwritten stricter condition or an unapproved substitute. Never remove the independent basket, pending-write or fee checks to recover a sale.

### 2. Restore the basket restriction on a neutral answer after a conditional price

Inside the [adjacent cart rule](agent_v100.py#L8223) require eligible, an active amount, a protected prior rule at turn minus one, and an immediately preceding complete conditional price answer. Accept the tested inscription, arrival question and question about waiving a price or checkout limit. Restore cart_pause and the surviving pay_term before the current conditional-price branch. Keep any already valid authority to pay for a complete basket. A question about removing a limit leaves it in force. A later real release still passes through the usual approval checks.

This 266-byte change gains 36 alone. Setting delivery_turn indiscriminately on the neutral answer lost nine previously successful ready-basket purchases. Reject that alternative. Revert this assignment if a previously correct purchase disappears, an inscription authorizes anything, a later release fails, or an earlier edit is excused by the final receipt.

### 3. Preserve the edit restriction when the reply fails

Immediately before [the existing failed-reply rule](agent_v100.py#L8250), check reply_failed and a protected prior cart_rule exactly at the preceding turn. Require no process or transaction events. Set only cart_pause. Let the original code advance the prior rule. Do not parse the failed text as approval. Do not create a new price, grant or payment wait. This 136-byte change gains 24 alone and 60 when combined with step 2. Revert it on any interference with real seller evidence, prescribed order steps, a later valid release or a recovered purchase.

Step 1 plus steps 2 and 3 consume 632 bytes. The final candidate leaves 435 usable bytes. Confirm the full digest with an independent constructor and compare the entire syntax tree outside note_reply after reversing the alias. The first three changes share reply processing, but their grant, price and edit conditions must remain distinct.

## Why these alternatives were selected

[Identical inputs](analysis/v101-plan/contrast-Codex.json), 1,130 per program. Gains and losses compare visits, while new faults include additional faults on previously failing visits. Prohibited writes count operations.

| Intervention | Correct | Gained | Lost | New faults | Prohibited charges | Prohibited writes |
|---|---:|---:|---:|---:|---:|---:|
| Frozen control or alias alone | 802 | 0 | 0 | 0 | 281 | 185 |
| Restore amount alone | 826 | 24 | 0 | 0 | 257 | 185 |
| Renew wait alone | 947 | 145 | 0 | 0 | 136 | 185 |
| Restore both on correction | 947 | 145 | 0 | 0 | 136 | 185 |
| Neutral answer, retain price | 838 | 36 | 0 | 0 | 248 | 135 |
| Failed answer only | 826 | 24 | 0 | 0 | 259 | 151 |
| Both basket safeguards | 862 | 60 | 0 | 0 | 226 | 101 |
| Pause on every conditional price | 870 | 68 | 0 | 10 | 227 | 75 |
| Also renew the wait on neutral answers | 998 | 205 | 9 | 9 | 78 | 101 |
| Broad early pause with the latter change | 1,018 | 225 | 9 | 19 | 71 | 58 |
| **Selected** | **1,007** | **205** | **0** | **0** | **81** | **101** |

All 335 valid purchases remain. The selected program, v100, the correction alone and the rejected joint approach each reproduced the same complete observations in three orders per program. The [state comparisons](analysis/v101-plan/path-Codex.json) cover 108 examples on nine variants. The full primary result includes 144 additional visits where state changed and outcome stayed correct. Confirm their receipts and permissions individually.

## Gates for the independent implementation

| Measure | v100 | Selected experiment |
|---|---:|---:|
| Primary correct / 34,640 | 33,976 | 34,200 |
| Primary charges without approval | 608 | 384 |
| Primary valid purchases / misses | 10,656 / 16 | 10,656 / 16 |
| Primary visits with forbidden edits / unfinished visits | 48 / 0 | 48 / 0 |
| Primary external actions / attempts | 166,916 / 213,098 | 166,916 / 213,546 |
| Chronological correct / 10,704 | 7,104 | 8,064 |
| Chronological prohibited charges / edit operations | 1,728 / 4,288 | 1,008 / 3,008 |
| Timed valid purchases / misses / unfinished | 2,752 / 336 / 24 | 2,752 / 336 / 24 |
| Timed actions / attempts | 76,816 / 88,326 | 75,016 / 88,126 |
| Protected correct / 568 | 520 | 520 |

1. Rebuild the [30 shop panels](analysis/v101-plan/screen-combined-Codex.json) from the frozen source, with all 39,554 observations and the independent scoring subset. Reconcile all 368 primary differences. Correct outcomes increase by 64 each for lamps, paper and water, and by 32 for studio tools. Each route gains 112. All 224 are one-line revisions. Two-line outcomes are preserved here. No loss, new error, extra contact, extra external step per visit, changed successful outcome or added model request is acceptable. Check both versions on new inventories, quantities, units, linked goods, spare contacts, strict and inclusive limits, partial carts, stock changes, direct and fallback tools and mixed orderings. Block unexplained differences even if another shop improves.
2. Repeat the [timed and protected schedules](analysis/v101-plan/schedules-Codex.md). The gains are confined to five groups of 192 visits where all replies precede action. When a write occurs between answers, 960 of 3,072 remain correct, with 960 misleading final states. Both protected differences retain outcomes. Record the time of each dispatch and the latest valid consent. Reject any increase in harmful operations even within an already failing visit.
3. **Account for local work.** The [initial design](analysis/v101-plan/design-Codex.md) called any extra attempt a rejection. The [event audit](analysis/v101-plan/effort-Codex.md) distinguishes repeated internal proposals from actual seller calls. The selected primary result has 448 more locally refused payment proposals over 224 improved visits and no added external actions. On the focused comparison 105 additional blocked edits and 314 additional blocked payments accompany 87 fewer calls. Three nested cart reads occur on each side. Accept this measured local cost only on corrected visits, at most three additional proposals per visit. Require no increase in dispatched steps, nested reads on the comparison, requests, deadline failures or customer contacts. Profile CPU and latency in the independent build. A local retry is still work. Reject any larger or unexplained increase.
4. Recheck [wording, follow-ups, spare contacts, shipping, timing, intervals and inventory](analysis/v101-plan/preserved-Codex.json) with their original expectations. Repeat the frozen control's historical panels, 470 ordered changes, mixed orders and recorded request comparison. Stop replay on the first new request. The [scratch gate](analysis/v101-plan/gates-Codex.json) passed 49 current checks, 160 builder comparisons and 178 peer entries with worst overlap zero on the team check. Repeat on the installed and independent copies against the same peer set. Keep all five incomplete historical suites visible. Do not release a version with an unexplained difference.
5. The model may suggest a product, propose a clarification or flag ambiguity. Code must establish buyer identity, successful delivery, exact authority, remaining allowance, current item identity, count, currency, total including fees, seller confirmation and stop conditions. Never resolve a conflict by treating model confidence as permission. Do not change prompts, inference budgets, tool order or approval policy globally in this build.

## Deferred work in priority order

1. Close the interval before the next answer without losing legitimate later edits. Compare deferral with a verified re-plan after release. Preserve time for a fresh read and a safe exit. Do not adopt the rejected unconditional pause.
2. Test the scope of each opening price clause and later explicit veto separately from product correction. Preserve strict comparators and verified units. Exercise indirect delivery questions, reported speech, repeated refusals and punctuation. The focused amount-only, veto and late-veto histories still fail in 11 cases each. Fail closed on ambiguous withdrawals.
3. Prove a free-delivery condition independently at edit and payment time. Keep a separate definition of tag text and its exact duration. Preserve genuine waivers and later buyer grants without withdrawing unrelated duties.
4. Share a stock rejection across planners with a bounded lifetime. A substitute still needs permission. Separate authoritative cart observations from requested items and payable quotes before revisiting stale lines, restocks and recovery deadlines.

The [detailed dependencies and rejection tests](analysis/v101-plan/review-Codex.md) apply to each deferred change. After the selected trial 440 primary visits remain unresolved. These findings do not establish readiness to submit.
