# fork_5 · Frozen v7 review and v8 development decision · 18 December 2026

**Approve a development change in three stages. Keep release on hold.** First close the paths that accept contradictory cart evidence. Then make the shopper's one unresolved named question the first optional question when an interview is already running. Finally let the buyer reconsider conflicting choices with redundant requirements, explicitly empty detail blocks or equal observed prices. When a result page remains open, give the buyer one notice before offering any product. The buyer is responsible for making the next read or edit. An answer to a product question cannot authorize payment.

The working agent, distribution and [version file](agent_v7.py) remain at v7. The experiments use memory only. There was no v8 build, freeze, new paid evaluation or submission.

[Protocol and rejection rules](analysis/v8-plan/protocol.md) · [Evidence and reproduction](analysis/v8-plan/README.md) · [Task differences](analysis/v8-plan/effects.csv) · [Store differences](analysis/v8-plan/stores.csv) · [Summary](analysis/v8-plan/summary.json)

## 1. Evidence, expected impact and limits

The [frozen record](agent_v7.json) names build `d66f521a97c90edaada6ce50bf31035fa23a8954`. The freeze is `183bc0bf73ee13d7aaae581cd7f32befa2720031`. Each source copy has 842,685 bytes and SHA-256 `2db9f1e14fa37b78d51eff21e834889f2232fd70769132fb1fc317b9bce199e7`. The [v7 full verification](analysis/v7/verify.py) reproduced the frozen records. The [dependency inventory](analysis/v8-plan/dependencies.json) covers 1,122 v7 functions and 516 state names. Static references include potential callers. The exercises below establish decisions on particular paths.

The most recent available paid evidence for this line is the [v5 action history](analysis/v7-plan/exposure.csv) at `a95c669828184c0b7ff6ea017612021aeda59179`. There are no paid v6 or v7 outcomes here. The original model's internal brief and rationale cannot be reconstructed. We checked the recorded shop actions against the original verdicts and never used later answers to score changed requests.

| v5 outcome | Tasks | First conflicting add | Both choices already examined with required disclosure | All three contacts used |
|---|---:|---:|---:|---:|
| Correct order | 89 | 1 | 1 | 88 |
| Correct refusal | 40 | 2 | 2 | 40 |
| Item or quantity error | 37 | 37 | 37 | 37 |
| Feasible order refused | 104 | 38 | 26 | 88 |
| Unfinished | 270 | 0 | 0 | 0 |

All 37 incorrect purchases had a cart read after the last edit, as did all 89 correct purchases. A valid receipt can document the wrong product. All 270 unfinished episodes made zero store calls. The earlier terminal-role fix has [controlled coverage](analysis/v6/README.md). Its paid effect is unknown. The [earlier timing study](analysis/v6-plan/timing.json) and [v7 history](analysis/v7-plan/exposure.json) support keeping the approval reserve. The fixtures do not establish which paid episode would benefit from any trial.

**Expected main-race impact.** Question ordering and reusing exact requirements have the strongest joint case. They affect acquisition of hidden information, basket choice and approval opportunities across several stages. Search coverage comes next because a local price minimum can produce a wrong purchase. Empty detail blocks and price ties are narrower recovery cases. Contradictory acknowledgements have unknown production frequency and high consequence. They are the first engineering prerequisite for any wider recovery. The 0.55 qualification threshold and race score remain unmeasured.

## 2. Checkout anatomy

### What actually authorizes a purchase

[`carry_out`](agent_v7.py#L14603) first considers the pending edit. [`act`](agent_v7.py#L2124) owns the store call. [`note_cart`](agent_v7.py#L11762) separates refusals, complete baskets and incremental acknowledgements. `learn_units` and `count_line` maintain the local quantity estimate. `cart_at`, `cart_seen_at`, `recent_cart` and `cart_uncertain` determine whether [`order_view`](agent_v7.py#L10582) trusts the last view, the edit response or that estimate. Reservations affect the final offer check.

[`gate`](agent_v7.py#L11207) runs `verify_echo` first, then handles procedural duties. With no remaining duties it can return success even when the cart is invalid. The nine explicit-read controls call it twice. Both calls succeed on the no-duty fixture. [`dispatch_issue`](agent_v7.py#L2107) still checks pending attempts, silence, cancellation, the exact order signature, [`basket_issue`](agent_v7.py#L10725) and `field_issue`. In the corrected price cases the final dispatch is what stops the order. Tests that inspect only the gate's Boolean miss this distinction.

[`verify_echo`](agent_v7.py#L11152) only remedies an unconfirmed, matching two-key line under the existing schema, step, timing and contact conditions. A positive flag plus conflicting content cannot be promoted to an eligible echo. Do not retry a write or use the correction to obtain another approval. A subsequent independently confirmed cart view remains a separate source of evidence.

### Root causes and independent corrections

| Change | Earliest observed cause in v7 | Development decision and preservation condition |
|---|---|---|
| S, status | [`read_basket`](agent_v7.py#L10485) checks status only when `field_terms` is nonempty and misses stock and orderability aliases. An ungrouped positive receipt can also contain a negative status. | Use the same explicit negative vocabulary on the root, direct cart envelope, lines and acknowledgement. Retain the old exact-refusal path below. Require clean and positively confirmed equivalents to continue. |
| A, line identity and quantity | [`note_cart`](agent_v7.py#L11806) accepts a positive flag and applies requested quantities locally, even for a different listing, a Boolean quantity or an explicit short fulfilment. | On an incremental positive single-line add with an id, compare it and its typed quantity with the resulting local line. Duplicate quantity fields or a mismatch invalidate confidence and the reservation. Test both live and expired reservations. |
| B, incomplete receipts | The first status, identity and price corrections still paid after an anonymous short count, an additional pieces count, an unexpected total, a separate fee and a nested stale marker. Local price and quantity remained authoritative. | Check anonymous and pieces counts, explicit payable totals, a positive added charge and negative status one dictionary down. Keep a bare successful acknowledgement, a matching anonymous count, equal total, zero fee and healthy metadata. A delta that cannot be distinguished from a resulting count remains a reason to hold. |
| P, conflicting price aliases | [`read_basket`](agent_v7.py#L10534) checks different fees only when the designated price key is absent. Its second pass overwrites the unit quote in dictionary order. | Require all explicit unit-price aliases to parse and agree. Leave a separate subtotal alone. The malformed-first and conflicting-first variants used to pay. Reversing the conflicting keys already caused a refusal. Both orders now stop. |

A shared status check initially broke a legitimate prior approval. [`refused_unchanged`](agent_v7.py#L11750) requires an explicitly unapplied change, one exact id and units group, an allowed envelope, identical prior lines and payable total, and no existing ambiguity. On the non-property path only, separate the negative action result from the enclosed prior snapshot when both `ok` and `applied` are false. Pass the untouched original receipt to the strict comparison. A changed count, stock field, charge, partial result or missing total still fails. Removing the entire safeguard instead permits payment on a pending cart. See [R, S and the repeated-gate tests](analysis/v8-plan/boundaries.json).

The [57 entrypoint scenarios](analysis/v8-plan/stores.csv) ended in 20 payments, 36 refusals and one unresolved terminal attempt on v7. **Eight status contradictions and six identity or count contradictions led to payment.** The selected experiment stopped all 14 before contact, kept six clean payments and added seven valid orders. It ended with 13 payments, 43 refusals and the same one unresolved attempt. No second terminal request was issued. The separate [13 receipt forms](analysis/v8-plan/limits.json.xz) include five additional contradictory forms blocked by B after S, A and P. Neither set estimates incident frequency.

## 3. Questions, product evidence and buyer authority

### Q can change what the rest of the agent knows

[`field_requests`](agent_v7.py#L10675) records exact shelf and property names. A requested question starts with an unresolved value. [`ready_to_ask`](agent_v7.py#L7499), `interview` and `question_rounds` govern normal entry and remaining resources. `ask_late` can use the same [`ask_next`](agent_v7.py#L7855). The v7 selection order is follow-up followed by `lane_pick`. The explicit unresolved property may never appear among the model's optional labels.

After any usable follow-up, and only before the first contact, prefer one explicitly requested, unresolved property with a unique item owner. Preserve an already aligned first label and its wording. Allow an empty optional lane inside the existing interview. Keep [`compose`](agent_v7.py#L7931), `message_args` and [`send`](agent_v7.py#L8143) in charge of the actual message. A previous question, answer, ambiguous owner, multiple requested properties, hold, contact ban, pending payment, exhausted messages, time or steps blocks the new priority. An unusable split question with no partner cannot itself consume a message.

`send` calls `keep_receipt`, [`bind_field`](agent_v7.py#L10689), `revise_total` and `reply_pushes`. A newly bound or contradictory value calls [`invalidate_terms`](agent_v7.py#L10631), advances the version and removes stale receipts, approval and the remembered total for those terms. `hear_answer` and `settle` still update the interview. A wrong shelf, missing answer, cancellation, denied approval or missing product proof stays closed. An unrelated product question never doubles as checkout consent.

The first priority trial F changed the wording and subsequent model requests in four preserved lamp cases, one order and three correct holds. The narrower Q reproduced all four histories. In the independent notebook store it asked about finish before packaging, obtained a matching answer and then requested separate approval. One available contact reserved for approval produced no optional contact. See [question and receipt checks](analysis/v8-plan/limits8.py) and [store observations](analysis/v8-plan/stores.json.xz).

### M, E and T share one pre-edit decision

[`items_of_brief`](agent_v7.py#L2403) can carry the same requirement as both a brief obligation and an exact raw field. [`absorb`](agent_v7.py#L3172) and [`collect_fields`](agent_v7.py#L10637) bind raw detail evidence to a listing and its owner. [`reconsider_edit`](agent_v7.py#L14532) runs before the write. A returned message uses no environment step. Only a separate buyer edit can change the cart.

| Change | Failure and rejected shortcut | Selected rule |
|---|---|---|
| M | A nonempty `musts` list vetoes even a literal duplicate. Dropping that veto outright allowed a different raw key, conflicting value or extra paper requirement. | With nonempty `musts`, every obligation and additional told string must reproduce a bound raw property and full value. Keep key case, trim whitespace and case-fold only the value. The v7 path with no `musts` remains unchanged. |
| E | A recognized but empty dictionary has no fact block. Treating every missing block as empty also activated stale, partial, duplicated and absent evidence. | Record a single explicit empty detail dictionary for a known owner only under the tested clean status conditions. Clear the mark on replacement. The mark explains why the proposed row needs review. It can never qualify a replacement. |
| T | The first two qualifying costs being equal vetoes the whole choice. Picking the first sorted id ignored shopper preferences. | For an express cheapest instruction, present every equally priced qualifying observed option together, up to eight short identifiers. Exclude the tested tie preferences, additional told duties and unresolved requirements. Let the buyer choose. A tie does not prove availability, acceptance or authority. |

The initial check still requires a positive add under the recognized schema, exact item count, total budget, no linked choice, no existing authority, enough remaining work and one owner. A replacement needs all requested fields, stock, price, currency and buyability. Prior lines consume the budget. The narrower current total applies. `suggested_edits` prevents repeated suggestions. `recheck_due` reserves the [applicable final offer check](agent_v7.py#L2073). A stale cart, surcharge or denial after a correct new choice still prevents payment.
## 4. Incomplete searches change the decision

A buyer can have the right property and the wrong minimum price. [`note_read`](agent_v7.py#L3748) retains tool names, arguments, observations and read versions. [`coverage`](agent_v7.py#L5303) follows learned page shapes. In this fixture [`paging`](agent_v7.py#L3648) could not resolve the search response into a complete shape even though it contained a next token. The v7 choice code sorts only `field_rows` already known. Observed price order says nothing about unseen cheaper listings.

The partial-search driver reads the first returned page plus the originally proposed products. The control and all candidates see the same inputs up to the first change. The independent shop judges against the full catalog. All rows below include 180 appropriate refusals.

| Initial information and buyer response | Correct purchases | Wrong minimum | Feasible refusals | Page notices | Total steps |
|---|---:|---:|---:|---:|---:|
| v7, first page | 553 | 6 | 340 | 0 | 7,400 |
| Wider advice with no search check | 739 | 14 | 146 | 0 | 7,664 |
| D, withhold advice silently | 493 | 0 | 406 | 0 | 7,306 |
| Selected, ignore the page notice | 493 | 0 | 406 | 489 | 7,306 |
| Follow a notice issued only after finding an affordable option | 756 | 0 | 143 | 263 | 8,443 |
| Selected, follow the earlier notice and reconsider | 899 | 0 | 0 | 489 | 9,364 |

The unrestricted expansion generated 19 overpriced options, with 14 actual nonminimum orders. Eight of those orders were new. **Reject it.** A silent veto cuts off useful searches. When the driver stops at the notice, the selected rule sacrifices 91 prior valid orders, recovers 31 other orders and holds the six overpriced ones. All 91 losses required disclosure, split between 55 single-item and 36 basket questions. Each lost order had a visible match and an outstanding page. The agent could not establish that the visible minimum would remain best. All 91 return when the driver reads on. This is a material availability cost and a release risk.

**Select C and N together.** C distinguishes an outstanding continuation from a matching later request using the same tool, remaining arguments, typed token and a page-like parameter. Test a new query, another tool, an unrelated parameter, a repeated cursor and a pending opening. A positive marker in the opening without a certified continuation remains unresolved. N places the one-per-shelf notice after the conflict and scope checks but before requiring a local option or a local affordable price. The result carries no product id and performs no read. A second identical proposal cannot generate a second page notice. A buyer that completes the search can still receive one actual product suggestion.

The [143 traced exits](analysis/v8-plan/coverage.csv) break down into 129 with no qualifying observed alternative and 14 with an observed cost over the cap. The [earlier notice](analysis/v8-plan/coverage.json) restored those 143 for a buyer that reads on. This used 754 additional steps on those orders, including checkout. It prompted 83 additional searches and 167 extra steps on correct refusals. No previously completed order used extra steps compared with the later notice. In [17 state variants and five opening stores](analysis/v8-plan/notice.json), the notice never wrote the cart, consumed a shopper contact or authorized payment. Tight steps, elapsed time, denied credit, prior approval, linkage, a different duty, unsafe operations and a pending terminal attempt stayed outside the new branch.

The search check alone loses six previously correct purchases even when the buyer follows it. The next page reveals a second or third equally cheap match in all six. This activates v7's tie veto. With T, the earlier item appears among the independently valid options in every case. **Never ship the price-tie expansion without the coverage check, or the coverage change alone as a recovery feature.**

A continuation check cannot prove the whole catalog was examined. Opaque wrappers, absent tokens, unobserved products, changing sort order, expired observations and pagination outside retained read calls remain open. A different unresolved query can conservatively delay a purchase. No unrestricted browsing, automatic pagination or universal cheapest guarantee is included.

## 5. What the joint trials establish

The [decision ledger](analysis/v8-plan/panel.csv.xz) covers 540 tasks with 540 eligible and 539 conflicting initial proposals. The two proposals share one underlying task. In a full run 450 eligible and 449 conflicting proposals can end in an affordable order. Each set also has 90 unaffordable cases. Neither the 1,079 decisions nor the repetitions across configurations are independent paid episodes.

| Fresh controlled driver | v7 correct orders | Selected correct orders | Gains | Lost valid orders | Changed model request sequences |
|---|---:|---:|---:|---:|---:|
| Full menu, direct question, sparse brief | 849 | 899 | 50 | 0 | 14 |
| Full menu, repeated explicit brief terms | 613 | 899 | 286 | 0 | 95 |
| Repeated terms and an optional packaging question first | 274 | 899 | 625 | 0 | 446 |
| Repeated terms and the right question already first | 613 | 899 | 286 | 0 | 95 |
| First page, no further reads | 553 | 493 | 31 | 91 | 52 |
| First page, follow the continuation advice | 553 | 899 | 346 | 0 | 173 |
| Conflicts only, proposed rows only | 0 | 0 | 0 | 0 | 0 |
| Conflicts only, buyer repeats original despite advice | 0 | 0 | 0 | 0 | 0 |

On the sparse full-menu control, [the 50 residuals](analysis/v8-plan/residual.csv) require E alone in 22 cases, T alone in 26 and both in two. The prior 24 empty-detail cases include the two that also tie. The 50 gains split across 8 specified, 12 question, 9 approval, 16 basket and 5 basket-question proposals. There are 31 plain and 19 observed wording gains. A driver choosing the last offered tie member also completed 449 affordable conflicts and refused all 90 impossible ones.

On the repeated-term driver, M alone moves 613 to 849. With the optional packaging question first, v7 produced 274 correct purchases. S, A, B, P, C, CN, E, T and ET separately leave 274. M reaches 510, ME 525, MT 527 and MET 543. Q alone reaches 613, MQ reaches 849, and METQ and the complete selection each reach 899. Q changed the delivered disclosure count from 4 to 360 in this deliberately constrained interview. Packaging happened to fit two tasks. The driver asks one question, uses a neutral scripted hearing response and does not continue the optional interview. This isolates one decision opportunity. Autonomous conversation quality remains unmeasured.

In the complete-menu sparse experiment, model calls rose from 692 to 720, messages from 706 to 720 and steps from 10,338 to 10,402. In the constrained interview, calls rose from 540 to 1,080, messages from 450 to 720 and steps from 9,507 to 10,402. This includes newly reached approval work. Individual decisions needed at most 19 steps, two contacts and 3,000 simulated microdollars. Across the 57 separate entrypoint scenarios, calls rose from 506 to 514 while contacts fell from 29 to 24 and steps fell from 163 to 151. Peak scripted cost was 11,000 microdollars. The local model price is artificial. Real latency, token costs, the choice to read another page and the willingness to revise a cart remain unknown.

## 6. Implementation order, acceptance and rollback

| Order | Work to implement | Acceptance and smallest rollback |
|---|---|---|
| 1 | S and its unchanged-refusal exception, then A and B. Implement P independently in the line price parser. | Keep six clean purchases and prevent all 14 contradictory payments. In the supplemental suite admit only the five clean forms. Require both price orders and malformed aliases to stop, with the matching duplicate and subtotal retained. Roll back the offending parser or acknowledgement branch alone and block the expanded checkout paths until the counterexamples are resolved. |
| 2 | Q in the existing interview selector. Keep the existing planner, answer parsing and checkout consent. | Reproduce all four earlier lamp histories, the named notebook question and separate approval. No new contact after silence, denied authority or reserve exhaustion. Restore only optional question selection on a regression. |
| 3 | C and N plus the evidence rules M, E and T in one guarded pre-edit path. M and E can be disabled separately. | Reproduce all 50 classifications, both tie choices, all 180 refusals per complete configuration and zero overpriced options on the selected panel. Preserve the 91 cases when further pages are read. If N costs too much, move the notice behind the price check and explicitly accept the 143 lost recoveries, pending a new decision. If the continuation test is unreliable, disable expanded advice together. Never retain widened advice with the page veto removed. |
| 4 | Run source, distribution and freeze checks before a separate release decision. | Preserve original assertions, one terminal attempt under ambiguity, shopper instructions, the 55-step and three-message fixture limits and the 48,855-microdollar hard cap. Reject new unauthorized actions, unexplained lost success or weaker payment checks. |

[Preservation evidence](analysis/v8-plan/preserved.json) covers the original 79 v7 stores, 46 boundary paths, four returns to a product, 23 additional stores and 20 direct choice controls. The 2,157 shared v7 decision records reproduce exactly. Older controls include the v6 decision matrix, 89 v6 stores, 24 additional v6 stores, 469 earlier records, 184 v5 stores, 39 other v5 controls and the public client. The archived expectations stay fixed.

The [in-memory comparison](analysis/v8-plan/comparison.json) measures 849,352 bytes, an increase of 6,667 with 50,648 bytes to the 900,000 boundary. Nine functions change or are added. All 1,124 are statically reachable under the existing audit. No added normalized function or paragraph matched the 455 distinct sources in the v7 comparison inventory. Repeat source checks, reachability, actual entrypoint coverage, the live originality audit, model eligibility, private tests and exact byte comparison on the eventual build. Do not copy experiment switches, fixtures or ids into the agent.

**Release remains on hold.** The decision does not change model routing, contact limits, reservation policy, standalone payment retries, general store profiling or the terminal classifier. The highest outstanding uncertainty is whether the real driver will read and reselect under tight limits. A late live quote, a stale reservation, contradictory shopper instructions, unsupported property language or an uncertain payment can still force a hold. Any later authorized evaluation must separate instruction violations, wrong minima, missed feasible purchases, refusals, timeouts and unresolved attempts. It must compare the exact frozen candidates on the same inputs and price the extra work.
