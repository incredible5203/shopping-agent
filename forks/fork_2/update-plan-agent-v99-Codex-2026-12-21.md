# fork_2 v99 decision after the v98 freeze

21 December 2026 in Berlin · [Coverage and reproduction](analysis/v99-plan/README.md) · [Failure and dependency review](analysis/v99-plan/review-Codex.md) · [Recount](analysis/v99-plan/verified-Codex.json) · [Frozen control](freeze-agent-v98-Codex-2026-12-21.md)

## Decision

Select the disposable **carry** design for the next implementation. Keep the v98 archive unchanged. The source produced by the [experiment](analysis/v99-plan/trials-Codex.py) is 899,824 bytes, leaving 175 under the strict limit. SHA-256 is `c4ddbfdb924d19cc1cebcd6d3849eb3ec95219ed0f210c8263ab26975b653311`. No v99 release or submission is authorized by this decision. Evaluation is local.

Rank decisions by the consequence of an irreversible payment, an unauthorized write, a lost legitimate transaction and the likelihood that a shared path appears under a new mix of stores. There are no official probabilities for those outcomes. Across single and mixed worlds preserve exact grants, refusals, evidence, buyer contact and termination. A novel model interpretation may propose what a clause means. Only a verified clause in the buyer's own reply can alter a live permission. All changes below operate on evidence available to the shopper agent.

## Implement together, in this order

1. **Make space without changing logic.** Rename only the four private regular expression imports and their token uses identified by the constructor. Reverse the substitutions byte for byte and restore the old AST. This saves 600 bytes. Reject collisions, changes to string contents, new global lookups, altered call signatures or a different observation in the rename control. Rollback restores the four aliases. Rebudget before adding any logic.
2. **Preserve the strongest active price constraint.** In [the adjacent reply handling](agent_v98.py#L8222) require an eligible direct buyer answer, current topic, no order event, a prior active limit and the immediately preceding protected cart_rule. On a complete supported price-only condition in US cents take the smaller ceiling and prefer strict at equality. Advance the remembered rule to this turn as protected. Leave the live dispatch pause to its own evidence. A subsequent explicit edit can release the basket while the bound survives. Do not change global spending parsing, convert unknown currencies, assume free delivery or waive another limit. The isolated link trial and strict-release challenge distinguish this from keeping an amount for one turn only. Rollback removes the price and rule update together. The narrower price-only trial remains an experiment.
3. **Recognize equivalent restrictions on what may be changed.** In the same adjacent branch, use the protected prior rule to recognize complete restatements limiting payment to items already present or directing the agent to use only those items and add nothing. Feed the recognized restriction through existing fixed, cart_rule and cart_pause handling. Keep edit-only, later explicit edits with payment, direct and finishing branches distinct. Never infer that a partial basket is complete. Rollback removes the restatement matcher alone and reruns the linked price controls.
4. **Separate printed words from an outside authorization.** Before [the cancellation scan](agent_v98.py#L8006), require a directly delivered answer to the current approval question with a wait on the previous turn, no process and no order events. Match the entire printing directive, balanced quotation, separate explicit approval and an independent pay-now clause. Suppress only creation of a cancellation from those printed words. Do not erase an earlier stop, modify reply_holds, waive a price, or skip a payment check. Real cancellation before or after the directive, unmatched quotes, a seller, a failed delivery and quoted permission alone are controls. Rollback restores the original cancellation predicate.

The three semantic edits share the answer parser. Price continuity and edit restatement consume the same prior state. The inscription changes an earlier scan and must remain independent of amount and basket authority. Ship only after repeating their isolated and combined comparisons. No seller, item, race or fixture identifiers enter the runtime.

## Evidence for selection

The [13-way comparison](analysis/v99-plan/contrast-Codex.json) uses 1,544 identical visits including 296 newly formed controls. It checks effects, timing, contacts, tracking, receipts, attempts and limits. [The later challenge](analysis/v99-plan/challenge-Codex.json) crosses 256 inscription and authority visits with 960 separate three-answer visits. It was added after the initial comparison to distinguish competing mechanisms. It does not provide an independent race estimate.

| Variant | Bytes | Correct / 1,544 | Prohibited payments | Forbidden edit operations | Correct / 1,216 | Decision |
|---|---:|---:|---:|---:|---:|---|
| v98 | 899,765 | 1,055 | 352 | 509 | 592 | Control |
| Rename | 899,165 | 1,055 | 352 | 509 | — | Identical observations |
| Cancellation scan only | 899,414 | 1,095 | 352 | 509 | 624 | Include |
| Also suppress the later refusal scan | 899,430 | 1,095 | 352 | 509 | 624 | No additional benefit |
| Fixed basket wording | 899,357 | 1,115 | 292 | 429 | 800 | Include |
| Price for one reply | 899,338 | 1,079 | 256 | 509 | 608 | Insufficient continuity |
| Price plus remembered turn | 899,383 | 1,090 | 247 | 495 | 720 | Include together |
| Price plus immediate pause | 899,379 | 1,306 | 135 | 139 | — | Reject, 52 visits with new faults |
| Always retain pause for price | 899,193 | 1,282 | 159 | 139 | — | Reject, same 52-visit signal |
| Both refusal scans plus restatement | 899,622 | 1,155 | 292 | 429 | 832 | Missing price scope |
| Both scans, restatement and price | 899,795 | 1,179 | 196 | 429 | 864 | Remove second exception |
| Single scan, restatement and price | 899,779 | 1,179 | 196 | 429 | 864 | Missing rule advance |
| Selected combination | 899,824 | 1,190 | 187 | 415 | 1,104 | Advance the remembered turn |

All selected gains are paired. No previously correct visit becomes wrong and no existing failure gains another measured fault. The two rejected pause alternatives also lose no fully correct visits, yet add faults to 52 incomplete ones and cause 14 to take extra external steps. This is why a gross success count cannot select the design. The scan-only and double-scan versions produce identical results on both comparisons. Keeping the separate refusal check avoids changing an additional safety function.

On the 296 fresh visits, 152 correct become 224 and 136 prohibited payments become 24. A price reply at an inclusive boundary still allows unapproved edits and payment on incomplete carts. On the 1,216-visit challenge, 112 failures remain. They comprise 48 cases after an earlier cancellation, 48 after an earlier strict constraint and 16 payments after a wait followed by a neutral restatement. The selected trial yields 288 correct purchases, 16 prohibited payments and 128 prohibited edit operations. The 1,544-visit comparison takes 9,624 internal attempts against 9,303, while external steps drop from 7,760 to 7,650 and local requests stay at seven. The challenge takes 7,047 attempts against 6,349 and 5,388 steps against 5,844. The added decision work is a measured cost.

## Broader non-regression evidence

| Check | Frozen v98 | Selected trial | Interpretation |
|---|---:|---:|---|
| Primary correct | 33,624/34,640 | 33,832/34,640 | 208 gained, zero lost |
| Correct payments | 10,528 | 10,656 | 128 real grants recovered |
| Prohibited payments | 832 | 656 | 176 prevented |
| Visits with forbidden edits | 192 | 144 | 64 fewer operations in 48 visits |
| Missed valid sales | 144 | 16 | Remaining explicit waiver cases |
| Primary attempts / dispatched steps | 212,878 / 167,128 | 213,094 / 167,044 | 20 fewer reads, no unfinished visits |
| Chronological correct | 6,432/10,704 | 6,672/10,704 | 240 gained, zero lost |
| Chronological prohibited payments / edit operations | 2,256 / 5,184 | 2,064 / 4,864 | 192 fewer charges and 320 fewer operations |
| Chronological attempts / dispatched steps | 88,242 / 77,896 | 88,246 / 77,472 | 2,752 valid, 336 missed and 24 unfinished remain |
| Protected controls | 376/568 | 424/568 | All 104 correct paid outcomes remain |

[Thirty store groups](analysis/v99-plan/screen-carry-Codex.json) cover 39,554 observations. Only four groups change. Of the 320 changed visits, 48 recover from the repeated basket restriction, 16 each from two strict-price groups and 64 each from two printing groups. Another 96 lose an improper payment but still have a forbidden edit. Sixteen already correct ready baskets remain correct. One and two requested lines gain 72 and 136 respectively. Direct and finishing each gain 104. This composition matters because a ready basket can be charged without any opportunity to intercept an edit.

[Chronological results](analysis/v99-plan/full-carry-Codex.json) gain 192 early visits and 48 adverse visits. Language stays 1,280/1,280, follow-up 640/640, cross 1,080/1,080 and recovery 360/408. Staged stays 768/3,072. The narrower combined design recovers only 48 chronological visits despite matching the selected primary score. [Additional histories](analysis/v99-plan/retained-carry-Codex.json) retain the same seller actions, including 1,536 illegal edits in the staged half. The 216 literal intervals and 304 quantity states match the prior results. Never add these overlapping denominators.

## Independent work after this scope

| Priority and owner | Smallest experiment and acceptance condition | Failure and rollback |
|---|---|---|
| 1. Authorization at dispatch, Runtime.act and run_cart | Compare the effective edit grant, turn and exact basket before sending an operation. Test interrupted price-only, cancellation, restatement and later release with ready, partial and held carts. Reserve the next legal opportunity when one exists. Verify actual writes at their turn. | Any new premature edit, deferred operation sent without a grant, duplicated operation, missed sale, extra contact or exhausted finish rejects the dispatcher change. Keep the tested parser independently. |
| 2. Initial authority and invalid replies, read_budget, request_scope and note_reply | Initialize the duty independently of extra delivery clauses and unrecognized currency. Validate current speaker, delivery and question separately. Preserve prior wait on a genuinely neutral restatement. Pair silence, seller, buyer, malformed and failed envelopes against real grants and permission to edit only. | Do not accept an invalid reply as permission or block an explicit grant. Revert envelope handling separately from initialization. |
| 3. Product changes and chargeable quote, cart_revision, approval_context and purchase_hold | Vary a color or model, then quantity, unit, fee, payable amount and last approval independently. Keep the ceiling on revisions, require new authorization where scoped, verify delivery evidence on the current receipt. Test unknown units, strict equality, mixed packs, replacement components and a verified lower price. | A stale grant, missing fee, wrong unit, broken compatibility or loss of a valid unchanged line blocks each corresponding change. Roll back quote and grant invalidation independently. |
| 4. Revocation and literal intervals, note_reply, refusal_stands and spending_hold | Bind an explicit withdrawal to the exact earlier condition. Test conditional and reported withdrawals, the next tag-only message, a real cancellation immediately after it and separate later consent. | Never remove unrelated ceilings, seller duties or an earlier refusal. Separate the waiver matcher from the literal counter. |
| 5. Seller rejection and replacements, checkout_refused, checkout_note_stock and late_swap | Remember item, operation, quantity and the evidence revision that led to rejection. Reopen on verified restock. Require separate authority to switch identity. Exercise linked accessories and fallback under a short budget. | Roll back duplicate suppression separately from replacement policy if a valid recovery fails or an unapproved substitute reaches the seller. |
| 6. Quantity reconciliation and safe ending, quote_lines, checkout_observed, refresh_checkout and finish | Distinguish exact current counts, the desired order and proof of a payable total. Test decreased or replaced lines, delayed acknowledgment, stale snapshots, partial receipts and a new exact quote. Reserve one terminal action. | Reject any invented count, cleared ambiguity, unsafe payment, duplicate retry or newly unfinished task. Do not relax the price check to fix the ledger. |

## Promotion and rollback

The [scratch comparison](analysis/v99-plan/gates-Codex.json) passed 158 builder comparisons, with a worst team result of zero across 176 entries after the public comparison. All 49 current checks, 67 duty checks and 56 hold checks passed. The independent evidence and transport results match. This covers the proposed bytes only.

Rebuild independently from the v98 digest. Verify reverse token changes, source and distribution equality, AST scope, strict size, local static and originality checks, all 49 current checks, historical comparisons, simulator, recorded exact-prefix replay, mixed orders, time and memory headroom. Stop reuse at the first differing model request. Inspect wall time and internal retries on short tasks even if tool counts fall. Match the selected per-visit observations, including receipts and refusals, and repeat the negative controls. Check [scratch gate results](analysis/v99-plan/gates-Codex.json) against the current peer set at build time. The five inherited partial suites stay visible. A new unauthorized effect, unaccounted loss, dropped product constraint, additional external call, altered customer contact or exhausted finish blocks promotion. Remove the smallest responsible edit and rerun its interaction tests before reconsidering. These results establish a plan only. No official score or paid-run improvement is known.
