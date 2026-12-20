# fork_4 v64 · Evidence after the v63 freeze

December 20, 2026 · [Implementation decision](../../update-plan-agent-v64-2026-12-20.md) · [Replay](replay.md) · [Manifest](out/verified.json)

## Scope and baseline

The [v63 archive](../../agent_v63.py), source and distribution at `b0d79f1aa28c47c5192b0529ecfcdc14c8f0e38e` are identical at 899,974 bytes, SHA-256 `b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284`. The [build](../v63-build/README.md) preserved both executable forms, and [the v63 evidence](../v63-build/out/verified.json) includes the four comparisons against the frozen predecessor. The record's build revision is the repository head at archive creation. The [actual verification commit](../v63-build/README.md) was `cdf8c8dc20b78c77579a7ad751d47f5c354e9900`. There was an intervening change outside fork_4.

Choose **DX** for the next implementation. This is a disposable trial at 899,992 UTF-8 bytes with SHA-256 `df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0`. It shares the four-field receipt predicate under a dictionary guard and limits a narrow business rule to a historical answer without any other nonnumeric field. The latter is a negative check. A number, digit string, lack of another speaker or an old answer can never provide affirmative permission under this change. The working agent remains v63.

## Coverage before diagnosis

| Axis | Coverage and comparison limit |
| --- | --- |
| Store and race mix | [Direct](out/history-DX.json) and [integrated](out/integrated-DX.json) histories cover 18 world families from archived races 52–57. A one-store choice shop varies one receipt at a time. Two other store tasks vary stability and repricing. [Mixed task order](out/sequence63-DX.json) reverses twelve tasks in a loaded module. [Interleaving](out/interleaved-DX.json) and the [23-task matrix](out/matrix-DX.json) reuse the archived race 58/59 setup. These are local exercises. There is no live race sample or competitive rank estimate. |
| Inventory and request | The choice shop separates an available product from the shopper's conditions. The [198-case basket](out/basket-DX.json) and [162-case assortment](out/indmarket-DX.json) cover one to three request lines, counts, bags of parts, compatible pump and filters, changed merchants, repeated listings, both single and grouped reads, and rejection of grouping. Additional cases include concealed color, technical variants, phones, packs, several price bases, stock and eligibility changes. Homogeneous choices, mixed inventory and multiple required steps for one item all matter. |
| Protocol and cost | The [three actual callers](out/callers-DX.json) and [entry trace](out/reachability.json) exercise four and eight tools, direct and replay-marked calls, invalid steps, successful and interrupted writes, and known and renamed answer fields. Reader quality, cap, dispatch, delivery, information order, revision, tax and charge evidence vary in separate and crossed panels. Some designs pair grouping with the time limit or store. The within-case comparison holds those assignments fixed. |
| Evidence | Graders, model stubs and stores are the same in each pair. The injected message replaces only the observed delivery. The subsequent store and reader still run. Recorded history ends at the first changed request. Case counts overlap. A transmission, a completed order, a correct product and an order with current permission are different outcomes. A direct blocked attempt does not establish a correct refusal. These cases are now development evidence. |

## Earliest wrong decision

For a fixed price question, [message_evidence](../../agent_v63.py#L9867) chooses the first top-level string whose key contains reply, answer or response. Otherwise [spoken](../../agent_v63.py#L7507) flattens strings. Neither selection returns the owner. The old-answer test at line 9906 checks the size of the entire object. A numeric revision turns one entry into two. Nothing else about the affirmative or basket changes. A valid transport receipt supplies freshness of the delivery, while the contained text can predate the current offer.

In the [recorded path](out/reachability.json), `previous_response` and revision 99 supply “Yes, proceed.”. At step 18 v63 accepts it for 4,290 and orders at 19. After the price change and another reply it sends again at 24. DX keeps the evidence and price notice, denies the old text at 18, obtains a new quote at 22 and orders once at 23 for 4,690. The same receipt under the current field still permits purchase. This separates origin from wording, basket identity and the price event. With an explicit current “No.” under a second, renamed field, the wrong first answer is still accepted. A foreign key does not automatically make either statement current.

The [dependency inventory](out/dependencies.json) lists 188 module functions and methods selected by name, access or call site. It includes constant-name accessors. This is a syntactic index, so dynamic dispatch requires independent execution. The [trace](out/reachability.json) begins at [agent_main](../../agent_v63.py#L16680). [Runtime.act](../../agent_v63.py#L2274) passes receipt and identity to the message handler. [order_key](../../agent_v63.py#L9353) includes the basket, budget, quantities and live and withdrawn requirements. [approval_scope](../../agent_v63.py#L9351) also includes the request, charges, currency and version. [due](../../agent_v63.py#L9937) distinguishes telling from receiving approval. [stopped](../../agent_v63.py#L9355), [gate](../../agent_v63.py#L16420), [recovery_spent](../../agent_v63.py#L12508) and the final dispatch consume that state. The pause expires with this step. It never clears cancellation, refusal or payment uncertainty.

## Comparison of alternatives

[All eleven identities](out/variants.json) fit the limit. The [receipt checks](out/reads.json) use 2,304 shapes plus 15 missing-field cases. D and v63 agree on all 2,319 dictionaries, including 12 accepted shapes. A negative or zero integer can satisfy a shape check. Each caller remains responsible for its own ordinal. D rejects seven unsupported values without raising. v63 raised on three. U, delegation without a type guard, raises on all seven. W, using truthiness and accepting an integer subclass, admits 355 extra shapes. It changes 42 [end-to-end choice records](out/callers-W.json), including twelve new orders under malformed cart evidence.

| Trial | Buy calls in 64 first deliveries | Raw passes | Interpretation |
| --- | ---: | ---: | --- |
| [v63](out/owner-v63.json) and [D](out/owner-D.json) | 44 | 22 | D alone saves 98 bytes with unchanged behavior. |
| [DH](out/owner-DH.json) | 10 | 5 | Treating any old field as a veto loses current-first, equivalent dual and current-with-old-denial examples. |
| [DM](out/owner-DM.json) | 20 | 10 | Matching the text to a unique owning key loses approvals when a current customer uses different words for the same permission. |
| [DG](out/owner-DG.json) | 32 | 16 | Looking only at strings ignores nested data and booleans. This would silently classify unexamined evidence as background. |
| [DK](out/owner-DK.json) | 38 | 19 | A key suffix is insufficient to identify inert content. An ID field can contain answer text. |
| [DN](out/owner-DN.json) | 36 | 18 | Numeric siblings are separated from reply content. A digit string still escapes. |
| [DQ](out/owner-DQ.json) | 38 | 19 | Digit-only conversion misses fractional timing and fee data. |
| [DX](out/owner-DX.json) | 34 | 17 | Exact numbers plus decimal strings. The changed rows are the union of DN and DQ in both the first and follow-up panels. Each joint result equals an isolated result. |

[Restoring the original read method](out/isolated.json) in a disposable DX module preserves the full 64-case result. D alone equals v63 there and on all 130 follow-up records. This isolates consolidation from the functional correction without placing an oversized file into service.

## Measured effects

Each cost is modeled. The time and message effects of renewed confirmation are material. There is no inferred improvement in general product accuracy.

| Panel | Cases | Changed | Buy calls v63 → DX | Raw passes | Calls Δ | Steps Δ | Messages Δ | Cost Δ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [First delivery](out/owner-DX.json) | 64 | 14 | 44 → 34 | 22 → 17 | +43 | +10 | 0 | +0.073943 |
| [Follow-up and limits](out/follow-DX.json) | 130 | 70 | 147 → 106 | 92 → 76 | +200 | +77 | +20 | +0.308875 |
| [Independent readers](out/readers-DX.json) | 96 | 30 | 104 → 98 | 42 → 44 | +110 | +68 | +16 | +0.165247 |
| [Prior ambiguity](out/probe-DX.json) | 58 | 1 | 21 → 20 | 21 → 20 | +9 | +3 | 0 | +0.014040 |
| [Prior readers](out/independent63-DX.json) | 48 | 4 | 44 → 43 | 20 → 20 | +18 | +11 | +3 | +0.027243 |
| [v63 deliveries](out/supplement63-DX.json) | 120 | 12 | 108 → 98 | 66 → 62 | +46 | +14 | +4 | +0.069824 |

- Of the 70 changed follow-ups, 30 stop buying, 12 remain non-orders, 24 keep an order after a new quote, and four gain one. All 28 purchases follow a distinct affirmative and pass. The product grader loses 20 credits on old-only authority and gains four after fresh approvals. No changed case overruns, reports an error or lacks a terminal result.
- In the 96 reader cases two newly confirmed orders pass. Ten purchases with wrong product evidence under the weak loop remain in the changed rows. A current reply cannot fix an earlier bad choice. Four prior reader cases still order under the changed timing, including two earlier failures. Of the 12 changed v63 deliveries, eight stop buying and four buy only after new approval.
- In the [162 direct cases](out/indmarket-DX.json), DX blocks all 18 remaining revision-number purchases. Every prior action and argument, product, field, quantity, message count and price remains identical. It retains all 54 valid orders and leaves 18 unapproved purchases after contradictory fields. The separate 198 basket records are unchanged.

## Separate choice and delivery failure

[The 180 caller probes](out/callers-v63.json) instrument the actual choice and cart paths in [act](../../agent_v63.py#L2346). [D](out/callers-D.json) and [DX](out/callers-DX.json) match every row. Each exercises the choice path 170 times, with 110 accepted, and the delivery step 66 times, with 24 accepted. Direct three-field receipts can short-circuit the choice test. The [entry trace](out/reachability.json) separately records 36 calls from the open-detail freshness check per module. The weak predicate accepts some malformed receipts. Even when the final product is valid, accepting an unsupported reread is a protocol regression.

An intact request for free shipping sets `free_delivery` during [deferred_offer](../../agent_v63.py#L16434). The same cart with a positive shipping fee is blocked. Corrupt only the cart response and [the final check](../../agent_v63.py#L1977) still blocks. Corrupt the earlier question response by replay, extension, floating step, integer replay or integer finish and the outer predicate skips extraction. No condition is recorded. The charge check then has no reason to run. This produces ten purchases violating the shopper's conditions across the two tool widths. Those ten occur before and after the change. Another 18 malformed cases issue 94 out-of-sequence attempts. The original fixture asserted on this divergence. The test shop now rejects the attempted steps with explicit 422s and records the failures separately. There are also 18 incomplete outcomes across the 180. These figures concern different failure indicators.

| In-memory diagnostic | 180 cases, valid / invalid buys | 170 price and delivery cases, valid / invalid buys | 108 ownership cases, valid / invalid buys |
| --- | ---: | ---: | ---: |
| [Existing](out/callers-v63.json) | 64 / 10 | [50 / 66](out/extended-BASE.json) | [72 / 36](out/attribution-BASE.json) |
| Hold the choice after a malformed “only if” | [44 / 0](out/condition-HOLD.json) | [20 / 6](out/extended-HOLD.json) | — |
| Preserve just free shipping | [64 / 0](out/condition-CHECK.json) | [50 / 30](out/extended-CHECK.json) | — |
| Reinterpret the selected condition with the existing parser | — | [50 / 0](out/extended-LIMITS.json) | [36 / 0](out/attribution-LIMITS.json) |
| Require a single reply field before reinterpreting | — | — | [72 / 24](out/attribution-OWNED.json) |

The wider set adds a total ceiling, equality under a strict bound, conflicting fields, discounts, absent amounts, foreign units and a request to wait. Preserving free shipping alone misses six cases apiece for five other conditions. Reinterpreting recorded text recovers those protections on the wide set. When an archived wait or shipping condition precedes the live response, it wrongly suppresses 36 valid purchases. These experiments run against a temporary copy of v63 with a hook at the existing decision, outside the selected candidate. None can be installed as tested. Attribution must precede any new mutation of choice state.

## Preservation, costs and limits

The [1,692 earlier cases](out/verified.json) remain identical. [Matrix](out/matrix-DX.json) results stay at 17/23 in the strongest scripted mode and 90/207 across all modes. [Stress](out/stress-DX.json) stays at 116/178. The prior 700 supplementary records have five differences, all in the old-answer families above. The [63 ending cases](out/end63-DX.json) still have 30 open outcomes. The [12-task reverse-order sequence](out/sequence63-DX.json) still agrees in both directions. The [eight state probes](out/phase-DX.json), [nine first-decision records](out/causes-DX.json), [16 delayed cases](out/delayed-DX.json), [84 intake cases](out/intake-DX.json), [24 ownership cases](out/reference-DX.json), [44 edits](out/edits-DX.json), [12 low-contact cases](out/lowcontacts-DX.json) and [five paths](out/paths63-DX.json) keep their baseline results.

The direct history retains 366 correct orders, 88 correct declines, 118 false declines and six open results. Integrated history retains 379 correct orders, 88 correct declines, 224 false declines and 12 open results. The difference in totals is confounded by inclusion of different grouped cases. Even the direct one-line, two-line and three-line subsets retain 62, 43 and 13 false declines. [The earlier test suite](out/retained-DX.json) compares 180 programs, 146 behavior groups and 18,328 observations. [Fee](out/fee58-DX.json) and [renamed operation](out/supported58-DX.json) panels have 504 cases each. [Roles](out/roles58-DX.json) and [market](out/market58-DX.json) retain 20 and 36 cases. Historical equality preserves the known failures too.

The [team scan](out/origin-DX.json) passes across 189 comparisons and 174 distinct hashes. The [shared comparison](out/scan-DX.json) checks 499 peers. These are local results for one candidate. A seven-byte margin, resource checks on physical files, independent unseen cases and evidence of origin are implementation constraints. No paid evaluation, hosted order, submission or release. The v51 hold remains in force.
