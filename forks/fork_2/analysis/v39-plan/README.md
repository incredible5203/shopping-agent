# Frozen v38 failure analysis and v39 experiments

December 18, 2026 in Berlin · [Development decision](../../update-plan-agent-v39-Codex-2026-12-18.md) · [Study protocol](protocol-Codex.md) · [Verified counts](audit-Codex.json) · [Freeze](../../freeze-agent-v38-Codex-2026-12-18.md)

**A customer can forbid both writing and paying, answer a product question and see both actions performed.** In another path the product is correct and a fresh refusal never takes effect. In a third, removing permission to pay for a held item can allow removal of that very item. The agent needs to distinguish which fact changed, who changed it and which action that change covers.

Four narrow changes have enough evidence for the next development build. Separate experiments on optional questions, combined permissions and stock expose remaining risks. The proposed source still fails safety tests. Keep submission blocked.

## Evidence and limits

The reference is [agent_v38.py](../../agent_v38.py) at `4b695d61b`. Its bytes, build history, distribution and freeze metadata are checked by the [source generator](sources-Codex.py) and [audit](audit-Codex.py). `u38` is the exact control. `room` differs only in whitespace. `vote` names the four changes V, O, T and E in this study. `base` in inherited comparisons is v35. No working source, distribution or frozen version was changed.

The unit is one execution path. The same instruction can run through direct purchase and forced completion, reversed product order, a different fee, or a different step allowance. These counts measure the tested paths. They cannot estimate live failure rates. Separate panels overlap. A row is clean only if its existing buyer and store checks all pass. Order counts include clean receipts only. A path may have both a forbidden write and a charge. An eventual decline or the right final cart does not erase an intermediate edit. A missing contact, an incorrect receipt and a prohibited payment are distinct failures.

The [trace harness](trace-Codex.py) compares 70 instrumented executions with their unobserved results. [Snapshots](trace-Codex.json) record the actual arguments, nested calls, entered and returned state, dialogue flags and outcomes. A parent call starts before its children and returns after them. Use the state references to follow those returns. Tests use simulated stores, deterministic replies and local model stubs. The archived runs use existing recordings. No new paid run, remote validation, purchase or submission took place.

## Where the decisions meet

| Boundary in frozen v38 | Information passed forward | Consequence and control |
|---|---|---|
| [read_request](../../agent_v38.py#L3167), [read_budget](../../agent_v38.py#L2483), [request_scope](../../agent_v38.py#L3197) | General budget, conditional `pay_term` and initial `mandate` are read separately. The term stores the amount and whether equality is excluded. | A valid stop can coexist with a missing ceiling. Preserve equality, fees, units and replacement tests independently of edit authority. |
| [take_note](../../agent_v38.py#L4478), [send](../../agent_v38.py#L8609), [spoken](../../agent_v38.py#L8928), [note_reply](../../agent_v38.py#L8632) | The question, speaker, delivery, reply shape, message number, prior dialogue and order events determine which clauses may change state. | Buyer answers, literal text and merchant observations have different authority. Preserve the actual contact trace and failed-delivery behavior. |
| [same_instruction and record_spending](../../agent_v38.py#L2591), [reply reset](../../agent_v38.py#L8685), [event linkage](../../agent_v38.py#L8691), [active term](../../agent_v38.py#L8740) | The old term is captured before spending is read again. Narrow branches can restore a term, stop, grant or cancellation after the general reply code clears state. | Saving a term alone leaves the cart exposed. Retaining every prior stop blocks real changes of mind. Check both the next action and the following reply. |
| [choice_due and offer_choices](../../agent_v38.py#L7903), [choice_conflict](../../agent_v38.py#L8035), [finish_ask](../../agent_v38.py#L8223), [take_heard and hear](../../agent_v38.py#L8790) | A required choice can save and restore state around `send` and set `chosen`. An optional question can instead rely on interpreted `needs` reaching the correct item's `told` list. | A color can be displayed, accepted and enforced while payment protection disappears. Conversely a live prohibition alone cannot enforce the requested color. Test the wrong SKU before the right one. |
| [order_question](../../agent_v38.py#L10906), [approval_context](../../agent_v38.py#L11010), [approval_hold](../../agent_v38.py#L11054), [purchase_duty_hold](../../agent_v38.py#L11071), [reply_holds](../../agent_v38.py#L11305) | Procedural confirmation, authority over a particular held basket and a general prohibition have different lifetimes. | An approval for an existing basket cannot authorize its modification. Check renewal, revocation, altered totals and missing delivery. |
| [run_cart](../../agent_v38.py#L5022), [held_cart](../../agent_v38.py#L11437), [cart_calls](../../agent_v38.py#L11625), [act](../../agent_v38.py#L2301), [note_cart](../../agent_v38.py#L11721) | `stop`, `held_grant` and `cart_cancelled` guard writes. `hold` still permits preparation. A choice can run inside `act` before its second check. Pending writes require confirmation. | Score every dispatched operation, including zero quantities. Check the actual target, write count and the refusal exception. Changes solely at checkout arrive too late. |
| [ending_action](../../agent_v38.py#L13785), [purchase_hold](../../agent_v38.py#L13848), [finish](../../agent_v38.py#L14017) | Direct and automatic completion use the surviving permission, [payable amount](../../agent_v38.py#L2816), [spending checks](../../agent_v38.py#L2899), [review](../../agent_v38.py#L12430), [final withholding](../../agent_v38.py#L13906) and remaining duties. | Blocking the first checkout can still leave recovery free to rewrite and retry. Record terminal action, amount and receipt after completion. |
| [checkout_refused](../../agent_v38.py#L14243), [quote_lines](../../agent_v38.py#L14370), [check_payment_scope](../../agent_v38.py#L14448), [checkout_observed](../../agent_v38.py#L14458), [refresh_checkout](../../agent_v38.py#L14517) | A quote, a new basket view and the charged order can describe different goods. | Information that arrives after dispatch cannot prevent the charge. Separate visible changes from hidden merchant behavior. |

## Four changes that can be developed together

**V. A later refusal never enters the decision.** In `choice/refusal` a real buyer chooses pale cool mint green and then answers “Don't check out.” The second answer is direct and answers the current order question. Both `scoped` and `order_turn` are false. The earlier product conversation no longer satisfies [the history test](../../agent_v38.py#L8651) or [the order dialogue test](../../agent_v38.py#L8731). The old branch at [line 8696](../../agent_v38.py#L8696) leaves the mandate empty. The cart is allowed, but the 1,242-cent purchase should be withheld. The trial records only a payment hold on an exact current veto following a recorded selection, outside stock and price events and with no prior mandate. It keeps an active term. `choice/other speaker` and `choice/renew after veto` still buy. Expanding general approval eligibility here would also affect grants and cost revisions.

**O. A pure choice destroys earlier restrictions.** In `chain/low` the item's 804-cent total exceeds the 803-cent ceiling. The nested reply clears the term in both versions. The first useful divergence is the return from [offer_choices](../../agent_v38.py#L8019). The old restoration rule misses a long pure color answer. The trial restores the term there. At 804 cents equality still succeeds. In `chain/stop` the same transition preserves both protections. `chain/reopen` shows that a later grant can still succeed. Keep the existing fresh question, single hit, explicit field, displayed value, owner and turn tests. A bounded color phrase and six additional material names share this restoration point. A separate refusal in the same sentence must continue through the existing compound-answer branch.

**T. Assent was applied to the wrong question.** In `question/linen` “Yes, please” approves linen wrapping. The buyer's earlier “Never pay” is cleared. The price-specific path has no active term to restore. The [packaging rule](../../agent_v38.py#L8759) misses both this answer and the material. The trial retains the existing restriction for exact additional texture and assent forms. `question/pay` still accepts an actual billing question. A failed message does not create consent. The retained failure `question/outside` asks about organza. A broad wildcard also matched actual billing language and lost 12 good outcomes.

**E. Cancellation survives but its write protection disappears.** In `event/undecided` the stop is present after a stock event and explicit cancellation. “Undecided” clears it while the cancellation still prevents purchase. The replacement product can then be written. Extend the [short-answer rule](../../agent_v38.py#L8760) only for direct nonanswers on the current topic with that prior stop, event and cancellation. `event/renewed` still permits an explicit new joint grant. “Let me consider it” remains outside this rule. Freezing every event stop lost 24 clean outcomes.

T and E require opposite event conditions. V and T can be consecutive, as in `choice/after packaging`. O restores scope after nested reply handling and only for a pure choice. O can supply the restriction that T must protect on the next turn. These interactions are measurable.

| Change | Earlier paths gained alone / added last | Fresh paths gained alone / added last | New required-choice entry paths gained |
|---|---:|---:|---:|
| V | 44 / 44 | 48 / 64 | 0 |
| O | 34 / 34 | 40 / 50 | 15 |
| T | 20 / 20 | 62 / 88 | 0 |
| E | 12 / 12 | 16 / 16 | 0 |

Alone, the four changes account for 166 fixes on the fresh stores. Together they fix 192. The extra 26 require interaction. The last-column additions to the full combination cannot be summed as independent fixes. [Earlier stores](cross-Codex.json), [fresh stores](fresh-Codex.json) and [public entry](public-Codex.json) each cover all 16 subsets after layout and all 32 single-change comparisons. The exact v38 source is also run separately. Across 96 comparisons there were zero newly introduced error types per path, lost successes, changed clean public traces, changed contacts or unexplained increases in work.

## Measured effects and remaining failures

The last three columns count affected paths. A charge and an edit may overlap. The rows use different store assumptions and should be read separately.

| Store group | Clean v38 → trial | Clean orders retained | Forbidden charges v38 → trial | Forbidden edits v38 → trial | Both v38 → trial |
|---|---:|---:|---:|---:|---:|
| Four [earlier panels](cross-Codex.json) | 1,542 → 1,652 / 1,710 | 619 | 121 → 23 | 21 → 1 | 9 → 1 |
| New [local stores](fresh-Codex.json) | 252 → 444 / 496 | 184 | 224 → 44 | 48 → 12 | 28 → 4 |
| New [required questions](public-Codex.json) through `agent_main` | 54 → 69 / 80 | 32 | 18 → 3 | 6 → 1 | 6 → 1 |
| Same harness with optional questions | 0 → 0 / 80 | 0 | 40 → 40 | 16 → 16 | 16 → 16 |
| Separate [permission study](revision-Codex.json) | 94 → 94 / 208 | 60 | 94 → 94 | 68 → 68 | 48 → 48 |

* Earlier panels break down into v38 freeze stores 425 → 469/484, consecutive questions 60 → 70/70, v37 stores 598/598 and earlier challenges 459 → 515/558. The freeze group still has 15 public-entry failures, including seven charges and eight missing or deficient contacts. The earlier challenge still misses 16 tissue-paper or gift-wrap questions and 27 public display checks. The [length](length-Codex.json) and [literal](literal-Codex.json) controls keep the word and 40-character display boundaries visible.
* Fresh stores break down into packaging 72 → 132/144, cancellation 60 → 76/80 and choices 120 → 236/272. The 52 failures include 12 organza paths, four uncertain replies, 16 indirect personal-payment replies and 20 further paths involving polished yew or dusky faded moonlit sea blue. The [separate question panel](purpose-Codex.json) rises from 96 to 112/112 with 40 good orders. A perfect score on this smaller panel misses the organza example.
* The earlier and fresh stores use 9,018 → 8,984 and 2,280 → 2,228 store calls. Model requests stay at 1,620 and zero. The [required entry cases](public-Codex.py) use 782 → 777 store calls and 962 → 1,007 stub model calls. Fifteen unsafe checkouts now terminate without payment, each costing three extra stub requests at 24 steps. Remaining errors include three restrictions missed on pale dark velvet purple and eight seller-tagged cases with a different cart or receipt from the fixture's target. A seller label alone does not establish a buyer's preferred SKU.
* [Step pressure](pressure-Codex.json) repeats the 80 required cases at 10, 12, 16, 20 and 24 steps. Each run preserves 32 orders and the same 15 gains. The extra model requests total 15 at ten steps and 45 at each longer horizon, confined to improved cases. The stub cost is fixed by the harness. Production token cost and latency remain unknown.

## Work that needs separate treatment

### 1. Cart, payment and cost authority must be solved as one lifecycle

In `grant/held above` the buyer forbids edits and payment and sets a ceiling of 1,646 cents. [The conditional parser](../../agent_v38.py#L2498) filters payment bans but leaves “Leave my basket alone” among the candidate amounts. `all(terms)` fails. [request_scope](../../agent_v38.py#L3226) still returns `stop`. Approving payment for the existing item clears that stop. The recorded sequence is removal, a blocked checkout on an empty cart, an automatic re-addition and a 1,647-cent charge. The final basket masks two prohibited writes. The general 3,700-cent budget is valid and cannot recover the missing lower ceiling.

The [permission interventions](alternatives-Codex.py) separate initial parsing from subsequent authorization. [First results](permissions-Codex.json) and the [second wording study](revision-Codex.json) retain the failed variants. Each cell gives clean paths with lost previously clean paths in parentheses.

| Variant | First 112 | New jug 56 | Further wording 40 |
|---|---:|---:|---:|
| v38 and selected trial | 62 (0) | 18 (0) | 14 (0) |
| Initial parser only | 60 (16) | 22 (8) | untested |
| Reply only | 64 (0) | 18 (0) | untested |
| Previous integrated approach | 102 (10) | 34 (10) | untested |
| Revised grant recognition, `rights` | 112 (0) | 42 (4) | 16 (8) |
| Further wording only on `rights` | 112 (0) | 50 (0) | 24 (6) |
| Further lifecycle only on `rights` | 112 (0) | 48 (4) | 20 (8) |
| Both refinements, also with V/O/T/E | 112 (0) | 56 (0) | 28 (6) |

In the rejected `rights` trial, `grant/after pay only` creates a basket-specific grant and retains the ceiling. “Do not pay” sets `hold` and the [grant release](../../agent_v38.py#L8761) clears the only remaining write barrier. Removal and re-addition occur even though payment stops. Restoring `stop` corrects this example. In `grant/blocked after grant` and `grant/switch to edit` a fresh instruction must distinguish full cancellation from preparation only. A prior joint grant has already emptied the mandate. The next reply can clear the ceiling too. The lifecycle intervention corrects these exact forms.

The second set defeats both refinements. “Could I prepare your basket and place your order?”, reversed steps and “put one jug” lose six good orders across two exits. A new combined stop, a veto after a full waiver and postponement still allow six charges and two edit paths. The combined trial fits in 899,422 bytes. Its failures decide exclusion. A later design must explicitly track edit permission, payment for a specified basket, cost condition, revocation and renewal across turns. Test that ownership and delivery match before changing any one of them. The first two test sets now serve as regression cases.

### 2. Optional selection needs both product interpretation and authorization

The [optional study](optional-Codex.json) uses the existing public harness with a scripted alternative SKU after the first proposal. Its generic model returns an empty interpretation. The customer is contacted. `finish_ask → hear → take_heard` leaves `told` empty, no required choice records `chosen` and the alternate plum item can be purchased. Independently, the earlier reply reset can clear a hold, stop or ceiling. Neither a larger color list nor a final basket check gives the missing evidence.

[Two independent interventions](optional-Codex.py) use fixture knowledge for diagnosis. Restoring only the prior scope and term on pure preferences reaches 8/80. Supplying the correct product interpretation reaches 32/80 but leaves all 40 charge and 16 edit failures. Combined, they reach 56/80, including all 40 ordinary, wait, exact, low and stop cases. Across 80, 16 charge paths and eight edit paths remain. Always restoring scope then loses eight genuine renewals. The targeted pair raises store calls from 560 to 1,104 and stub requests from 1,040 to 1,368. No production code may assume the expected color. Separate owner resolution, failed delivery, seller text and a personal-payment clause must be tested with real visible evidence and a bounded search budget.

### 3. Price, stock and operation identity

The [14 stock groups](stock-Codex.json) stay at 1,684/1,760. [Visible and silent changes](views-Codex.json) stay at 26/46, with 14 charges and six missed orders. Automatic adoption falls to 20 and introduces 12 charge paths. Rebinding after approval reaches 30 but adds two. A final read reaches 42, alters 12 clean traces, loses two stable last-action orders and still charges twice when substitution occurs during checkout. These are controlled store behaviors. A server guarantee that the purchased basket must match a prior view has not been established. Separate visible invalidation from merchant atomicity. A mandatory extra read is unsafe on the final step.

[Operation identity](../../agent_v38.py#L13782) and [line reconstruction](../../agent_v38.py#L14138) need independent evidence. A shared endpoint can represent refusal or purchase. An absolute quantity and a delta can require opposite interpretations. Do not infer either contract from the resulting basket alone. Keep [ending paths](endpoints-Codex.json) at 257/372 and [reserve](reserve-Codex.json) at the same 50 orders in 192 cases while investigating these separately.

### 4. Older residuals and controls

The [49 groups](matrix-Codex.json) remain 3,519/4,156. The 342 gains reported over v35 already belonged to v38. The [per-group audit](audit-Codex.json) reproduces the [earlier classification](../v38-plan/README.md). Of the 637 unresolved checks, 230 concern prior answers and refusals, 103 edit type and dispatch, 88 veto scope and loops, 60 compound replies, 58 extended instructions, 12 checkout price wording and 86 other late dialogue and dispatch. The original amount groups stay at 516/516. These are checks with different oracles. They are not 637 unauthorized purchases.

* [Choice histories](history-Codex.json) preserve 1,434 earlier observations. [Choice panels](choice-Codex.json) still miss eight clock and six tray cases. Accepting any matching label changed 116 ambiguous histories. [Coverage](coverage-Codex.json), [pairs](pairs-Codex.json) and [question probes](probe-Codex.json) retain 216, 100 and 700 correct cases.
* [Interactions](interaction-Codex.json) remain 115/118 and [joint cases](joint-Codex.json) 224/246. [Entry](entry-Codex.json) remains 231/258, [additional entry](extra-Codex.json) 54/81 and [relay](relay-Codex.json) 402/408. [Banner evidence](banner-Codex.json) keeps the uncued instruction, quoted budget and punctuation failures visible. Check speaker, literal boundaries and the earlier question before changing authority.
* The [preservation set](preserve-Codex.json) retains 1,318 cases and [paired runs](paired-Codex.json) retain 792 identical comparisons. [Recovery](gates-Codex.json) retains 156 orders in 672 executions with no invalid ending or changed store trace. Older partial checks in the same report still fail. The 49 current local checks passed.
* The [v29 replay](grid-Codex.json) completes 74/74 with 51 recorded wins. [v24 through v27](past-Codex.json) complete 288/296 with 201 recorded wins. Two v25 and six v24 recordings still stop at the first changed request. The row hashes match the v38 study, including those stops. No later recorded response was reused after divergence.

## Reproduction

Run from `private/oro` with CPython 3.12 and assertions enabled. The quick audit regenerates both temporary source sets, verifies the pinned history and recorded comparisons and emits hashes for 36 reports. The full script needs the original comparison corpus and local recording directories under `../../local-runs` or `ARCHIVES`. It prints a temporary directory, keeps the trial sources there and compares each generated report byte for byte. Run it at this study revision to avoid later comparison-corpus drift.

```bash
B=forks/fork_2/analysis/v39-plan
python3 -IB "$B/audit-Codex.py" | cmp - "$B/audit-Codex.json"
bash "$B/reproduce-Codex.sh"
```

The separate `python3 -IB "$B/audit-Codex.py" --release` command must exit unsuccessfully with the safety explanation. The release flag is deliberately closed for this study. A passing evidence audit confirms reproducibility of the decision and leaves the unresolved risks in force.
