# Trial design and dependency review for train v119

[Failure analysis](review-Codex.md) · [Decision](../../update-plan-agent-v119-Codex-2026-12-22.md) · [All trial sources](trials-Codex.py) · [Per-visit decisions](properties-Codex.tsv) · [How to reproduce](README-Codex.md)

## Reading the evidence

Each trial starts from the immutable v118 source. The policy never receives a task identifier, target result, seller name or expected price from the scorer. We record a buyer's required action, every seller edit, the resulting basket, receipt, actual charge and termination. A case requiring a new purchase fails if the agent simply refuses. A forbidden edit fails even when the seller never charges. Cases allowing an unspecified edit during a product revision carry `edit=None`. Neither outcome is credited as correct preparation on that dimension. We score each history after the last requested action. The scripted controller has no live inference and is blind to other proposals a real model could make.

The [filter panel](conditions-Codex.json) reproduces the 80 opening, 256 follow-up and 128 additional confirmation controls including all frozen visits. The [appliance panel](air-Codex.json) varies the item, IDs, store, property, fee, price, contact and tool names. It includes 24 scripts × two brief states × two true product values × two disclosure levels × two routes. These factors are crossed within each script. It uses the same underlying simulator. The [ceiling study](ceiling-Codex.json) further crosses 16 dialogues with three price movements and both detail levels and routes on matching products. It includes a real waiver, a replacement condition, a tighter boundary, an explicit negative and a literal reply. These cohorts overlap in intent.

| Trial | Filter correct / 464 | Appliance correct / 384 | Evidence used for selection |
|---|---:|---:|---|
| v118 and factoring only | 204 | 88 | All observations agree after factoring |
| Extract the attribute | 204 | 88 | Recovers 24 and 176 omitted properties. Prevents 4 and 32 charges, leaving earlier bad edits |
| Read the cap | 212 | 144 | Opens the existing price parser for 48 and 352 requests |
| Both request changes | 212 | 144 | 136 and 126 wrong payments remain |
| Preserve only reports | 228 | 88 | Cannot protect an approval that was never recognized |
| Preserve a bounded wait | 284 | 88 | 80 complete gains on filters |
| Hold every noncanonical reply | 240 | 88 | 92 gains and 56 lost successes on filters |
| Pause on a first cancellation | 220 | 88 | 16 prevented edits where permission was already pending |
| Both request changes plus wait | 292 | 176 | Confirms interaction between opening price and later reply |
| **Selected combination** | **308** | **176** | 104 and 88 gains, zero losses. Wrong payments fall from 152 to 44 and 194 to 78. Wrong edits fall from 152 to 136 and 208 to 176. |
| Confirmed objection alone | 270 | 138 | Can block a positive-quantity removal |
| Require proof alone | 268 | 168 | Loses 80 and 24 successes |
| Selected plus confirmed objection | 376 | 262 | Correct reductions fail in separate dispatch tests |
| Selected plus proof | 324 | 276 | Loses 84 and 44 successes |
| Selected plus a diagnostic detail lookup | 448 | 348 | Adds reads in 208 and 172 cases and steps in 136 and 86 |

The 384 appliance cases have no opening wait under the unmodified “do not pay if” path in the capped negative controls. A reply-only fix has no usable prior state there. The joint trial recovers 376/384 active properties. The eight remaining omissions have an “is at least” clause and an empty brief. The 464 filter cases reach 464/464 on this narrow property-presence test. Presence alone cannot prove the property is correct on arbitrary descriptions. The separate 48-brief suite still has 24 incorrect results.

## Detailed dependency boundaries

The [six dependency groups](dependencies-Codex.json.xz) include direct references and nested scopes, field writers, readers, other functions sharing each value and incoming and outgoing calls. Counts below overlap. The [full index](final/functions-Codex.tsv) covers methods outside these groups.

| Group | Functions / fields | Inputs, shared state and downstream risks |
|---|---:|---|
| Brief | 9 / 9 | `brief.items` and `entry` yield `name, shelf, quantity, musts, budget, pick` through `items_of_brief`. `written_quantity` can override a count. Keep `lookups`, `wishes`, `musts`, `ref_values`, `became`, `bound`, `told` and `dropped` distinct. Only the match input changes. Do not overwrite model evidence, split alternatives or merge shelves more aggressively. |
| Permission | 19 / 75 | `send` and `spoken` supply the raw envelope. `reply, sent, number, text, tn, raw, bd, nd, dp, who, txt, reply_failed` establish turn and transport. `msg` joins whitespace and drops final punctuation. `src, ask, tp, ev, process, eligible` restrict the route. `ban` precedes the tentative clearing of `mandate`. Restore only an empty current value under a prior hold. A stop still wins. |
| Prices | 8 / 51 | `budget` and `spending_limits` are separate from `pay_term`. `raw, order, goods, entries, banned, plan, duty, task, single, locked, before_filter, terms` gate the amount. `cap` is in cents, `strict` excludes equality, `None` is unknown. `price_hold, scheduled_cap, duty_limit, total_due, free_due, term_turn` govern different obligations. Keep `lim` and `delivery_term` distinct from a new customer override and from the actual quote. |
| Identity | 7 / 15 | `rows, full, rows_rev, key_memo, adopted, owners_seen, seen_order` feed category, seller ownership, candidate ranking and typed questions. A missing owner differs from item 1. Invalidation must follow the ordered item and shelf mapping through a revision. |
| Product evidence | 12 / 7 | `needs_now` enumerates owner and need. `prop_pairs, known, state, wanted, excluded, choices, part, related, observed_attrs` build evidence. `PROOF` describes missing support. `CONFIRMED` can also describe contradictory fields. A detail read can consume the action needed to finish. |
| Effects | 10 / 83 | `roles, schemas, name, args, preview, edit_hold, held_grant, cart_pause, cart_cancelled, pending_write, count_lock` precede the actual tool call. `cart_at, cart_seen_at, cart_lines, checkout_pending, checkout_quote_pending, checkout_quote_checked, payment_receipt` distinguish a proposal, a committed line and a current quote. Hold, refusal, seller error and a successful receipt must stay distinguishable through termination. |

### Four behavioral edits in three methods

1. **Read the ceiling.** In `Request.read_budget` at frozen line 2309 preserve the original head or match exactly one named item with a single colon property and one token value. Reuse the escaped quantity and name. The existing price grammar consumes the remaining entries. Preserve all actor, order count, process, unit and action checks. No change to `Runtime.order_pattern` or `Runtime.opening_block`.
2. **Read the property.** In `Request.read_items` at 2814 extend the terminal suffix used only for the existing match. Accept one optional “do not check out/pay if the total/cost exceeds” clause in US cents after an already recognized instruction. Preserve the signed meaning of “at least” by leaving that form out. The original request remains available to `read_budget` and `request_scope`. No change to `Item`, fit links, `read_limits` or the seller.
3. **Keep the buyer waiting.** Immediately after `grant_note` at 8255, require `ban == 'hold'`, `eligible` and an empty current mandate. Match one complete report or a bounded wait, objection, refusal to charge, request for time or indecision. `reported` and `fm` retain their current meanings. Do not manufacture `grant_note`, `swap_at`, `delivery_turn` or a previous price. A later real grant can still clear the hold. A scheduled contact, seller role or failed envelope must follow its original path.
4. **Pause changes on cancellation.** In the existing pause test at 8257 accept a prior hold alongside the previous recent-grant conditions. `eligible`, `cancelled_order`, `cx`, the checkout-only exclusion and `resumed_at` remain required. Do not expand the common cancellation grammar. `recent, grant_note, cart_at, cart_pause, waived_swap, copy_left, tag_left, print_turn` span distinct buyer turns and cart revisions. The physical difference on the filter follow-ups is 16 stopped writes.

All [trial programs](final/bindings-Codex.json) were also compared on 3,880 mixed seller visits and 3,080 revisions. The selected bytes keep all observations on both panels, 488 timed cases and 112 later interruptions. The ordinary controls alone would not have revealed the 56 lost positive confirmations. The alternative that holds all noncanonical replies changes 32 revision records even while the count of correct revisions stays fixed.

### Why stronger alternatives are separate

The [dispatch probe](guard-Codex.py) intercepts `env.call` before any seller action. A request to reduce a plastic jug line from three to one while permitting purchase only of glass reaches dispatch on v118. The proposed veto reads `item_id` and positive `quantity` without deriving the previous and proposed counts. Both `set 1` and `remove 2` get blocked. The probe tests the dispatch boundary under a supplied active requirement, independently of whether a model would propose that exact call. A first raw nested test supplied a record without the agent's normalization and could not establish the contradiction. The retained probe applies `_restore` and includes separate matching, refuted and unknown cases.

A future positive-increase test must resolve the exact operation schema, require one current seller line, compute the signed change, and exempt authorized reductions, cancellations and zero removals. Use a confirmed same-owner mismatch to veto only an increase. For missing details, first reuse a current observation. Reserve enough steps for the remaining items, any required buyer exchange, quote and closing tool before issuing a read. Retry only after new evidence. Fail the proposal if the reduction controls regress or any budgeted visit loses a required terminal action.

The [fee and wording study](ceiling-Codex.py) improves from 128/192 to 144 with the selected source. The test-only unconditional restoration reaches 172 but misses four explicit waivers. A bounded restoration reaches 164. A single literal counter reaches 156. Combining them reaches 180 and still charges on 12 negative replies. These wrappers rely on local state outside the agent. They have no replay coverage for multiple copies, held carts and scheduled contacts. A future implementation needs a stored action and quote revision, explicit replacement or withdrawal, a typed copy span and a fresh order-level question after the span. No wrapper enters this release.

For timed messages, compare [every alternative](interruptions-Codex.json) against the original answers, including the two new charges caused by widening literal scope. Require explicit separation of operative customer text, copied text, speaker, outstanding action and cart revision before testing a general cancellation remedy. The [eight cause groups](review-Codex.md) and [loss ledger](losses-Codex.tsv) give the failing inputs. An improvement on another group cannot compensate for one new unsafe action.
