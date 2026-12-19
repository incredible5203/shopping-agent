# fork_4 v34 review against Suite 160 Race 58

December 19, 2026 · [Revised decision](../../update-plan-agent-v34-2026-12-19.md) · [Race research](../../../../winners/research/race58-2026-12-19/README.md) · [Audit](out/verified.json) · [Replay](replay.md)

**Decision.** Keep Q and I as the implementation scope. Prioritize a correct, basket-specific disclosure and proof of purchase readiness together for the next recovery experiment. A real self-recognition defect exists on the frozen agent. Both repairs that cleared it allowed bad orders in independent tests. None of the proposed disclosure edits is authorized for the v34 build. Keep release on hold.

## Provenance and comparability

* This is Suite 160 Race 58, ID `f43c8185-a78c-445d-b3ae-15bd51aa6666`. The [submitted fork4 v1](../../../../notes/submissions/fork4-v11-ridge-hot2-2026-12-17/README.md) corresponds to [local fork_4 v11](../../agent_v11.py). It qualified at 0.7834. It passed 12 of 180 main attempts (0.0667), ranked 123 by raw score and 117 overall, and was eliminated. The same submission had raw rank 21 in Race 57. The [race study](../../../../winners/research/race58-2026-12-19/README.md) reports a rising top-half anchor. Treat store fit and completion as competing explanations for the reversal.
* Rebuilt the source analysis at `e18a8f0bb3b115d7615de8522d105ad30ac99bca` and compared its three output files byte for byte. It verifies the recorded submission identities and joins 142 scored versions, two validators per version, 90 tasks, 25,560 outcomes and 792 available feedback bodies. The seven other qualifiers lack comparable released rows. The 72 extra successful examples were deliberately sampled. Four versions have all 180 records. Matching the sampled order never certifies procedure, consent, optimality or stock.
* The control is the [v33 freeze](../../agent_v33.json) at `9664beb403a54d5897ce8f5b18b60aff5e3f5794`. The [existing QI experiment](../v34-plan/out/verified.json) is pinned at `1be645a69b07c43670431fa145f9669e25707765`. The archive, working source and distribution agree. Neither the frozen control nor any planning trial has a Race 58 score. The public feedback omits the original request, complete schemas, hidden rules, internal actions and model decisions.
* [Per-episode observations](out/episodes.json), [customer exchanges](out/dialogue.json) and [paired task counts](out/market.json) are keyed to [the public index](../../../../winners/research/race58-2026-12-19/episodes.csv). An ID in these files identifies a test observation. No agent rule refers to a race, world, merchant, product or task identifier.

## Where the losses arise

| World | Passes | Declines | Declines with a basket seen | Matches to a sampled successful basket among declines | Orders missing procedure | Suboptimal orders | Other failed orders | Unfinished |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1db6 | 8 | 32 | 19 | 2 | 15 | 2 | 2 | 1 |
| 8526 | 1 | 38 | 11 | 1 | 18 | 3 | 0 | 0 |
| e516 | 3 | 52 | 48 | 9 | 3 | 2 | 0 | 0 |
| All | 12 | 122 | 78 | 12 | 36 | 7 | 2 | 1 |

Every decline scored zero here. In the 540-task historical simulation, 88 declines were justified. Removing declines globally would put those successes at risk. There were 44 Race 58 declines without even a basket write, including 27 in 8526. A notice-only change cannot address them. Four of the twelve matching declines share a validator with a captured successful order.

The field passed at least once on 38 tasks. On those 76 attempts fork4 declined 38 times, made 37 purchases and failed to finish once. The purchases include 12 successes, 18 procedure misses, five suboptimal and two failed requests. The other 52 tasks account for 104 attempts with no public pass by any scored version. Their attainable ceiling is unknown. Of fork4's eight tasks solved at least once, four passed twice and four once. At the observed unambiguous survival band of 27 passes, the shortfall was 15. Even changing all ten declines on the six highest-pass e516 tasks to passes would give 22. Neither 27 nor the six-task subset is a future acceptance target.

### Disclosure dominates the demonstrated e516 opportunity

On the six most frequently passed e516 tasks, survivors passed 528 of 612 attempts, and fork4 passed two of twelve. Nine of its ten declines had a final basket matching a sampled success. Across e516 the survivor mean was 14.16 of 60 against three for fork4. Gaps were 2.33 in 1db6 and 2.90 in 8526. Survivor selection and retrospective task selection preclude interpreting those gaps as causal effects.

Across e516 the exact compound unit `usd-cents` appeared in 28 declarations on 19 tasks. All 28 declined. Eight declarations using `US cents` or `cents` ended in orders and three passed. All 24 without the matched total sentence declined. The comparison below joins the amount, timestamp and actual line triples including unit prices. Each compound declaration has exactly one assigned category. Later edits count even when a later read restores the same visible lines.

| Evidence around the compound declaration | Attempts | Matching last basket | Match on same validator |
| --- | ---: | ---: | ---: |
| Prior amount agrees, unchanged reread, no later write | 10 | 4 | 2 |
| Prior amount agrees, no later read or write | 8 | 0 | 0 |
| Later edit without a different observed read | 4 | 2 | 0 |
| Later amount or line set differs | 3 | 1 | 1 |
| No confirming prior read since the last edit | 3 | 1 | 1 |

* Both attempts on `t-5dd8eb4417` had a three-line cart with quantities 3, 3 and 2 and matching reads of 17,705. Other versions purchased the same basket successfully. This is the strongest recurring example. Hidden obligations still matter.
* On `t-dd0824575a` both validators saw the same product at 518 and the same shopper reply. The compound-unit run declined. The plain cents run ordered and was graded suboptimal. This pair demonstrates why lifting a notice veto is insufficient to secure a pass.
* On `t-9d8f8a1533` one attempt moved from 487 to 927 and the other edited the cart after a 487 declaration. Never reuse notice evidence across an unverified edit. On `t-88a4435654` one run had no confirming prior basket read and the other had no matched declaration. Treat the two paths separately.

### Earlier receipt arithmetic is a separate boundary

[Receipt probes](out/receipts.json) use all 267 observed `stash_selection`, `addItem` and `bagList` responses from fork4, skipping nine empty ones for the line test. Each trial starts from an isolated state with observed line bindings, known products and the corresponding tool role. It unwraps the recorded observation and invokes [basket_effect](../../agent_v33.py#L11148). This tests the basket reader with bindings supplied. It cannot establish that the agent originally inferred those bindings or could pay safely.

| Nonempty response | Real amount and lines agreed | Amount increased by one left unclear | Missing amount, line sum still known | Unbound or partial accepted |
| --- | ---: | ---: | ---: | ---: |
| 1db6 selection | 149 | 149 | 149 | 0 |
| 8526 full selection | 46 | 46 | 46 | 0 |
| e516 separate basket read | 63 | 63 | 63 | 0 |

All three versions, v11, v33 and QI, agree on every variant. When the amount is removed the stored payable is absent even though arithmetic can fall back to line prices. A subtotal cannot establish undisclosed delivery charges. Train's reproduced subtotal problem is specific to its receipt reader. Jasmine's terminal classification issue does not explain fork4 sending both purchases and declines. Neither should be ported into this line.

### First wrong decision and shared effects

1. [read_budget](../../agent_v33.py#L2730) supplies the amount bound. The brief also carries the budget unit. [basket_effect](../../agent_v33.py#L11148) changes lines, price, currency, fees, payable and uncertainty. [basket_key](../../agent_v33.py#L11144) includes price, quantity, options, effective currency, total and uncertainty. [order_key](../../agent_v33.py#L10259) adds budget and item requirements. The raw budget unit is not a separate component of the latter snapshot. Track that unit explicitly in any future receipt identity. A price, option, requirements or budget edit cannot preserve an old notice by amount alone.
2. [gate](../../agent_v33.py#L17533) calls [basket_ready](../../agent_v33.py#L11470), then [check_duties](../../agent_v33.py#L17634). [tell_total](../../agent_v33.py#L10840) formats the current total and brief unit and calls [send](../../agent_v33.py#L8124). [Runtime.act](../../agent_v33.py#L2195) enforces message availability. [send_allowed](../../agent_v33.py#L10286) permits a notice during the gate. The message and slot have already been spent by the time the local receipt test fails.
3. [message_evidence](../../agent_v33.py#L10749) tests the quote against the current order. [quote_matches](../../agent_v33.py#L10324) extracts the three-letter prefix of the compound unit. [currency_ok](../../agent_v33.py#L10315) compares that prefix to the full budget unit when explicit currency is absent. The numeric amount matches, yet the currency test fails. The order's `told_key` is missing and [due](../../agent_v33.py#L10806) keeps the obligation open. [remaining_sends](../../agent_v33.py#L1925) and [msgs_free](../../agent_v33.py#L1942) affect remaining interview capacity. [The transaction gate](../../agent_v33.py#L2164) can still refuse payment even after a correct read.
4. The [original probe](../../../../winners/research/race58-2026-12-19/fork4_probe.py) and [rechecked controls](out/roundtrip.json) reproduce ten rejected declarations in 25 per agent at five amounts on v11, v33 and QI. Both compound spellings fail, all 15 other checks pass, and an altered price requires another notice. [grants](../../agent_v33.py#L10584), cancellation, conditional price limits, approval prompts and the stated amount also share the parser. Dropping the cent suffix globally would equate a whole currency with a hundredth of it.
5. [spoken](../../agent_v33.py#L8224) only collects nested strings with at least two words. One-word `value` content can become serialized JSON. A string in `reply` is selected differently. Reading the raw single field corrects that asymmetry for a disclosure, while changing the global extractor could alter consent and cancellation. [The explicit-category experiment](out/verified-binding.json) additionally separates this issue from missing ownership. A shared brand can outrank an unrecognized aisle and [basket_owners](../../agent_v33.py#L11283) can return no owner for multiple lines. A singleton has a fallback. With direct category evidence, the same multi-line basket reaches the notice.

## Why a broader fix failed

The [five experimental edits](trials.json) use letters local to this directory. They are distinct from alternatives with the same names in the [earlier study](../v34-plan/README.md). All runs use identical seeded inputs within a panel. Only the original Q and I are retained. The [manifest](out/verified.json) records input hashes, variants, counts, timings, gate comparisons and file digests.

* A normalizes the compound text just for notice validation. B strips the cent suffix in shared currency comparison. T changes what the customer sees. B accepts a major-unit USD quote against a cent budget in the [unit controls](out/roundtrip.json). A and T avoid that particular global change but still bypass proof of delivery. Each of A, B and T buys on 93 of the 109 evidence inputs, including conflicting replies or uncertain transport. T also changes the outgoing text. Reject all three.
* V adds an alternative at [message_evidence](../../agent_v33.py#L10749) only for the exact generated sentence, positive integral amount, restricted compound units and compatible explicit currency. It requires the current sent key, one call, an integer step, exact response envelope, explicit non-replay, nonterminal observation and a sole delivery marker or narrowly recognized acknowledgment. S changes only where that acknowledgment is read, using the single raw field. Both leave the original quote path intact. Neither changes the original meaning of consent.
* [The first fixture](out/panel-contacts.json) sometimes failed ownership before testing the notice. In [the rehearsal](out/pilot-contacts.json) a simulated earlier greeting also received the manipulated response. The final harness restricts injection to contacts after a basket exists, supplies explicit categories except in the binding panel, and tests prior contact with an actual separate send. Retain the earlier rows to explain these design changes. Only the nine `verified-*` panels below count.

| Final panel | Inputs | Orders on QI | QIV | QIS | What the comparison establishes |
| --- | ---: | ---: | ---: | ---: | --- |
| [Units](out/verified-units.json) | 54 | 15 | 15 | 39 | One-word nested answers can suppress the narrow repair. Keep ordinary working units. |
| [Observed words](out/verified-contacts.json) | 28 | 0 | 16 | 16 | Controlled basket, unit and reply substitution. Five of the 16 correspond to a sampled match, four in the stable reread stratum. |
| [Transport and content](out/verified-evidence.json) | 109 | 0 | 16 | 19 | Compare terse replies, delivery flags, conflicts, holds, errors, replay, envelope shape and step type. |
| [Freshness and constraints](out/verified-authority.json) | 96 | 0 | 0 | 23 | A valid reread can resolve uncertainty. Separate stock, cash, fee, message and step constraints from recognition. |
| [Ownership](out/verified-binding.json) | 24 | 0 | 8 | 16 | Cross one to three products with explicit category, prior contact and response field. |
| [Later edits](out/verified-temporal.json) | 135 | 0 | 0 | 0 | S recognizes 60 additional notices. The final purchase guard blocks all 108 price, fee, option or budget changes with a pending duty. The 27 stock changes fail verification even with an unchanged key. |
| [Approval](out/verified-approval.json) | 96 | 0 | 9 | 10 | I removes six mixed-answer purchases from S without a final duty. |
| [Independent wording](out/verified-fresh.json) | 64 | 0 | 16 | 16 | Preserve conditions, edits, mixed answers, holds, conflicting currency and unsupported acknowledgments. |
| [Competing risks](out/verified-pressure.json) | 33 | 0 | 26 | 26 | Only 14 of the 26 orders meet the controlled requirements. |

These 639 inputs overlap in mechanism. On each, QI preserves the baseline result. The controlled stores start with known products and a synthetic request. The 28 substitutions use observed unit, amount and words, with prior line prices and quantities where attributable, otherwise a proxy line. They assume category, delivery, prior message and duty structure. They do not reconstruct an actual checkout. In the approval fixture the local grader sets consent only for `Yes!`. Six QIS orders flagged by that grader follow `I approve this order.` and require separate adjudication. Four have confirmed fixture consent. The following three mixed-answer failures are independently verifiable from the actual text.

### The binding counterexamples

In the 33 competing-risk cases the control and QI leave every compound notice pending. This is lost opportunity and provides no evidence of a correct refusal. Each narrow repair makes 14 correct purchases and also makes the following 12 wrong ones.

* **Six price failures.** Three baskets contain a cheaper eligible alternative already visible to the agent. Three have an equally eligible cheaper item missing from the observed products. Readiness and [basket_ok](../../agent_v33.py#L11383) do not prove the seller's result set is exhausted.
* **Three missing questions.** The simulated store also requires asking a question. Notice delivery alone cannot attest to that exchange. [limited](../../agent_v33.py#L10362), [charge_conflict](../../agent_v33.py#L10715), consent and disclosure must retain their own conditions.
* **Three conflicting authorizations.** A main `Yes!` and a second `Do not place this order yet.` arrive together while an end duty is also outstanding. The end-duty exception in I keeps the affirmative effective in all three field variants. Removing that exception alone already lost 28 completions in the [prior tests](../v34-plan/out/build-notices.json). Fix the route to a legal end together with the veto.

The [evidence comparison](out/evidence-boundary.json) tests two further restrictions on the recorded QIS decisions. Rejecting visible cheaper matches removes only three errors. Also requiring a single non-reply duty leaves 12 correct orders, three suboptimal and three missing a question. These are retrospective filters. For each of one, two and three lines the captured pre-gate request, parsed items, obligations, products, cart and related state have exactly the same digest across three simulated stores with different hidden requirements or unseen inventory. A deterministic rule using only that snapshot cannot disambiguate them. This is an existence proof for the constructed inputs. It does not show that live tools lack the missing information. Obtain additional authoritative observations or retain the existing veto. No runtime rule may consult a grader, task identity, sampled winner or hidden label.

### Why the older regression suite alone would have approved both

[QIV rows](out/QIV-rows.json) and [QIS rows](out/QIS-rows.json) preserve QI's digests across 131 families with 16,598 cases and eight with 857. Both also ran the [34 retained drivers for V](out/QIV-legacy.json) and [for S](out/QIS-legacy.json), [25 controls for V](out/QIV-controls.json) and [for S](out/QIS-controls.json), 445 peer and 135 team comparisons. In the scripted cost test both use 294 requests and USD 0.0441, identical to QI. Median CPU and elapsed deltas versus v33 were +0.5184 and +3.8359 ms for QIV, +0.0497 and +0.9219 ms for QIS. At 899,887 and 899,927 bytes they leave only 112 and 72 usable bytes. The earlier suite did not expose this interaction between unit, obligation and alternative product. The new adverse decisions rule out promotion even with adequate size and timing.

## Weaknesses beyond total disclosure

### Questions and the cost of the last contact

Count distinct final products on placed orders. The [observations](out/episodes.json) show the same concentration in two stores even before pooling them.

| World | Single-product passes / orders | Single procedure misses | Multiple-product passes / orders | Multiple procedure misses |
| --- | ---: | ---: | ---: | ---: |
| 1db6 | 6 / 8 | 1 | 2 / 19 | 14 |
| 8526 | 1 / 3 | 0 | 0 / 19 | 18 |
| e516 | 3 / 7 | 2 | 0 / 1 | 1 |
| Total | 10 / 18 | 3 | 2 / 39 | 33 |

Sixteen of the 33 misses occur on tasks that someone passed, 17 on tasks with no released pass. The [other complete traces](out/market.json) show two successes and 17 procedure misses in train's 25 multi-product orders, 13 and 69 in SPAIN's 91. This association survives removal of e516. Complexity, hidden procedures and the decision to order all select the sample. The verdict does not identify a particular missing step.

The two `t-0024ce0568` attempts show the same final three products and the same 45,725 US cents declaration. Both customers struggled with the first question. The successful exchange elicited an upper bound of 400 watts. The other bundled plug, woofer and power, received a request to separate them, then moved to the total and missed procedure. It is a useful diagnostic pair with different validators. The [dialogue scan](out/dialogue.json) flags 25 of 180 attempts for possible requests to separate questions. Fourteen show no later non-total question, including two passes. Only two of 33 multi-product procedure misses match this language. The scan can miss paraphrases or match unrelated words.

[Earlier winners](../../../../notes/race52-57-main-Codex/README-Codex.md) show 121 such lexical signals across 1,080 selected histories. None used the exact compound template. Race 55 has 47 matching `US cents` and two `cents` notices, Race 57 has 24 and one. These are selected competitors in different tasks and stores. The counts measure exposure to the words only. Do not copy their wording or use them as a control group for a predicted gain.

* [interview](../../agent_v33.py#L7658) and [ask_next](../../agent_v33.py#L7935) consume available contacts. [finish_ask](../../agent_v33.py#L7818) depends on the interpreted response, [take_heard](../../agent_v33.py#L14625) and the effective [settle](../../agent_v33.py#L16659) override. A recognized crowded question with no new fact calls [lists_off](../../agent_v33.py#L7862), queues the first unused label and retains at most one more. [hr_settle_single](../../agent_v33.py#L16679) may invoke [hr_follow_second](../../agent_v33.py#L16695) after an uninformative single reply. In the example order, plug can take the first opportunity and woofer the next. Power is not guaranteed. If crowding goes undetected, short lists can be marked used with no learned value.
* In [64 controlled cases](out/questions.json), the hearing result is injected, so this measures dispatch conditional on interpretation. In all 32 flagged cases the first label is queued, 16 have room to send it, and none of the other 32 queues an immediate retry. QI and QIS agree with v33. Forcing the [reserved](../../agent_v33.py#L1939) count to zero causes six new shortages. The ordinary allowance subtracts used and held contacts and the larger of order and end requirements. A queued retry and an actually delivered answer are different states.
* **Next experiment.** Maintain read-only per-item evidence of a required question, delivery, usable answer, refusal and later correction. Distinguish an optional preference from a condition for ordering. Rank a proven missing requirement ahead of an optional field while preserving shown choices and the useful answer to another field. Run unchanged, reordered and single-question alternatives against the same budgets. Compare actual later delivery, answer extraction, eligibility, approval and end action. Reject any newly missing duty, substituted approval, repeated settled question, extra unbudgeted contact or lost valid completion. No general expansion of the follow-up queue is selected.

### Catalog evidence, cart edits and preservation of valid retries

| Input source | Observable boundary | What it can and cannot explain |
| --- | --- | --- |
| 8526 | 41 of 60 attempts have references. Of 27 declines before a write, 20 have references. Another 17 reference-bearing attempts place an order. | Test reference resolution before cart construction. Reference exposure itself cannot explain all refusals. Only seven of 30 tasks saw any public pass. |
| 1db6 and e516 | 25 and 28 attempts respectively have references. The three stores together account for 94 of 180. | Trace the first unresolved pointer, page or changed stock separately from the last cart action. |
| [v26 paired history](../v26-eval/paired.csv) | Across races 52 through 57 the mismatch counts are 14, 8, 20, 17, 15, 15. Empty carts total 3, 9, 6, 11, 4, 11 by race. | Mismatches and empty carts together account for 133 of 164 missed purchases, present in every race. They are historical simulation outcomes, with no direct task mapping to Race 58. |

1. [shop_note](../../agent_v33.py#L9123) extracts reference evidence. [note_match](../../agent_v33.py#L9170), [note_fit](../../agent_v33.py#L9239) and [note_pick](../../agent_v33.py#L9295) bind a pointer to a product and store. [follow_room](../../agent_v33.py#L9485), [reopen_note](../../agent_v33.py#L9724) and [follow_chains](../../agent_v33.py#L10042) compete with checkout for steps. Test cross-store names, two equal labels, cycles, unavailable tools and stale targets. Record the first loss of unique identity. Set a read ceiling before opening anything and preserve the ability to finish.
2. [category_key](../../agent_v33.py#L3334), [line_owners](../../agent_v33.py#L10932) and [basket_owners](../../agent_v33.py#L11283) need a unique request-line binding. Test shared brands, overlapping names, short codes, truncated aisles and a unique direct category independently. An unowned multi-product basket cannot inherit the single-line shortcut. Require the exact quantity, option, requested attribute, fees and remaining budget at every transition.
3. [rows_to_open](../../agent_v33.py#L7556) and [hunt_cheaper](../../agent_v33.py#L6457) control observation. [cheaper_read](../../agent_v33.py#L10954), [cheaper_fits](../../agent_v33.py#L10967) and [hr_cheaper_seen](../../agent_v33.py#L16049) cannot infer that an unseen item is ineligible. In the [earlier audit](../v34-plan/out/chosen-audit-recovery.json), 74 of 89 mismatches and 33 of 44 empty carts have unresolved cheaper alternatives. Attribute evidence is missing in 303 of 304 and 130 of 134 relevant details. Allowing zero, one or two further comparisons leaves seven strict correct proposals in each group at every allowance. Establish source completeness and availability before widening reads.
4. Only after these read-only checks can [hr_swap_ok](../../agent_v33.py#L15565) and [hr_sold_swap](../../agent_v33.py#L16067) safely support an edit experiment. First addition, partial replacement, stock fallback and removal have different failure costs. Require adequate temporary budget, reversible action order, fresh reconciliation of every changed line and new notice or authorization where needed. Recheck denied payments, reservations and effectful exits separately. Preserve all 17 historically credited payment retries, ten after edits and seven with unchanged lines.
5. The other 31 historical misses divide into 20 matching ready carts and 11 lacking approval. Of the 20, a forced terminal test succeeds ten times, leaves eight duties and fails ownership or verification twice. Four of the 11 have a useful send. Only one of the seven exhausted cases is ready before the final contact. Investigate actual routing, end duties and prior information collection independently. An injected terminal action or customer contact does not prove a recoverable live task.

## Acceptance and rollback

Use the [implementation sequence](../../update-plan-agent-v34-2026-12-19.md) for Q and I. For a future recovery candidate, first make the additional observation available in a controlled environment and test the same task with and without it. Measure the first divergent action, both correct and wrong purchases, justified declines, unmet duties, duplicate effects, messages, requests, simulated cost and time. Freeze fresh cases after fixing the candidate hash. Retain all original positive outcomes and require at least one independently verified recovery without any new adverse action per family. Paired worlds with indistinguishable evidence must stay closed until the distinguishing information is available. If only the notice logic passes, retain it as an offline experiment and remove its order effect. If a candidate changes a shared parser, rerun consent, limits, cancellation and money controls before any combination.

The [reproduction instructions](replay.md) distinguish the read-only audit from regeneration. Per-arm row files use baseline rows plus variant overrides. The earlier real histories stop being evidence at the first changed request. All new actions took place in controlled local fixtures. There was no live evaluation, submission or change to the checked-in agent.
