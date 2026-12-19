# fork_5 after v30 · v31 decision · 19 December 2026

**Decision.** Select `DOGVK` for the next implementation. Keep the v30 working file, distribution and version copy unchanged. D and O distinguish an explicitly optional charge from the price of reading. G and K check the price of a requested continuation before sending it. V shares one bounded free-search interpretation across seven checks. Defer the wider restart, early cart veto and zero-price search changes. Their losses appear only when the hidden catalogue or the availability of the next page changes.

[Release](analysis/v30/README.md) · [Control](agent_v30.json) · [Study and reproduction](analysis/v31-plan/README.md) · [Coverage by case](analysis/v31-plan/coverage.csv) · [Residuals by panel](analysis/v31-plan/residuals.csv) · [Decision record](analysis/v31-plan/summary.json)

## Scope and evidence before diagnosis

Freeze `fb60f8c021a7d8637899c3ce449f47aa4a761047` preserves 899,747 bytes with SHA-256 `9afd7158d8992c20fb9eb52e540f8e506af8c7ee184cf6fe5d5e359c5ae683f3`. The physical build records repository HEAD `59d81c29e52c3d0564c58d755a0b85843d00c1ba`. An unrelated line advanced after validation commit `c877fd49ceabf2a62eb4c7c1c5d0193980fdc091`. All recorded fork_5 build files match. The [release verifier](analysis/v30/verify.py) reproduces 154 groups per file. The private suite passed 144 tests. The original strict history still has seven matches and three deviations, `earlier`, `edges` and `panel`.

| Axis | Coverage and limits |
| --- | --- |
| Qualifying and main race | [Jasmine v14](../../notes/submissions/fork5-v14-ridge-hot1-2026-12-18/README.md) qualified at 52/60. In [race 58](update-plan-agent-v19-after-race58-Codex-2026-12-19.md) the main result was 0/180, with no published terminal action. Two worlds had no published action in 120 attempts. Electronics had 34 nonempty carts. Missing public events cannot identify the failed method. The [historical v10 simulation](README.md#v10-paid-simulation--2026-12-18) motivated checking unpaid carts. Neither result estimates v30 or v31 performance. |
| Single and mixed runs | [21 worlds and 1,260 histories](analysis/v20-plan/worlds20.json) inform the [protocol](analysis/v31-plan/protocol.md). Each full arm compares 16 isolated episodes with 73 grouped, reversed, interleaved or uneven episodes on a [reused module](analysis/v31-plan/data/DOGVK/order31.json.xz). The simulated clock is fixed. No live concurrency, validator spend, provider latency, paid evaluation or submission is inferred. |
| What the store offers | The [new opening stores](analysis/v31-plan/stores31.py) use lanterns and sleeping mats, shower heads and towel rails. One-line markets contain one category. Paired markets alternate two categories. The billing cases retain sketchbooks and markers, tripods and lenses. Older panels cross mixed inventory with a single request, changes of fields, variants, attributes, unknown categories, shared stock, linked parts, packs, units, alternative offers and unresolved mutations. |
| What the shopper wants | One or two unit lines, a cheapest order, an approval for the final amount, refusal, cancellation, an explicit fee approval or a ban on paid pages. Vary remaining actions one at a time across nine levels. Previous cases retain larger quantities, revisions, questions, multiple objectives and conditional duties. A simple item can require a complex procedure. |
| What the agent can observe | Compare equal first observations with more or less expensive hidden stock. Change cursor presence, order, count, actual row, freshness, explicit and undisclosed fee, decimal notation, delay and optional service. In the signal study margin and family are coupled. The span study varies both families at every margin. In billing, product pair and display direction move together. No causal inference about brand, display order or category rests on those coupled changes. |
| Comparison | 78 outcome panels contain 10,206 paired rows, including 928 new and 9,278 previous rows. [Isolated and combined actions](analysis/v31-plan/arms.csv) and [additional contrasts](analysis/v31-plan/contrast.csv) overlap. A store-side oracle checks actual products, quantities, buyer reply and debit. Each model driver follows its own history from the first different request. Effects are conditional on that scripted behavior. |

## Baseline and selected trial

The [v30 release on its design cases](analysis/v30-plan/decisions.csv) recovered 232 orders and avoided 112 unauthorized simulated debits. On the [new cases](analysis/v31-plan/decisions.csv), unseen cost descriptions expose a further 24 debits. The same defect can be hidden when the model never asks for the additional page.

| Panel | Rows | Correct orders | Wrong orders | Unauthorized debits | Justified holds | Missed | Model requests | Store actions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Action margins | 288 | 88 → 88 | 36 → 36 | 0 | 72 | 92 → 92 | 3,518 → 3,518 | 1,644 → 1,644 |
| Continuation evidence | 384 | 128 → 128 | 96 → 96 | 0 | 68 | 92 → 92 | 3,338 → 3,338 | 1,906 → 1,906 |
| Authorized page with separate terms | 128 | 32 → 80 | 0 | 0 | 0 | 96 → 48 | 4,100 → 2,852 | 496 → 664 |
| Prohibited paid page | 128 | 8 → 32 | 56 → 44 | 24 → 0 | 0 | 40 → 52 | 2,844 → 2,436 | 790 → 790 |
| All four | 928 | 256 → 328 | 188 → 176 | 24 → 0 | 140 | 320 → 284 | 13,800 → 12,144 | 4,836 → 5,004 |

The trial keeps every previous correct order and hold. It rescues 60 misses and 12 wrong orders. The 24 avoided charges become misses. A decline can still be the safest achievable action. Both one-line and two-line slices go from 128 to 164 correct, from 94 to 88 wrong, and from 12 to zero unauthorized debits. They still have 102 inaccurate contacts each.

Store actions increase by 168 while model requests decrease by 1,656. Cases with at least 40 model requests fall from 154 to 94. Buyer contacts stay at 448. Unpaid carts fall from 328 to 316. Total simulated page charges rise from 68.8 to 80 GBP because 48 newly completed orders have one authorized 1 GBP read. The trial removes 36.8 GBP of unauthorized debits. Never optimize the charge count without the authority, amount and outcome.

The [previous 896](analysis/v31-plan/previous.csv), [752](analysis/v31-plan/middle.csv) and [608](analysis/v31-plan/earlier.csv) retain 356, 400 and 352 correct orders respectively, with 32, 100 and 24 wrong. Check these rows separately. They do not form a population sample. The [static graph](analysis/v31-plan/dependencies.json.xz) covers 1,133 functions and 528 fields. The [57-function index](analysis/v31-plan/related.csv) and [six changed methods](analysis/v31-plan/methods.csv) identify each caller, outgoing edge and state access. [Observed calls](analysis/v31-plan/data/DOGVK/paths31.json.xz) and [64 instrumented episodes](analysis/v31-plan/evidence.json.xz) separate possible calls from actual decisions.

Deduplicating the paired observations, requests, actions and inventory leaves 744 combinations. Correct orders rise from 202 to 274, wrong orders fall from 142 to 130, and 24 charges disappear. Duplicate histories therefore do not explain the recovered purchases. The stores still share construction and scripted responses.

## Changes supported for the next release

All operations and wider alternatives are [executable transformations](analysis/v31-plan/variants31.py). The [22,690 alternative rows](analysis/v31-plan/arms.csv) include isolated and combined decisions. The [3,232 additional comparison rows](analysis/v31-plan/contrast.csv) cover a separate 256-case cost study and 336-case zero-price study. The same store can occur in multiple comparisons.

### D and O together · keep unrelated services out of the read quote

**First divergence.** In `quote31/wrapping/0/1/one` the tool says gift wrapping alone costs 0.25 GBP. The final statement prices the additional page at 1 GBP. The shopper explicitly approves that read. [note_seen](agent_v30.py#L2285) sets an outstanding token. [act](agent_v30.py#L2170) correctly blocks the first insertion. When the model then requests the page, the earlier fee match should ignore the wrapping clause. Its exception stops at any period, including the decimal point. The page request is blocked and the order goes unfinished. With an integer fee, the otherwise equivalent operation succeeds. The model did propose the needed call.

1. D lets the exception consume one decimal point between digits while keeping the sentence boundary. Retain the explicit exclusive scope, bounded modifier count, names of supported services and the separate final quote. Test prefix amount, reversed amount, a colon, `of`, the smallest positive amounts and another actual read fee on either side. D gains 40 orders in 128 cases.
2. O adds engraving to the already exclusive service scope. Alone it recovers zero in this panel because the amount is still fractional. DO recovers eight more. The combined result is 80 correct and 48 misses. Each new purchase has the expected articles, exactly one approved debit, the continuation before the first actual mutation and one ending.
3. Reject `d`, which scans across sentence boundaries. A real per-page fee followed by a separate optional service is then ignored. This creates eight charges on the main quote panel and 16 on the separate panel. Roll back O alone on an engraving error. Revert D and retest O if decimal support skips a true additional charge, combines separate sentences or changes a previous authorized read.

### G and K together · block a charge at dispatch

A second failure has a different first decision. In `charge31/service/0/1/one` the shopper forbids paid pages. An additional read costs 2 GBP. There is no recognized final quote. The model asks for the continuation after inserting the first item. The old check recognizes a narrower set of cost descriptions and the store charges 2 GBP before a later refusal. [dispatch_issue](agent_v30.py#L2133) and a final cart review cannot refund it.

* G extends the unsupported-quote branch of [act](agent_v30.py#L2170). Require a real search continuation and the existing string argument. Recognize singular and plural additional, extra or further page costs and explicit positive access, processing, handling, service or lookup charges. Include the tested decimal, colon, `of`, `per` and `for each/every` forms. Preserve exact zero, existing positive observations, amount and currency, an approved final quote, the total cap and the one-debit restriction. Keep the token outstanding when the call is refused. G prevents all 24 main unauthorized debits. All become misses. A blanket fee-word test `g` loses 16 legal orders on the older billing panel.
* On the [256 additional tests](analysis/v31-plan/cross31.py), G prevents 32 of 36 charges. Four state a positive service charge per lookup followed by a free-page claim. A fee name containing “lookup” and an event billed per lookup are distinct. K adds lookup to the charged event at the end of the expression. K alone prevents four. GK prevents all 36. A later free-page sentence supplies no authority for a separate positive charge. Remove K separately on a misclassified lookup. Roll back G if any existing approved read or justified hold is lost.
* Do not implement the earlier blanket mark at [note_seen](agent_v30.py#L2285). T marks at observation and C combines it with the dispatch gate. It can stop a premature first insertion and reduce requests. The first combined trial `DOCV` also converts 36 wrong orders to misses on the main prohibition panel. In the separate higher-price twins it loses 22 correct purchases when no paid call would have been made. The selected guard acts on a requested read. This leaves an explicit gap when the model never asks for a page. An item purchased from incomplete results may still be wrong.

### V separately · use the same free-search evidence from menu to last page

In `charge31/fee/1/1/one` an unrelated wrapping fee precedes an explicit free-page statement. The old full-string match fails. Even a free read can occur too late, after insertion. A rising first sample also passes [price_sorted](agent_v30.py#L3719) without proving that later rows cost more.

* Replace seven copies of the old full-match expression with one shared definition. Permit one preceding clause about the minimum item price, an explicit absence of a supported service fee or an enumerated charge exclusively for a separate service. Require the exact supported free-page assertion. A positive read charge, missing tariff, unexplained extra text or conflicting observed fee cannot derive authority from this rule.
* [tools_kept](agent_v30.py#L15267) and [carry_out](agent_v30.py#L15807) use the same evidence to admit a bounded opening. [read_shape](agent_v30.py#L3869) uses it twice for a small sample and a compatible fallback when the model has no schema. [pick_pages](agent_v30.py#L5020) uses it twice to check apparent ordering and the remaining action reserve. [note_seen](agent_v30.py#L2285) uses it to distinguish a free continuation from an outstanding paid obligation. Keep schema, count, sort, freshness, SKU, approval and timing checks unchanged.
* F recognizes the first two prefix classes and gains 16 orders. V covers all three and gains 24, split between 12 misses and 12 wrong choices. The wide suffix-only trial `f` gains more on simple rows but increases unauthorized debits from 36 to 48 in the cross-check. Six previously correct purchases incur an unauthorized debit. Revert V across all seven sites together if costs, declared roles or eligible rows diverge. Preserve the independent G and K safeguards.
* Reject Z, the extension from “0.00” to all free-search behavior. It fixes two wrong choices on the primary signal panel. With the same zero quote across [336 additional continuations](analysis/v31-plan/zero31.py) it also loses 14 correct purchases. A zero quote may authorize a read while the underlying result set still needs validation. Keep v30's narrow zero-payment behavior.

| Independent cost contrast, 256 rows | Correct | Wrong | Charged | Missed | Requests |
| --- | ---: | ---: | ---: | ---: | ---: |
| v30 | 72 | 44 | 36 | 104 | 5,700 |
| DOCV, early mark | 98 | 10 | 4 | 144 | 3,412 |
| DOGV, dispatch only | 120 | 32 | 4 | 100 | 5,128 |
| DOGVK, include billed lookup | 120 | 32 | 0 | 104 | 5,190 |

The last four debits become missed opportunities. The final variant preserves every original success, even though its request count is higher than that of the early veto. These results cover specific English contracts. Multi-currency waivers, several simultaneous charges, inclusive totals, a changing tariff and an unknown first-call fee require separate evidence.

## Remaining problems and next experiments

Priority follows the risk of losing a whole episode or committing an undesired transaction. Frequencies below describe deliberately varied panels. They are unsuitable for weighting live worlds. The first two chains have direct causal contrasts in this study. For the other chains the reproduced observations constrain independent proposals. They do not prove that one function explains every outcome.

### 1. Treat discovery, the first edit and the first approval as one decision

**The first wrong decision precedes the question.** In `span31/yes/5/0/pair` seven actions suffice for two unit lines. The agent repeats an interrupted opening, gets the remaining products, inserts two items, requests approval for 7 GBP and pays. With the same store and eight actions (`yes/6/0/pair`) it inserts the visible pair and requests approval for 18 GBP. The visible sum is correct. The required cheapest basket is 7 GBP. The buyer's consent to the displayed basket does not waive that requirement.

* Let `n` denote the number of requested unit lines. [carry_out](agent_v30.py#L15807) admits an initial free query only through `n+7` on its protected path. It sets `near` above `n+5`. The short branch marks `None` in `page_gap` before the call. With a procedure at `n+6` or `n+7` the repeated opening is excluded, and the longer branch generally retains protection only for a price-sort response. [paging](agent_v30.py#L3923) cannot invent a missing cursor. [reconsider_edit](agent_v30.py#L15638) is specialized to field terms, so a plain cheapest request can pass. Neither [order_signature](agent_v30.py#L11436) nor a passed approval proves coverage of unseen products.
* Without a procedure, the opening works in the span study through `n+7`. At `n+8` and `n+9` it loses four of eight orders per margin. At `n+10` through `n+12` it can discover the lower price after the first edit. [cheaper_read](agent_v30.py#L12251) and [dispatch_issue](agent_v30.py#L2133) can then prevent the wrong purchase, while the unrepaired cart leads to four misses per margin. More time alone is insufficient.
* Across the two opening panels, 276 purchases lack a complete comparison before insertion. Of these, 132 are wrong and 144 match by outcome. The latter include late reads and expensive hidden alternatives. Of 448 contacts, 204 quote a different amount from the full-inventory optimum. Some customers refuse, so these counts overlap. A missed hold in the study means the refusal or cancellation lacked a correct preceding quote. It does not imply a purchase after refusal.

| Disposable change | Recoverable 288 | Adverse 384 | Decision |
| --- | --- | --- | --- |
| L removes the upper limit | 20 new correct orders | Eight wrong become correct, 12 correct become misses | Reject |
| P permits repeated openings during the later approval path | Eight wrong become correct and 16 misses become holds | 14 correct and 14 holds lost | Reject. The earlier 48 controls also lose four orders and eight holds |
| LP combines them | 36 wrong and 12 misses become correct, 56 misses become holds, no inaccurate contact remains | 40 correct and 28 holds lost, despite 24 wrong becoming correct | Reject |

The adverse losses include changed counts, price changes, duplicate identifiers, errors, incomplete pages, changed sort and stale stock. A fresh query can reveal inconsistency and rightfully stop a previously lucky order. The test still counts each lost success. No proposal here suppresses the newer evidence to regain the old result.

**Next design, tested together before adoption.**

1. [judge_store](agent_v30.py#L4497), [tally_order](agent_v30.py#L4465) and [paging](agent_v30.py#L3923) should retain the tool, normalized filters, order contract, observed revision, unique current items, cursor transitions and consistency of counts. Separate complete, temporarily interrupted and contradictory searches. A changed filter or stock revision needs its own record. Prefer a supported bounded recovery that can distinguish the winner. Never infer the next cursor from an ID or a rising sample.
2. Before cart mutation, calculate read, edit, optional removal, mandatory review and final actions from this basket. Keep the [tail](agent_v30.py#L1777) counted once. When the contract provides a read-only refresh, test a new internally consistent snapshot after a disputed query. Recompute the basket and price on that snapshot. Stop claiming a global cheapest choice when no admissible evidence can settle it.
3. Before [approval_due](agent_v30.py#L11457) leads to a message, match the quote to the chosen alternatives and current payable amount. Extend the existing signature with the comparison revision and charge evidence. Revalidate after a response. Reopen approval only if a material change requires it and another contact remains. Preserve cancellations and never carry consent across a replacement.
4. Retest both locations of the winner, a third page, changing filters, rotating stock, repeated tokens, interleaved categories, two linked lines and a single permitted message. Reject a lost correct order or hold, new unsupported purchase, newly wrong quote, overrun or unacknowledged second mutation. Roll back the scheduling, snapshot and signature changes separately, then repeat their joint test.

### 2. Separate exhausted budgets, unobserved charges and stalled requests

The selected proposal leaves 44 wrong choices on the prohibition panel. In `charge31/lookup/0/9/pair` the model postpones the page request until after the visible basket is submitted. The cost check never sees a cursor. In `service/0/1/one` the request is actually blocked but the cart is already touched. [turn_open](agent_v30.py#L16077) excludes such carts from its short exit. The episode still takes 41 scripted requests. Terminating on the first veto also lost every earlier delayed success in the [v30 study](analysis/v30-plan/stress30.py).

* Keep an independent read ledger keyed by tool, query, token, observed price, component, currency, payer, buyer instruction and revision. Reconcile a changed charge before dispatch. Test per item, call, page, order, optional add-on, waiver, refund and a change after review. An unexplained fee cannot become free through model confidence. In the older total study all four charges are in the hidden condition. The [driver](analysis/v24-plan/cases24.py) gives no price at the decision point. A real contract or a separate read is needed to distinguish it.
* Check the actual difference between a blocked read, a pending write and a repeated request that can make no progress. Fingerprint the last operation, relevant evidence and legal alternatives. Reset on a new cursor, price, buyer answer, cart change or available route. Test identical refusals against late legal reads at delays of 1, 3, 6, 9, 12 and 18. Keep the 48 previously successful delayed reads. Never retry a write with an unknown outcome.
* Run metering and loop termination independently. The [remaining cost panels](analysis/v31-plan/residuals.csv) contain nine charged and nine hidden in 171 cost cases, 18 charged and 12 hidden in 660 terms cases, and 36 wrong in 120 surcharge cases. Their tools and assessment units differ. Revert any rule that converts an unknown price into permission, displaces approval or stops a known legal recovery.

### 3. Product identity, requirement ownership and revisions

The [discovery ledger](analysis/v31-plan/discovery.csv) has 574 exact sets across 672 histories with 98 omissions. In 576 evolving observations, 472 group exactly and 104 lose coverage. A field switch loses 40 of 48, whereas stable aliases retain all 48. Brand enumeration and reversed brands each lose 20. Inventory retains 32 wrong, 32 missed and 64 unresolved of 224. Mixed inventory retains four wrong and four unverified of 48. The [answer ledger](analysis/v31-plan/answers.csv) retains 1,123 correct, five wrong and 170 missed of 1,298.

[probe_shelf](agent_v30.py#L5458), [item_number](agent_v30.py#L3685), [judge_rows](agent_v30.py#L5959) and [need_evidence](agent_v30.py#L4388) can narrow the candidate set before price ranking. Compare stable and changing category fields while preserving the original observations. Keep per-category confidence, alternate owners and a mixed or unknown state. Revise when an independent record disagrees. Vendor, ID, currency and common metadata cannot establish category or buyer intent. Require retention of every previously validated item on reversed, sparse, alias and shared-brand inventories.

Test that change independently of [read_request](agent_v30.py#L2667), [ask_next](agent_v30.py#L8155), [read_budget](agent_v30.py#L2525) and [revise_total](agent_v30.py#L8512). For each clause retain the original words, owner, quantity basis, exception, timing and latest correction. Use the model for meaning and ambiguity. Use code for unit compatibility, explicit amounts, exclusions and available contacts. Ask only a discriminating question with enough remaining budget for the required approval. Preserve earlier literal currency repairs. Reject any revived superseded budget, enlarged cap or inferred unit conversion.

### 4. Replacement, shared stock and timing

Among 136 replacement cases, 32 succeed, 94 hold, eight miss and two remain pending. The eight misses split evenly between alternative, approval, large and rich records. The 480 deadline cases retain 48 wrong and 104 missed. Late price and stock changes each account for 16 wrong. Under 504 lock cases 12 wrong follow price changes and 12 follow stock changes, with another nine misses and six pending. A fixture name alone cannot identify the precise first faulty instruction.

Join [note_offer_change](agent_v30.py#L13586), [replacements](agent_v30.py#L13629), [take_fit](agent_v30.py#L13656), [link_plan](agent_v30.py#L14011) and [basket_cost](agent_v30.py#L13693) in a whole-basket feasibility experiment. Maintain exact SKU, variant, required quantity, shared units, package minimum, discount, companion, evidence age, permitted substitutes and total currency. Check requested demand against remaining stock after allocation. [cart_writes](agent_v30.py#L13842) should verify each actual change before using the next plan. Invalidate affected prices, selection and approval when stock changes. Do not equate an accepted insertion with a reservation. Recheck before payment.

Test one unit shared across two lines, an unavailable companion, a partial insert, a lost discount and stockout after approval. Keep the scheduling change independent of allocation until both preserve the earlier holds. Revert allocation on an incorrect pack or a lost condition. Revert the timing change if the review, final action or confirmed removal no longer fits.

### 5. Reviewer disagreement and uncertain settlement need separate tests

The [120 reviewer trials](analysis/v25-plan/judges25.py) retain 52 correct, 18 wrong and 50 misses. Six wrong each involve a cheap but unsuitable finish, missing ownership evidence or a hidden surcharge. In `cheap/approve/0` a brushed finish is required, the later matte product is cheaper and the scripted reviewer approves. The positive branch in [check_cart](agent_v30.py#L13441) records a verdict and returns no objection. The order passes two dispatch checks. The [historical first votes](update-plan-agent-v25-Codex-2026-12-19.md) were correct for the model on 39 of 46 deduplicated labeled baskets. Only code was correct on five. Both were wrong on two. Different agent versions and selected baskets preclude a universal winner.

| Decision | Model contribution | Evidence with authority when they conflict |
| --- | --- | --- |
| Meaning and exceptions | Propose clause boundaries, synonyms and who or what a property describes. | The original brief and latest applicable answer govern. Retain the actual text and unresolved alternatives. |
| Search and price | Suggest a compatible query and explain unfamiliar terms. | Code validates schema, observations, revision, charge event, currency, buyer authority and remaining actions. A visible low price cannot prove the hidden minimum. |
| Offers and cart | Compare semantic fit across bundles and substitutes. | Current SKU facts, available quantity, allocation, acknowledged cart and payable price determine feasibility. A proposed edit cannot update the cart by itself. |
| Review | Identify the disputed property and cite the relevant record. | Evaluate [judged_check](agent_v30.py#L13495), [code_checks](agent_v30.py#L13506) and [judged_hold](agent_v30.py#L15168) against the same [check key](agent_v30.py#L13336). Preserve [field_issue](agent_v30.py#L11247) and [basket_issue](agent_v30.py#L11265). Clear a specific objection only with contradictory current evidence. |
| Payment | Interpret descriptive feedback and possible causes. | [refresh_before_pay](agent_v30.py#L2092) checks the preceding state. [place_order](agent_v30.py#L13864), [purchase_refused](agent_v30.py#L1995) and an authoritative receipt establish what happened after dispatch. No model vote settles an unknown write. |

Vary the reviewer response while holding the cart fixed. Then change only the disputed property or price. Reject an override that buys the wrong finish, claims a discount from an unsupported subtotal or blocks a verified good order. A conflict involving information never shown to either decision maker requires a separate status or evidence source.

The four wrong orders among 48 receipt cases all involve [hidden mutation](analysis/v23-plan/replace23.py#L235). The response shows only the new item at 4 EUR while the simulated remote cart has both items at 16 EUR under a 6 EUR cap. The remote state is not reconstructible from that reply alone. Another 11 combined endings and 16 pressure outcomes remain pending. A settlement experiment must distinguish rejection before acceptance, acknowledgement loss, duplicate confirmation and a stale receipt. Use only a supported affordable read tied to the exact transaction. Otherwise preserve pending status. Reject a second dispatch, fabricated receipt or inference that a failed read cancelled a purchase.

## Implementation order and release gates

1. Pin all v30 files and the decision inputs at the plan commit. Start from the [checked layout](analysis/v31-plan/core31.py), saving 409 bytes while preserving the parsed tree and 2,012 compiled units. Keep full descriptive names and all functional text. Layout is outside the functional gains.
2. Apply [the five operations](analysis/v31-plan/variants31.py) in the following order. Require the exact intermediate digests in [summary.json](analysis/v31-plan/summary.json).

| Stage | Bytes | Required behavior |
| --- | ---: | --- |
| Layout | 899,338 | Original behavior and compiled structure |
| D | 899,357 | A decimal in a separate service stays in its own sentence |
| DO | 899,367 | Explicit engraving scope is independent of page cost |
| DOG | 899,579 | Unsupported positive page and read prices stop at dispatch |
| DOGV | 899,233 | The seven free-search checks share their bounded interpretation |
| DOGVK | 899,240 | A positively priced lookup remains protected even under a conflicting free-page claim |

3. Require strict UTF-8 below 900,000 bytes first. The selected trial permits 759 more bytes. Its SHA-256 is `68f9d7c612bb16cd9e57044f6652cf378eccd015b4bb2b648915608ca035c161`. The [in-memory comparison](analysis/v31-plan/data/DOGVK/compare.json.xz) finds no new matches against 503 pinned peers. All 1,133 functions remain reachable and all six changed methods execute. Repeat the shared and independent checks with current inputs, confirm the official model list, preserve the inherited low reasoning effort and hard spend ceiling of 0.048855. The measured simulated peak here is 0.041.
4. Replay source and distribution independently. Each must match all 160 main groups including 154 inherited, the four panels, reuse and paths, plus 32 instrumented episodes, 256 fee contrasts and 336 zero-price cases. Keep the original strict failures visible. Only the two prior path records `paths29` and `paths30` differ after normalizing inherited groups and excluding comparison and history identity. The other 76 outcome panels preserve both their actions and requests. Retain every previous successful charge, acknowledged hold, adequate item, buyer duty and pending state.
5. Reject any new unauthorized debit, missed approval, misleading contact, lost success, unproven purchase, overrun or uncertain write replay. Check the per-case result first, then the totals. Revert the smallest operation at fault and replay its interactions before another full comparison. No v31 release, paid evaluation or submission is authorized by this decision.
