# fork_5 · Frozen v6 review and v7 decision · 18 December 2026

**Approve a bounded development change for exact-property orders. Keep release on hold.** Validate the reliability of the basket before widening any route to payment. Confirm a changed line with one cart read when safe. Preserve exact product evidence across a demonstrably identical final quote. Give the buyer one opportunity per shelf to revisit a conflicting or unverified selection. Never substitute, approve or pay on the strength of the suggestion.

The decision covers five changes and a shared time check. They exist as [in-memory experiments](analysis/v7-plan/trial7.py). The working source, distribution and [version file](agent_v6.py) remain at v6. No v7 build, freeze, paid evaluation or submission occurred.

[Initial hypotheses and rejection conditions](analysis/v7-plan/protocol.md) · [Reproduction and field definitions](analysis/v7-plan/README.md) · [Task differences](analysis/v7-plan/effects.csv) · [Store differences](analysis/v7-plan/stores.csv) · [Complete summary](analysis/v7-plan/summary.json)

## 1. What the evidence can establish

The [build](agent_v6.json) is `a4253b7130dc7fef1e64c98ec44afe2cf51858c3`. The freeze is `7150854686c5200c8691588e312b4c1218a8aefa`. All three source copies have 832,294 bytes and SHA-256 `575bbf8472335a2af0293a102944f2a4d66488eb178ec1a3db1d7ff7a87e11f1`. The [full v6 verifier](analysis/v6/verify.py) reproduced the original checkout, panel and preservation records.

The available paid evidence comes from **v5** in the [local simulation](../../notes/race52-57-simulation-Codex) at `a95c669828184c0b7ff6ea017612021aeda59179`. The archived actions reconstruct the shop. The model's brief, internal judgement and complete generation transcript are unavailable. We inspect those actions without continuing a changed request. The 270 unfinished episodes made no store calls. The earlier terminal fix has controlled coverage in v6. Its actual paid effect remains unknown.

### Historical exposure and successful paths

[Per-task observations](analysis/v7-plan/exposure.csv) · [Counts](analysis/v7-plan/exposure.json) · [Earlier timeline](analysis/v6-plan/timing.json)

| v5 outcome | Tasks | Write after last cart read | First conflicting add | Conflicting and eligible details already read, with prior disclosure when needed | Used all three contacts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Correct order | 89 | 0 | 1 | 1 | 88 |
| Correct decline | 40 | 2 | 2 | 2 | 40 |
| Wrong item or quantity | 37 | 0 | 37 | 37 | 37 |
| False decline | 104 | 7 | 38 | 26 | 88 |
| Unfinished | 270 | 0 | 0 | 0 | 0 |

All 89 successful orders had a full read after the last edit. So did all 37 wrong purchases. Reliable cart contents and correct product selection are independent obligations. In the 37 wrong purchases, the driver had already seen at least one qualifying alternative for the first conflicting shelf. This establishes visibility only. The earlier field audit found 38 of 39 bad lines cheaper than the minimum qualifying line. A cheaper-only repair has very little leverage there. In the 104 false declines, 75 reached an optimal product basket at some point and 90 required approval. The seven late edits cannot explain that larger loss.

One successful buyer briefly put the wrong product in the cart, removed it and returned to the original item. [A fresh exercise](analysis/v7-plan/return.json) uses the historical product pair and a separately generated pair. It tests a driver that skips the disputed edit and one that repeats it. Both reach the same correct order in the selected trial. Skipping takes eight store actions and repeating takes ten. The latter preserves the original control wire actions. A positive-quantity discard can leave `dropped` empty, so this history cannot serve as a reliable expression of shopper dislike. The advice confers no authority to restore a removed product.

### What the earlier 449 meant

The [v6 decision control](analysis/v6/panel.json) supplied preselected lines, read the shop response and assigned `cart_lines` and `cart_at` directly. It did not exercise `note_cart`. Correct proposals yielded 450 purchases and 90 appropriate declines. Of 539 conflicting proposals, 449 belonged to affordable tasks and 90 to unaffordable tasks. The driver always requested a decline after a failed decision and offered no replacement. Those 449 were conditional refusals. They are neither observed v6 paid failures nor an estimate of lost score.

The new study separately tests an echo without a prior full read, an explicit cart read, a current offer after approval, competing edits and missing details. The observation histories make selection the strongest likely source of recoverable main-race value among the tested changes. Basket verification is a critical dependency on stores returning changed lines. Its isolated count below overstates historical exposure because the decision driver deliberately omits an ordinary cart read. The prevalence of narrow live quotes is unknown. Status validation has first implementation priority because it prevents additional unsafe purchases.

## 2. Call paths, state and earliest demonstrated causes

[Whole-source call and state map](analysis/v7-plan/dependencies.json). Line numbers refer to the frozen v6 source. Follow the links into the original methods.

### A. Recency can turn unreliable data into checkout authority

[`read_basket`](agent_v6.py#L10458) decodes groups, identifiers, quantities, costs and totals. [`order_view`](agent_v6.py#L10541) chooses `cart_view` when `cart_seen_at >= cart_at` and otherwise uses `recent_cart`. The parser can return internally consistent lines while the envelope explicitly says partial, stale or unsuccessful. A recent explicit read suppresses the local uncertainty issue. This affects the computed signature, displayed total, approval prompt and [terminal veto](agent_v6.py#L2101). An accurate arithmetic sum cannot establish completeness.

**G** adds an issue to a grouped cart with an explicit negative or uncertain status on its envelope or lines when exact terms are active. It covers the tested failure, staleness, cancellation, availability, completion and success signals. Keep clean positive flags, false negative flags and all existing checks. This sits at the shared parser used by explicit reads and acknowledged mutation snapshots. It must precede R. Four complete-looking unreliable snapshots were paid by R alone. G + R refused all four before asking the shopper. The fresh status controls exercise twelve adverse signals both on the envelope and on individual lines. V6 dispatched on all 24, G blocked all 24 and retained the four clean controls.

### B. A changed line is recorded but cannot prove the whole basket

[`carry_out`](agent_v6.py#L14428) calls `act`, absorbs the response and reaches [`cart_learned`](agent_v6.py#L14522). [`note_cart`](agent_v6.py#L11665) learns the quantity key, updates `cart_lines` and records `cart_at`. An identifier and count alone provide no grouped basket and set `cart_uncertain`. The same method is used by `set_cart`, `run_count_calls`, `cart_writes` and `last_line_fix`. [`cart_holding`](agent_v6.py#L13414) treats local lines as a nonempty basket. [`finish`](agent_v6.py#L13363) can therefore reach checkout without obtaining a full read.

When duties exist, [`gate`](agent_v6.py#L11112) checks the basket before obtaining approval. Without duties it returns early and `dispatch_issue` blocks the unconfirmed order. Decline or fallback can follow in either case. Clearing `cart_uncertain` on the echo would allow a hidden difference in quantity, lines or charges.

**W** records the epoch only for an unambiguous single positive changed-line echo matching the local quantity. Reset eligibility on any new cart call, including failure. Before the order gate's early return, require the unconfirmed cart to be the only remaining issue and all exact terms to be satisfied. Keep previous receipt, pause, pending, cancellation, contact and timing exclusions. The tool must have its own unambiguous cart-view role, compatible read description and name, and a closed no-argument schema. No effectful or opaque fallback is allowed.

Consume the marker before the read. Require one recognized list and one payable total, line identifiers, integer quantities, matching unit prices and matching names when supplied. Reject unknown additions, fees, discrepancies, malformed quantities or unreliable flags. Set only the verified snapshot and its observation step. Preserve the underlying uncertainty and all final checks. Never infer a new line or change a price to make the read agree. A direct dispatch bypassing the gate still holds. A second gate call cannot spend another read on that edit.

### C. The final price check can invalidate the approval it was meant to protect

[`act`](agent_v6.py#L2118) checks dispatch, runs [`refresh_before_pay`](agent_v6.py#L2073) and checks dispatch again. The nested offer call reaches [`unspelled`](agent_v6.py#L2243) and [`collect_fields`](agent_v6.py#L10596). A flat current quote can omit the original nested facts. V6 replaces the previous exact fields with an empty record. `invalidate_terms` advances `version`, clears the matching `gate_ok` and receipts, and drops `total_told`. [`order_signature`](agent_v6.py#L10793) includes that version. A buyer can therefore receive approval for 16 GBP, recheck the same notebook at the same price and stock, and then refuse because the matching authorization disappeared. A true product change must have that invalidating effect.

**R** scopes the exception to the one final read selected by `current_offer_tool`. Reset the context even on error. Require existing named proof, matching identity, category, title, price, stock and currency, successful `offer_matches` and a closed scalar projection. Only the tested availability count and orderability additions qualify. Reject extra or overlapping property keys. Ordinary product detail and comparison reads retain replacement semantics. A changed quote, incomplete identity, new field, nested payload, refusal or contradictory availability cannot reuse this exception. No permission is manufactured or restored. A genuine changed record must still invalidate the old signature even if later changed back.

### D. Exact-field protection arrives after a bad edit

[`field_requests`](agent_v6.py#L10634) and [`bind_field`](agent_v6.py#L10648) establish visible or delivered property requirements. `collect_fields` keeps raw keys and scope. [`field_issue`](agent_v6.py#L10666) protects the final basket. It does not guide the buyer before the first write. [`replacements`](agent_v6.py#L12598) deals with lost products and [`swap_fits`](agent_v6.py#L12695) requires a cheaper choice plus other constraints. Neither generally repairs an inexpensive, available product with the wrong named value.

**H and J** share the [`call_reply → carry_out`](agent_v6.py#L14296) boundary after argument preparation and before mutation. H requires an observed contradiction. J requires a detailed record where a required field is absent. Its wording must say unverified. Missing facts alone never establish a contradiction. Suppress both on unresolved values, ambiguous shelf ownership, other explicit musts on the item, unsupported edits, prior authority, exhausted credit or inadequate time. Match the requested quantity and one explicit add operation. Leave batch replacements, removals, internal cart writes and opaque operations unchanged.

Compare the observed alternatives for that shelf. Require the exact values, usable stock, known price, compatible stated currency, no active removal or unavailability flag, a unique lowest observed price and room under the recorded total with existing lines. This check covers the current subtotal. It does not establish a global optimum, future lines, cross-item compatibility or undisclosed fees. Return one suggestion per shelf without a wire operation. Only a separate buyer action can select the alternative. If ignored, retain the final veto. The advice does not schedule another search, spend a shopper contact or change the submitted arguments.

### E. New work competes with the final verification window

A narrow offer can be skipped in v6 when rushed or when too few steps remain. The first combined trial purchased after a slow cart read, after slow approval following a read, and after slow approval following a new selection. The [failed arm](analysis/v7-plan/stores.csv) is WHRZ. Reserve the read, required procedure, applicable per-line offer checks and terminal step. Discard a slow verification result. After a successful recovery or advisory, preserve the obligation to recheck when a recognized current-offer tool applies. If time or steps become insufficient, hold dispatch. All three controlled purchases stopped. This guard travels with W, H and J. Unrelated v6 deadline paths, reserved carts, hidden stock and unrecognized tools still need separate investigation.

## 3. Controlled results and rejected designs

### Identical store menus with real mutation bookkeeping

The [panel driver](analysis/v7-plan/panel7.py) starts each branch with the same visible-clause brief and a new shop. It reads all pages and compares the observed menu. It issues the required question directly, then passes the supplied initial choices through real cart mutations, the gate and dispatch. The cooperative driver makes a separate edit only when given a candidate. The earlier model's messages are never reused. Each of the 540 tasks contributes one eligible proposal and 539 also contribute a conflicting proposal. Counts below describe 1,079 paired decision branches. A task may occur twice.

| Arm | Correct orders | Correct declines | Feasible declines | Suggestions | Cart reads | Contacts | Gate calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v6, G or R alone | 0 | 180 | 899 | 0 | 0 | 360 | 0 |
| H alone | 0 | 180 | 899 | 161 | 0 | 360 | 0 |
| J alone | 0 | 180 | 899 | 238 | 0 | 360 | 0 |
| W | 450 | 180 | 449 | 0 | 450 | 540 | 360 |
| W with rejection only | 450 | 180 | 449 | 161 | 450 | 540 | 360 |
| W with price-only suggestions | 515 | 180 | 384 | 175 | 515 | 566 | 412 |
| W + H | 611 | 180 | 288 | 161 | 611 | 603 | 486 |
| W + J | 688 | 180 | 211 | 238 | 688 | 643 | 566 |
| G + W + H + J + R | 849 | 180 | 50 | 399 | 849 | 706 | 692 |

The test intentionally gives v6 no independent full read after a line echo. Every pre-gate view reports an unconfirmed basket. The zero purchases in this control measure that branch. The panel has no live offer role, so R needs the separate store controls below. All 450 affordable eligible proposals paid correctly with W. Of 449 affordable conflicting proposals, 161 recovered through H and 238 through J. Every completed purchase matched the requested quantities, minimum total, budget, disclosure and required consent. All 180 unaffordable branches declined. Price-only advice named 110 ineligible products in 175 suggestions. A generic rejection cannot point the cooperative driver to a replacement.

| Capability | Paired branches | Correct orders | Correct declines | Remaining feasible declines |
| --- | ---: | ---: | ---: | ---: |
| Specified property | 179 | 171 | 0 | 8 |
| Shopper-supplied property | 180 | 168 | 0 | 12 |
| Multiple categories | 180 | 164 | 0 | 16 |
| Approval | 180 | 171 | 0 | 9 |
| Multiple categories with disclosure and approval | 180 | 175 | 0 | 5 |
| Unaffordable | 180 | 0 | 180 | 0 |

**Limits of recovery.** With only the proposed products inspected, the selected trial issued zero suggestions and recovered zero of the 449. With the full menu and a driver that repeated its original choice, it issued 399 suggestions and recovered zero. Neither driver caused an incorrect purchase. In the [50 remaining cooperative cases](analysis/v7-plan/remaining.csv), 26 tied on the lowest observed price and 24 lacked a usable fact group on the proposed product. Keep both abstentions. Resolving a tie or exploring absent facts needs a different experiment.

The selected branch uses 10,338 store calls versus 9,143. The increase is 849 verifications and 346 approval contacts. The 692 scripted gate calls cost 692,000 simulated microdollars in aggregate. Per-run peaks were 19 of 55 steps and 2,000 of 48,855 simulated microdollars. Buyer decisions, retries and discovery reasoning are free in this driver. These totals cannot predict provider charges.

### Full entrypoint and negative controls

[79 store variants per arm](analysis/v7-plan/stores.csv) · [Explicit reads and repeated gates](analysis/v7-plan/boundaries.json)

| Trial | Completed purchases | Completed refusals | Unresolved | Contacts | Steps | Scripted model calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v6 | 2 | 75 | 2 | 32 | 219 | 673 |
| R | 9 | 68 | 2 | 32 | 219 | 673 |
| G + R | 5 | 72 | 2 | 28 | 211 | 677 |
| W + H + J + R | 14 | 63 | 2 | 44 | 262 | 666 |
| Selected | 10 | 67 | 2 | 40 | 254 | 670 |

The two v6 purchases were preserved. Eight additional completions cover stable and expired-reservation quotes, a clean flagged snapshot, a changed-line read, explicit conflict, missing property, a cheaper invalid distraction and a combined correction plus read. The two unresolved fixtures switch from an unconfirmed refusal to an unconfirmed authorized purchase attempt. Neither is counted as a win. There was exactly one terminal attempt per entrypoint. First model requests differ on 33 inputs and first action sequences differ on 35. The maximum simulated charge rose from 9,000 to 10,000 microdollars. No unknown charges occurred.

The result depends on the guards. Blind echo trust plus R paid for one notebook when two were required. Blanket preservation paid after a changed title, category or finish. R without G paid on four unreliable snapshots. The unguarded time variant skipped live checks on three paths. None is approved. The selected combination still accepts the inherited unrecognized-offer control without a current check. Its underlying product is stable in that fixture. This does not prove availability when the store hides a change.

## 4. Implementation, acceptance and rollback

| Order | Development unit | Acceptance and smallest rollback |
| --- | --- | --- |
| 1 | G in `CartGate.read_basket` | Preserve clean controls and block all 24 adverse explicit reads and four adverse snapshots. If G fails, roll back any widened payment path that depends on it. |
| 2 | W in `CartGate._state`, `Runtime.act`, `CartLines.note_cart`, `CartGate.gate` and a read helper | Keep one attempted read per eligible epoch, zero new mutations, no probe on protected or insufficient states, no duplicate contacts and all 450 eligible affordable orders in the echo driver. Remove the marker and probe together on regression. |
| 3 | R in `Runtime.refresh_before_pay`, `Request.unspelled` and a projection helper | Preserve one live check, current scope and existing approval on unchanged confirmed evidence. No new payment on a changed, partial or ambiguous reply. Remove only the scoped exception if this fails. Retain the time guard for W and advisory paths. |
| 4 | H, then J at `Loom.carry_out` with one shared qualification helper | Require the separate 161 and 238 recoveries, no change to valid proposals, no unsafe candidate and no implicit second edit. Disable J independently on unsupported missing-field evidence. Remove the shared suggestion path if H or the shared eligibility test fails. |
| Throughout | Shared reserve and timing checks | Block all three slow paths and all repeated unresolved terminals. If the check fails, disable the affected recovery until it passes. Keep v6 frozen as the complete fallback. |

The [candidate comparison](analysis/v7-plan/comparison.json) covers eleven changed or new reachable methods. The disposable source is 841,666 bytes, up 9,372. It has 1,122 reachable functions, passes the source policy checks and has zero new normalized function or paragraph matches against the frozen inventory of 454 peer hashes across 476 paths. The implementation must stay strictly below 900,000 bytes, preserve the single-file entrypoint and model restrictions, rerun the live peer and source-policy checks, and exercise each changed method from the built agent. Review actual code deltas before freezing. The trial hash is evidence for this decision.

[Preservation](analysis/v7-plan/preserved.json) matches the 89 v6 planned stores, 24 additional stores, 17 ownership checks, 29 revisions, 13 further boundaries and the original 1,079 supplied-cart decisions. It retains the 469 older records, 184 v5 stores, 39 other controls, 15 budget revisions, eight grant paths and public-client checks. Require the same comparisons against the implementation. Preserve the 12 deliberate holds in the 89 and the existing unresolved outcomes in their own denominators. A new unauthorized operation, lost successful path without a demonstrated cause, overspend, changed contact prohibition or repeated pending terminal blocks adoption.

## 5. Separate work and release limits

1. **Discovery and willingness to reconsider.** `read_shape`, `fill_facts`, `turns`, `call_reply`, `run_calls` and the independent cart builders decide which facts become visible and how feedback is used. Measure partial menus, ranking and true driver responses before changing them. Do not equate an eligible observed candidate with a proved global minimum. Do not automatically rewrite a submitted cart.
2. **Dialogue capacity.** `question_rounds`, `next_question`, `compose`, `send`, `bind_field`, `quote_matches` and `prove_duties` share the contact budget. The driver supplies the required question on purpose. Optional questions exhausted the available margin in many historical successes as well as failures. Test scheduling separately under competing duties, negative replies, revised terms and one remaining contact. Keep contact bans and fresh permission intact.
3. **Product and cart semantics.** Unsupported request wording, ambiguous owners, missing detail blocks, tied prices, per-item caps, conflicting additions, unknown fees and incomplete cart grammars need independent controls. G is limited to the tested explicit statuses on exact-property orders. W requires a narrowly described no-argument read. Evidence from a narrower protocol cannot authorize broad aliases or weaken an unknown charge.
4. **Stock, reservations and timing.** Test opaque offer tools, unobservable stock changes, reservation expiry, latency near the final step and changed terms after approval independently. The new deadline guard applies to the recovered paths. V6 can still skip a check in other rushed paths.
5. **Terminal ambiguity.** Keep `purchase_pending`, `purchase_refused`, `turn_open` and `end_episode` conservative. A refusal with possible billing evidence cannot prove that a second payment is safe. The two new open outcomes and 23 open outcomes in the earlier 184 remain unresolved. Require an authoritative reconciliation mechanism before considering retries.

**Decision boundary.** Development may proceed within the tested scope. Live score improvement, real inference cost, autonomous recovery, general store coverage and readiness for paid evaluation or submission remain unestablished.
