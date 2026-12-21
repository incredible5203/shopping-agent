# fork_2 v106 decision after the v105 freeze

22 December 2026 in Berlin · [Frozen control](agent_v105.json) · [Failure analysis](analysis/v106-plan/review-Codex.md) · [Reproduction](analysis/v106-plan/README.md) · [Selection](analysis/v106-plan/verified-Codex.json)

## Decision

Approve two linked changes for the next implementation. Preserve the contents covered by a fixed-basket instruction when the buyer confirms an amount. Extend the existing protection for standalone replies to quoted product text. These changes address different questions about the same authorization boundary. One checks which goods are covered at payment. The other checks whether a reply can change authority at all.

The tested program is the disposable **inscribed** variant in [the trial generator](analysis/v106-plan/trials-Codex.py). It has 899,962 bytes, 37 usable bytes below the exclusive limit and SHA-256 `d17e6cdc6c4fca43f3dad1e4778c1c0b6d87eaee002b21232088328d41a834ef`. The current development and numbered versions remain v105. This decision does not authorize submission, live testing or paid inference.

The priority is the risk of spending on the wrong goods across shops and changed dialogue schedules. Preventing the earlier unauthorized cart operation remains equally necessary for complete task success. Combining an unconditional preparation pause with this payment change produced wrong products and lost orders. Exclude that part pending a separate recovery design.

## Implementation order and rollback

1. **Recover space first.** Start from the 899,790-byte [v105 artifact](agent_v105.py). Replace the private names `_near_holds` and `_amounts` with `_x` and `_y` only at identifier tokens. The result is 899,508 bytes. Assert exact reverse substitution, syntax tree equivalence after expansion and identical observations on 1,522 histories. Check dynamic references and all prior suites when building. Restore the original names if any lookup or scope changes. A different space-saving transformation requires a fresh comparison.
2. **Remember the first protected basket.** At the [adjacent numeric confirmation](agent_v105.py#L8231), after the existing buyer, prompt, active amount and previous fixed-rule checks, lazily store `fixed_at` on this episode. It holds cart_at and a detached held_cart quantity map. Keep the first map through repeated ceilings. Do not copy model-proposed contents, store raw tool arguments or modify the original price comparison. Preserve strict and inclusive bounds.
3. **Retire and enforce together.** Clear that reference only when the [existing direct edit branch](agent_v105.py#L8235) recognizes permission to edit. Preparation-only authority must retain its independent payment wait. With a saved reference and a live fixed rule, compare both edit step and current quantities in [purchase_hold](agent_v105.py#L12972). On a difference return the existing condition_hold, which captures the context for finish. A match merely reaches all other guards. The new code never calls a shopping tool, replays a proposal, clears a cancellation or issues permission. Roll back capture, release and checking as one unit. A stale snapshot with no release handler loses valid purchases.
4. **Protect whole quoted clauses.** Extend the [v105 follow-up check](agent_v105.py#L8242) under its current restrictions. Match quoted label, card, tag and sign text introduced by “should say”, “should read”, “says”, “reads”, or a placement instruction. Keep the previous term, current wait and pause. Require the complete normalized message so an independent clause authorizing an edit is still evaluated. Do not treat quoted text as an instruction to cancel, buy or waive. This extension can be removed separately. Recompute the size, digest and regression results after any rollback.

No changes to product ranking, buyer role parsing, fee calculation, stock resolution, tool schemas, model prompts, timeouts or the general refusal record are approved. The model may suggest the likely meaning of an unfamiliar message or product. The buyer's actual words and the verified seller state remain necessary evidence for a grant. No additional inference is required by this plan.

## Why this scope survived

| Independent local comparison | v105 | Selected trial | Remaining limitation |
|---|---:|---:|---|
| Primary correct / 34,640 | 34,624 | 34,624 | 16 early edits stay open |
| Chronological correct / 10,704 | 8,208 | 8,208 | 2,112 premature edit visits, 336 missed sales, 48 conflicting histories |
| Prohibited payments / forbidden writes in chronology | 864 / 2,816 | 0 / 2,816 | All affected visits already failed at the earlier write |
| Chronological internal proposals / dispatched actions | 88,258 / 74,824 | 89,266 / 74,824 | 1,008 more proposals, no added external action |
| Focused comparison / 1,522 | 1,001 | 1,145 | 404 forbidden edits remain |
| Repeated confirmation and explicit release / 1,792 | 832 | 928 | 1,152 forbidden edits remain |
| Quoted wording and independent instructions / 576 | 384 | 576 | Limited to tested wording and scope |
| Other buyer controls / 624 | 624 | 624 | All visits unchanged |

These comparisons overlap. Do not add the gains or convert them into a race-score prediction. See [individual changes](analysis/v106-plan/effects-Codex.tsv), [coverage](analysis/v106-plan/coverage-Codex.md), [timing](analysis/v106-plan/decisions-Codex.json), [literal controls](analysis/v106-plan/literal-Codex.json) and [seller histories](analysis/v106-plan/schedules-Codex.md).

* A payment guard without a valid release loses 23 prior passes in the focused comparison. Refreshing the protected basket after each price reply leaves 360 prohibited payments in the repeated-confirmation study. Saving the original basket and clearing on a direct grant handles both cases.
* The narrower quoted-text variant leaves 96 prohibited payments on 576 visits. The final extension preserves every one of the 384 valid purchases, including 192 grants on a later turn. The guard and cap are expected to differ while waiting for that later answer. The auditor checks exactly those intermediate differences.
* A combined early pause and payment guard gains more focused passes but introduces new faults on 125 visits, including wrong goods, and increases seller actions on 22 visits. A previously failed visit acquiring another error counts as a regression. The broader change is rejected.
* [CPU measurements](analysis/v106-plan/cpu-Codex.json) use two orders with 1,522 visits each. Candidate medians are 8.34 and 8.02 ms, compared with 8.81 and 8.67 ms. The candidate's first p95 is 15.05 ms against 14.81 ms. These are local process measurements under load, with no speed claim. Monitor the added proposals and tail times under tight budgets.

## Gates for a future numbered build

Reconstruct the approved behavior independently and compare the complete digest and bytes. Re-run the [39,554 shop visits](analysis/v106-plan/screen-inscribed-Codex.json), the full chronological and protected groups, buyer wording, repeated ceilings, identity controls and [6,040 earlier product visits](analysis/v106-plan/products-Codex.json). Match every unchanged observation and every expected changed outcome. Preserve 10,672 primary purchases, 2,752 fully correct chronological purchases and 552/568 protected passes. Preserve receipt identity, correct units and all required contacts. No lost pass, new fault, new unauthorized edit or charge, additional customer contact, additional model request or failed ending is permitted. Preserve legitimate later purchases, revised fees and the separate waiver, cancellation and stock controls.

Repeat the three orderings on the focused deck and the historical mixed shop and chronological decks. Check a fresh episode after a refusal and a grant. Re-run 768 fee cases, 240 price changes and 384 revised snapshots. Compare recorded requests only up to any request divergence. Repeat the common build, identity, security, independent, compatibility, recorded-response and loopback checks before freezing. [Current trial checks](analysis/v106-plan/gates-Codex.json) cover 49 passing current checks, 164 common comparisons and 182 team entries with worst identity result zero. Older partial suites remain incomplete. Roll back a failing unit and repeat joint validation. A lower total error count cannot excuse a new wrong charge or receipt.

## Work kept separate, in risk order

| Priority and component | Next isolated change to test | Evidence required before combining |
|---|---|---|
| 1. Editing before permission | Preserve the proposed identity and quantity without sending it. Revalidate it against a fresh seller view and the same buyer request after a direct release. Recompute a positive operation from the verified state. | [Read-only reconstruction](analysis/v106-plan/intent-Codex.json) finds 576 exact maps but only 216 preliminary candidates with adequate room. Require verified price, stock, compatibility, no unresolved write or choice, sufficient procedure budget, and no new identifier or repeated operation. Reject the entire recovery if authority changes. |
| 1. Empty basket and conditional delivery | Resolve whether the condition governs edits, payment or both. Seek a read-only quote for the planned contents or an applicable delivery policy before the first edit. | Keep unrestricted preparation available. Cross an empty start and an existing cart with missing, Boolean, changed and zero fees. Stop before mutation when proof or authorization is absent. Roll back only the conditional preparation handler. |
| 1. Amount replacement and waiver | Trace the origin and withdrawal of each bound, then separately compare amount, currency, fees and approval. | Reproduce all eight outdoor charges and 32 misses with one changed fact at a time. Exercise strict equality, replacement and cancellation in both orders. No shared cap reset. |
| 2. Legitimate restart after cancellation | Scope the cancellation to the original request, track preparation separately, retire the matched cancellation only after renewed direct authorization. | Pair all seven missed groups with cancellation repeated last, a changed basket, a seller message, undelivered text and an approval for another scope. Preserve excluded terms and refused variants. |
| 2. Required consent after a waiver | Reconcile the original duty with the delivered question, answer, amount and cart context. | A waiver alone must never approve payment. A later valid approval of the same context must be usable. Reject mismatched or stale quotes. |
| 3. Contradictions and short stock histories | Record what a further read can resolve, compare the cost with the remaining steps and reserve a terminal action. | Test identical stale views, corrected aliases, failed refresh, conflicting quantities, propagation across reads, restock and disappearing stock. Never weaken the evidence check to finish on time. |
| 3. Product matching and quantity semantics | Vary catalog mix independently from requested goods, fixed versus additive quantity, pack size, size/color, substitutions and linked components. | Confirm each proposed line has a unique owner and that a cheaper option does not change the authorized item. Exclude any global ranking change until its isolated and combined controls pass. |

No new selection or recovery code is installed by this review. A new numbered build remains a separate operation.
