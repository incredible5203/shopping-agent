# Frozen v38 follow-up and revised v39 decision

20 December 2026 · [Protocol](protocol.md) · [Counts and digests](summary.json) · [V38 freeze](../../../agent_v38.json) · [Parent decision and remaining work](../../../update-plan-agent-v39-Codex-2026-12-20.md) · [Function and state map](../related.csv)

**Decision.** Preserve v38 at freeze `56ed7ba29`. Withdraw the initial T recommendation. For the next implementation, select only the bounded one-contact question in [K](bounded.py). It keeps the old list unless the whole request passes the limited tests below. Do not extend the seller, purchase, approval or terminal rules in this release. No miner has been created for v39.

The [v38 record](../../v38/README.md) identifies implementation `cc1c35c5d` and build `5c7686996`. The versioned, working and distribution files are identical, 899,906 bytes, SHA-256 `529b4b2b1bde68e8a822f525475ec12f1f45cbcaf70f41898facc6245b883cb6`. V38 evaluates integer zero stock before missing details, reads multiword sole sellers and can reject an uncertain offer when a strictly cheaper verified alternative satisfies the same line. Its improvement over v37 in the targeted panel was 76 → 604 correct purchases and 944 → 416 wrong purchases. The original source and distribution records still verify against 243 groups. The four private test files listed below passed 144 tests again.

## What was measured

| Evidence | Coverage | Limit |
|---|---|---|
| [Observed v38 decisions](purchase.csv) and [input generator](../../v38-plan/stores38.py) | All 1,680 prior episodes, 1,592 original evidence keys. Basket/tray and shirt/jacket inventories, one or two requested lines, two pages, exact attributes, price, unknown or competing sellers, different stock encodings, approval, refusal, cancellation and five planner policies. | Scripted, deliberately difficult, each line has quantity one. A two-line order can still inhabit a single store. No new main-race estimate. |
| [Consumer tests](consumers.json.xz) | Five changes × 2,560 runs each. The 1,680 cases plus 320 one-page and 320 two-page cases with pouches, satchels, plates and mugs, and 240 model-review combinations. | Some product families change together with available steps and policy. Compare arms within a row. Do not infer the cause of a between-family difference. |
| [Question test](scope.csv) | Per arm, three products × 16 phrasings × two planner orders × two reply spellings × two recipient policies = 384. Rebuild the correct new offer from the generated catalog. | A supported ending, fixed price pattern, a single contact and a scripted recipient. Both topics can be required by the wording even though only one determines the target item. |
| [Transfer results](panels.json.xz) and [original controls](../README.md) | 415 episode or schedule records plus 126 scheduler decisions. Simple and mixed visits, one and several lines, hidden attributes, packs, links, approval, unsupported terminal shapes, 9–30 steps, delay, stalled and degraded turns. | Test panels overlap. Schedules are repetitions. The fixed outputs at the interpretation boundary do not establish live model accuracy. |
| [Competition](../competition.csv) and [published answers](../dialogue.csv) | Separate qualifying, raw and overall results, the earlier 20 December snapshot and 2,998 published exchanges in nine worlds. | No submitted v38 is measured here. No new public race, paid evaluation, external order or submission. The 23 constructed tasks are simulator cases. |

## Where the 416 wrong payments originate

[observe.py](observe.py) instrumented the actual frozen source. Before extracting any state it required equality of every complete normalized episode with the saved v38 record. It recorded sent actions separately from attempts that never ran. `ranked` is sampled immediately before the first sent insertion, or before the final action when there is no insertion. It means the agent accepted the opening comparison. It is not a guarantee of success in a different store.

| Opening comparison on v38 | Correct purchase | Justified hold | Wrong purchase | Miss |
|---|---:|---:|---:|---:|
| Accepted | 576 | 576 | 0 | 0 |
| A direct probe returned unknown | 24 | 0 | 392 | 48 |
| No direct probe reached | 4 | 0 | 24 | 36 |
| Total | 604 | 576 | 416 | 84 |

* [Loom.carry_out](../../../agent_v38.py#L15900) checks page keys, cursor, row count, distinct IDs, price, stock type and gaps, then runs `all(property_conflict(i, True) is not None …)`. An unknown stops the scan. [CartGate.property_conflict](../../../agent_v38.py#L11257) depends on probe mode, line count, previous contact, quantity, bound fields, request wording and row evidence. A failed store-wide comparison loses the ability to reuse some independent item exclusions. [Runtime.act](../../../agent_v38.py#L2276) can also clear the comparison after an intervening operation. Here it was already off at insertion.
* In 248 wrong orders a purchased incompatible item had previously returned a conflict. The direct scan identified one in 120, the nested cheaper-alternative check identified one in 200, with 72 in both. Within one episode these need not be the same ID. A nested check is local to the comparison. Neither type proves the offer is still current. In the other 168 wrong purchases we saw no prior positive conflict for a purchased incompatible ID.
* With the smaller step allowance, 196 wrong purchases used [proven_basket](../../../agent_v38.py#L13857) and the early [eligible_price](../../../agent_v38.py#L13142) route. The filter only runs when `ranked` is set. With more room, 220 went through a model proposal and [reconsider_edit](../../../agent_v38.py#L15676). Each received one scripted review without an objection. All 416 already had an incompatible insert. The proposal path and the step allowance vary together in these two groups. A lack of review is not the common cause.
* After the first insertion the recorded checks of the incompatible paid IDs returned unknown. [basket_issue](../../../agent_v38.py#L11296) blocks a truthy conflict, so unknown does not stop that path. Its 1,040 calls in these 416 episodes raised no block. It is also called by [approval_context](../../../agent_v38.py#L11978), [gate](../../../agent_v38.py#L11862), [verify_echo](../../../agent_v38.py#L11807) and [dispatch_issue](../../../agent_v38.py#L2141). Half the wrong purchases sent the shopper an unsuitable proposal for approval. Approval of a price supplies no missing product evidence.
* The 196 one-line errors all paid for an incompatible item. Of 220 two-line errors, 180 had two incompatible IDs and 40 had one. All requested line counts could look complete. Seller-name cases contributed 48 wrong purchases, split evenly among a differing suffix, competing seller and vendor fields and an unsupported mandatory phrase. The boundary panel contributed 368. Stock, price and planner panels had zero wrong purchases in their tested ranges.
* Of 84 misses, 48 ended unpaid after an incompatible edit and an incorrect contact on a refusal or cancellation path. The other 36 missed a feasible purchase. The [coverage test](../../v29-plan/stores29.py#L78) flags 20 payments with incomplete evidence. Sixteen are already among the 416 errors, eight partial and eight stale. The four remaining stock-omission cases happened to pay correctly. The 24 wrong orders with no probe comprise those sixteen and eight floating-point zero-stock cases. All 416 visited both pages. Merely fetching a second page cannot resolve stale facts or an unsupported type.
* Calls rose from 13,196 to 16,996 between v37 and v38 on this panel. Of the 66 histories with at least 40 model requests, 64 came from an inflexible planner, split evenly between correct purchases and justified holds. Two were misses. All 416 wrong orders used at most ten calls. A general retry cut would target a different population and put working outcomes at risk.

### Which observations need a different response

The [60 fixture groups](breakdown.csv) separate the deliberate input changes. The rows below partition all 416 mistakes by test intervention. They do not assign an exclusive semantic cause. In particular a seller change can prevent validation of a separate product property. The last two columns show why replaying the same probe at all three consumers (REC below) cannot be selected.

| Intervention | Cases | Wrong | Miss | Wrong with prior conflict | REC gained purchases | REC changed wrong basket |
|---|---:|---:|---:|---:|---:|---:|
| Seller wording, suffix and duplicated seller fields | 288 | 48 | 48 | 32 | 16 | 16 |
| Mandatory supplier wording or placeholder value | 96 | 96 | 0 | 64 | 32 | 32 |
| Soft preference, superseded or conditional rule | 48 | 48 | 0 | 0 | 0 | 0 |
| Live stock with missing merchant or detail | 64 | 64 | 0 | 32 | 32 | 32 |
| Price, tie or unresolved property | 96 | 80 | 0 | 64 | 44 | 12 |
| Other line, disqualified cheaper offer or zero price | 64 | 56 | 0 | 56 | 28 | 24 |
| Page shape, stale entry or stock type | 64 | 24 | 36 | 0 | 24 | 0 |
| Remaining stock, price and planner controls | 960 | 0 | 0 | 0 | 0 | 0 |

All 48 conditional or soft-seller errors remain under REC. The current question is whether each clause is still binding, which repeating the price comparison cannot determine. Of the 24 apparent recoveries on page and stock boundaries, 16 still pay after a stale or partial view. A correct target by coincidence cannot validate the source of the decision.

### Matched counterexamples

In `limits38/cheap/open/0/4/one/revise`, an offer at 2 GBP lacks a seller. The proven alternative at 10 GBP cannot satisfy the strictly cheaper test. The agent orders the 2 GBP item. In `hidden` with the same suffix, the same messages, rows, calls, observations and purchase are correct under a different hidden qualification. In `names38/alternate/yes/0/10/one/revise`, one seller suffix is unfamiliar, a nested check already rejects the later purchased item, and the later edit and checkout checks return unknown. In `names38/sole/open/1/4/one/revise` the full comparison is available and the cheapest verified product survives. These examples illustrate pathways. The counts above use the entire panel.

The [twin check](verify.py) pairs seven uncertainty contrasts across 112 pairs with equal public input, inventory, observations, model requests, actions, purchases, charges, contacts and terminal action, yet different target carts. In 16 pairs one order is correct on one side only. In 96 pairs both are wrong. A further 32 pairs with the same optimum keep 16 correct purchases and 16 justified holds. These are synthetic evidence limits. A rule that treats every unknown as invalid would give up some real wins. Rejecting all unranked purchases would suppress 28 current successes on this panel before any possible recovery. The safe next experiment needs new evidence or a proven same-line alternative.


## Why a broader comparison cannot ship

[consumers.py](consumers.py) calls the wider existing property probe at a single consumer, then at all three. R checks eligibility before choosing a price, E before a proposed edit and C at the basket check. It changes no scenario, model policy, seller truth or terminal contract. The original scripted models run afresh after any changed request. The [ledger](consumers.json.xz) retains before and after decisions and purchases, first changed request, changed actions, contact, cart, terminal, fee, review and resource data for each arm and row.

| Consumer on 1,680 cases | Correct | Held | Wrong | Miss | Different wrong basket | Wrong → miss | Extra model requests |
|---|---:|---:|---:|---:|---:|---:|---:|
| v38 | 604 | 576 | 416 | 84 | — | — | — |
| R | 688 | 576 | 332 | 84 | 56 | 0 | 0 |
| E | 696 | 592 | 312 | 80 | 60 | 12 | 522 |
| C | 604 | 576 | 112 | 388 | 0 | 304 | 7,684 |
| REC | 780 | 592 | 228 | 80 | 116 | 12 | 522 |
| W plus REC | 780 | 592 | 228 | 80 | 116 | 12 | 522 |

The last row uses the same question logic as K. It matches REC on every recorded field on all 2,560 comparisons. The seller tasks do not exercise a useful one-contact question. This isolates the purchase mechanism only. Different wrong baskets count once in the wrong column. No assertion here implies the previous wrong order was acceptable.

* In the `active` and `activeHidden` twins, R substitutes a verified 10 GBP item in both short runs. It is the optimum in the first. The same replacement is suboptimal in the second, where a cheaper offer with missing evidence is secretly eligible. E has the same problem when the planner has more time. The runtime cannot read those hidden labels. A conflict on the original choice proves nothing about the optimality of the replacement.
* C leaves only four incomplete payments but adds 304 misses. A late block without an earlier alternative consumes the remaining steps and calls. Do not equate fewer paid errors with a gain in completed tasks.
* Both extra page layouts yielded 100 correct orders, 100 justified holds, 60 wrong and 60 misses before changes. In each, REC gained 14 correct orders and 14 holds, yet paid 14 changed wrong baskets. In 240 review runs E changed six wrong payments while all four totals stayed the same. C converted all 18 wrong payments there to misses. REC left six changed wrong payments. No broad probe variant is selected.

## Why the question decision changed

The earlier [T rule](../variants39.py) matched a prefix. A comma, full stop or “before” was enough to end that match. Its original 126 selection tests covered explicit alternatives and two repetitions of “ask me”. They missed a single instruction spread over more than one clause. A narrow question can fail even with a good interpretation of the reply because the shopper never saw the necessary topic.

[scope.py](scope.py) reuses the controlled [product generator](../products.py). Each case has a cheap new item with the wrong property at 1,200 US cents, a correct new item at 2,200, a more expensive valid one and a used item. The order and shopper response change through the actual agent path. Every send receives a fresh reply. A strict recipient declines to disclose either preference in a bundle. A tolerant recipient discloses the needed property in a bundle. The other topic is color. Wording such as “fastening” in the instruction refers to the same concept as “closure” in the proposed question. These labels belong to the test fixture alone.

| Rule on the same 384 cases | Correct | Gained | Lost | Missing requested topic | Missing topic despite a correct order |
|---|---:|---:|---:|---:|---:|
| Frozen v38 | 192 | — | — | 0 | 0 |
| L, always use the first field | 192 | 96 | 96 | 348 | 156 |
| T, initial plan | 108 | 48 | 132 | 312 | 48 |
| U, match the clause and count literal labels | 180 | 36 | 48 | 120 | 24 |
| W and its compact equivalent K, each | 216 | 24 | 0 | 0 | 0 |

“Missing” checks whether the generated question mentions all topics required by that fixture. It does not penalize extra questions, judge the full phrasing or establish the correct interpretation of a correction. For example, “I mean” changes which topic is necessary. A bundle containing both passes this recall check. Sending a question phrased as alternatives is not evidence that two independent facts were elicited.

* **Compound instruction.** “Ask me about color, and include glaze in that same question.” T asks about color alone. On the tolerant path v38 gets the matte requirement and pays 2,200. T pays 1,200. Across the 192 non-alias compound rows T loses 72 earlier successes. When the property comes first, its order can pass even though the required color question disappeared.
* **Different words for the same field.** “Ask me about color. Find out the fastening I would like.” U sees no second literal planner label. It asks about color and loses the required zipper disclosure. Across 144 such rows U drops a topic in 120 and loses 48 purchases. A longer list of exact field spellings would remain dependent on the vocabulary of each store.
* **Conservative scope.** K preserves the full v38 record on all 336 compound, corrective and paraphrased rows. It changes all 48 clearly single-topic rows, wins 24 and keeps the other 24 purchases. Calls remain 4,224, contacts remain 384, steps rise by 96 in total. The 168 remaining wrong orders all occur with strict recipients on the retained bundle. No additional contact is available. Solving this requires separate evidence about duties and what may safely be left open.

### Exact implementation order and rollback

1. Preserve the pre-existing mandatory-field and separate-question branches of [Interview.next_question](../../../agent_v38.py#L8174). Change only the point before [compose](../../../agent_v38.py#L8255). One requested line must own at least two proposed labels. Require a message limit of one, no use to date, exactly one free contact, no separate twin, active process or field question. Preserve [lane_pick and message_width](../../../agent_v38.py#L8206). An omitted field cannot be fabricated here.
2. On the current request only, fold case and normalize the curly apostrophe. Require one “ask me”, no tested refusal, exception, approval, correction or additive cue, and one bounded instruction in the [trial](bounded.py). It must directly name the field or join “what/which … I want/need/prefer” to the request to ask. Require a single exact proposed label anywhere in the request, identical to the captured field and still unresolved according to [told_about](../../../agent_v38.py#L7976).
3. Remove the recognized span for inspection only. Reject the narrowing if another inquiry cue, question mark, semicolon or unsupported sentence opening remains. The other sentences are screened by their opening words, including shopping, resource, price and end instructions. This is a conservative English heuristic. It cannot prove the absence of implicit duties inside otherwise allowed sentences. Preserve the original list on no match, a conflict or a failed check. Do not broaden this into global matching of customer replies.
4. Send just the existing selected label through the unchanged composer, [ask_next](../../../agent_v38.py#L8164), [send](../../../agent_v38.py#L8467) and [hear_answer](../../../agent_v38.py#L8271). No change to the contact reserve, answer parser, model prompts, quote checks, search or payment authority. If a previously necessary topic disappears, a new unauthorized contact is sent, a purchase changes to another wrong purchase or any success is lost, restore the original `next_question` body. Undo the separate [layout change](../variants39.py) independently.
5. The [K transfer](panels.json.xz) matches the saved original T comparison on all 541 records apart from the arm label. This retains 8 → 16 of 16 on order/tolerance, 36 → 57 of 81 on task variants, 36 → 60 of 72 on unfamiliar products, 0 → 12 of 40 under pressure, 4 → 6 of 39 in interface transfers and 9 → 14 of 32 repeated visits. The 23 constructed tasks across three model modes remain 0/69. All 46 approval and 20 adverse-payment controls retain their original actions. The 126 selection probes retain exactly the same four positive changes as T. The new compound cases are essential to distinguish these two designs.


## Remaining work in decision order

The [seven work areas](../../../update-plan-agent-v39-Codex-2026-12-20.md#remaining-work-by-dependency-and-rollback) and [answer design](../../../update-plan-agent-v39-Codex-2026-12-20.md#required-dialogue-design-for-the-next-experiment) remain in force with the refinements below. Main-race impact is not estimated by counting repeated fixtures. Reaching more stores is valuable only where the purchase or refusal can be justified. Implement K first. Investigate dialogue coverage and item proof together next, before increasing payment reach. Work on interface recognition may proceed separately in read-only tests.

### 1. Treat disclosed meaning, new facts and permission as separate decisions

* The [published counts](../dialogue.csv) show 271 of 528 repeated literal task/question groups with different answer text. Twelve changed broad response class, so the question alone is an unsafe cache key. The 528 are groups across trajectories, not 528 duplicated sends within the same shopping session. The published sample contained eight within-episode repeated stable facts with changed words. Do not copy answers between episodes.
* [hear_answer](../../../agent_v38.py#L8271) currently counts appended facts across owners. [take_heard](../../../agent_v38.py#L8756), [unmix_heard](../../../agent_v38.py#L8228), [settle](../../../agent_v38.py#L8310), [settle_one](../../../agent_v38.py#L8327) and [reorder_lane](../../../agent_v38.py#L8404) can therefore mark the wrong field complete, retire a partial list or treat a repeated fact as lost. In the [controlled transitions](../settlement.csv), repeating `color: black` produces no append and `lost`. A case change to `Color: BLACK` produces a duplicate and `told`. An answer about a boot can retire a question about another item. These tests hold the extraction fixed.
* Give each delivered question an episode-local record of requested item, field, obligation, original wording and contact. Ask the model for the owner, field, clause, relation, polarity and intent with an exact supporting span. The code checks that the span belongs to the actual answer, the mapping is unambiguous and units, order, quantity and time match. Settle each covered field independently. Do not infer settlement from the length of `item.told`. Preserve unresolved siblings and prior facts for a different owner. Never authorize payment from a semantic match.
* A restatement can settle the same field without appending another fact. Explicit indifference releases only the named preference. A correction supersedes the earlier current value, invalidates the affected product, cart comparison and any outdated quote, then triggers a new feasibility check. Acknowledgement, confusion, silence, “one at a time” or an unverified extraction leave the requirement open. Rephrase once only if the free contact, end reserve and previous delivery permit. If a necessary fact cannot be obtained, use only a supported safe outcome. Never treat missing data as indifference.
* First record the proposed transitions without changing actions. Require the 16 transition controls, 18 [semantic contrasts](../equivalence.csv), partial lists, aliases, wrong owners, denied contact, revisions after a quote and fresh paraphrases from unseen categories. Reject a false merge, stale authorization, extra send, missed explicit field or loss of a previous correct payment. Disable semantic matching and the scheduler separately. Keep the delivery record even if interpretation is rolled back.

### 2. Carry local disqualifications and prove the replacement independently

1. **Observation.** `read_shape → pick_pages → carry_out` should preserve category, owner, offer ID, merchant, explicit attribute, quantity, unit, stock, price basis, page and observation revision. Track page completeness separately from an individual contradiction. Missing merchant evidence, multiple seller fields, stale rows, partial pages and an invalid stock type require different reasons. A definite stock zero can exclude an offer. Missing or invalid stock cannot prove availability. A category profile helps choose a query, never a constraint.
2. **Per-offer verdict.** Split `property_conflict` into evidence retrieval and a comparison with an explicit supported, contradicted or unknown result plus a reason. Keep a check local to the same owner, offer, request revision and live catalog snapshot. Distinguish a direct fact from a nested witness. An incomplete candidate can be dominated by a proven strictly cheaper same-line candidate only when the currency, unit, quantity, stock and costs are comparable. Tied prices, another line, a stockout, a withheld promotion or a fee change invalidate this proof. Never make a global `ranked=True` to recover a local fact.
3. **Independent replacement.** `stated_fit/value_fit → eligible_price` and `reconsider_edit` should exclude a known conflict and search for a justified alternative under every hard requirement. If an unknown cheaper offer could be optimal, inspect its exact details or next page only if available, permitted and affordable. Prefer explicit seller evidence over a guessed alias. The model may flag “supplier” or a correction in a clause. The code must verify exclusivity, scope and whether that clause still applies. Distinguish a piece from a pack, sum units by requested line, protect joint quantities and recompute bundle discounts on a swap. Do not reuse a nested test as a fresh purchase certificate.
4. **Consumption.** Bind the evidence to selection, edit, cart refresh, review, approval key and final dispatch, including `due_finish` and last-resort paths. If a lower price, revision, cart mutation, seller change or stock event invalidates the proof, refresh only affected dependencies and revalidate the whole basket before a new quote. Keep a per-revision attempt limit for a rejected proposal. A model can identify a missing fact but cannot certify its own unsupported substitution.
5. **Acceptance.** Run each producer and consumer separately, then jointly, against the saved histories, the 112 conflicting twins, 32 same-optimum twins, fresh categories, mixed inventories, linked prices and multiple owners. Require zero lost correct purchases or holds, zero new or changed wrong payments, inaccurate contacts or incomplete payments, no lost review or second terminal action, and a real increase in justified outcomes in at least one independent transfer. Incomplete payments already present must be reported separately. Require no new overrun and explain step and request increases per case. Until those checks pass, retain v38 selection and gate behavior. Roll back evidence reuse, replacement and any read adapter independently.

### 3. Keep the expensive and irreversible paths separate

| Independent experiment | Required evidence and interaction | Stop or rollback |
|---|---|---|
| Tool recognition | Inspect the supplied schema and declared effects through `terminal_signal`, `closing_pair`, `split_ends` and `ending_modes`. Resolve shared values and separate tools independently. Test documented unfamiliar roles, reversal, optional reasons, preview, overlapping roles and contradictory model output. | Recognition by itself never grants permission to pay. Keep a safe refusal separate. The original 23 cases remain blocked. The separate-tool trial caused two new wrong purchases in 39 transfers. |
| Cart reconciliation and fees | `note_cart → order_view → verify_echo → gate` must distinguish replace, delta, changed SKU, partial mutation and stale view. Require one authorized readback before retry. Separate browsing fee, delivery, quoted total, currency, model cost and unknown charge. | Never resend a purchase with an unknown outcome. Revert echo inference independently from the read path. Test missing stock, changed budget, redirects, refusal with new terms, timeouts and a free initial page followed by a paid one. |
| Consent and reservation | `approval_step → keep_receipt → prove_duties` must bind the delivered question and answer to current lines, fees, total, unit and required seller or procedure. Invalidate outdated evidence with `gate_change` and `invalidate_terms`. Reserve space for any required reapproval before optional questioning. | The earlier QA trial recognized 24 valid fixed-basket grants but caused 13 new violations on 20 adverse runs. Recheck all 13, paired denials, conditional grants and wrong amounts before considering it. Keep the receipt and reserve changes independently removable. |
| Discovery, model review and latency | Test profile changes, page tokens, unit conversion, references, cycles and wrong local values in isolated and interleaved stores. Preserve the authoritative source for linked facts. Compare delayed, empty, conflicting and repeated model replies with verified product evidence. | Do not cut the retry limit globally. Reserve for a required read, approval and legal end. Revert each adapter or time heuristic alone if a known win, objection, fee limit or cross-episode isolation is lost. |

## Build checks and reproduction

K changes only `Interview.next_question` structurally. Its byte count is 899,891, SHA-256 `c686c0e284d5e6ec22e0ad8b3a20d17622787b5041439a7946d5f1609f5bf152`. That leaves 108 bytes under the strict ceiling and 19 after the old instrumentation. [W](inherited-W.json) was 899,925 bytes. The [v12 comparison](../../v12/independent.py#L87) inserts 89 bytes and failed the loader size assertion at 900,014. [instrument.py](instrument.py) reproduces the failure directly. Only indentation inside the added question block changed between W and K. The [verifier](verify.py) compares their syntax trees, compiled instructions and constants recursively across 2,011 compiled units. It checks every K scope result against W, separately from the transfer and inherited checks.

The [K rerun](inherited-K.json) completed 243 groups. Of the 241 ordinary comparisons, 221 agreed directly and 20 agreed after trace line numbers were normalized. The history group reproduced the 32 previous checks with the three prior strict mismatches (`earlier`, `edges` and `panel`). The static group found one changed method, 1,138 reachable definitions and no new matches against the pinned peer set.

Use the original [frozen verification](../../v38/README.md) and [initial study](../README.md) in addition to this directory. The checks use a pinned inventory of 523 distinct peers. Before a release, repeat the current peer, source, allowlist, originality, size, budget and private test gates and replay both built files. These are implementation gates, not a reported v39 freeze. No comments, analysis text or test identifiers belong in a submitted miner.

From the private repository at the planning commit, Python 3.12 with assertions enabled gives the offline verification.

```sh
F=forks/fork_5
Q="$F/analysis/v39-plan"
S="$Q/after-v38"
python3 -IB "$F/analysis/v38/verify.py"
python3 -IB "$Q/check.py"
python3 -IB "$S/verify.py"
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

For regeneration work in a disposable checkout, with the original study files intact and the temporary test dependencies available. The archive utility verifies the handoff and prepares the local store harness. Only the local fork source runs as a miner. None of the following commands contact a provider.

```sh
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
python3 -IB "$S/observe.py"
python3 -IB "$S/consumers.py"
python3 -IB "$S/scope.py" "$D"
python3 -IB "$S/transfer.py" "$D"
python3 -IB "$S/instrument.py"
for arm in U W K
do
    python3 -IB "$S/recheck.py" "$arm" || exit 1
done
python3 -IB "$S/verify.py"
```

The history check in W is expected to record that specific failure. The stored traceback can contain a different absolute path in another checkout. The verifier checks the failure group and both byte counts. The direct reproduction checks the failing size assertion. The [U comparison](inherited-U.json) is retained to show that inherited tests alone miss a paraphrased second instruction. Store output is simulated. A changed request receives fresh model output. The original handoff and all release evidence are unmodified.
