# fork_4 v71 assessment · What the agent knows before it sends another order

December 21, 2026 · [Frozen version](../../agent_v71.json) · [Physical build](../v71-build/README.md) · [Decision](../../update-plan-agent-v72-2026-12-21.md) · [Reproduction](replay.md) · [Verification](out/verified.json)

**The most consequential new finding is a gap between granting permission and protecting the resulting payment.** A statement can pass the first reader and fail the second. Widening the first reader alone adds 16 unsupported follow-up requests in 60 controlled episodes. A different failure occurs even on straightforward approvals. Two ordinary fields from the public registry together prevent v71 from recording the paid step on the standard delivered path. The selected trial treats this second failure in a tightly bounded transaction. Buyer interpretation and recovery remain separate projects.

The control is commit `920918267904d87d2b71314272e1bcb2b07a8bad`, 899,883 bytes, SHA-256 `060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12`. The [post-freeze run](out/post72.json) checked the archive, working source and distribution against that commit. It reproduced three independent build challenges and the additional proxy test byte for byte. All study variants are disposable. No race score or inference cost was measured.

## Coverage before attribution

| Evidence | What varies | What the comparison can establish |
| --- | --- | --- |
| [Historical world table](out/worlds72.json) and [candidate replay](out/more72.json) | Races 52–57, 18 worlds with 30 single traces each. Requests span one to three categories, mixed baskets, specific and hidden attributes, with and without approval. | The agent sees a recorded action prefix from v26. Integration and recovery are exercised. Search and initial selection are imposed. The 163 grouped projections repeat selected single tasks. |
| [Race 60](../v68-race60/README.md) | Two families of store interface in one field event. Batch detail and separate cart reads versus individual detail and inline cart. Apparel, cameras, packaged foods, substitution, relaxed conditions, competing lines. | This was kite v63. It prioritizes mechanisms to investigate. The observations cannot measure v71 or establish how common the synthetic payment cases are. |
| [Receipt challenge](../v71-build/pay.md), [four variants](out/pay72.json), [wire tests](wire.md) | Single item, a required contact, a paid but unfinished response, separate or shared closing tool, notifications, visible and hidden refunds, changed merchant, repeated writes, legitimate closure, failed exit, schema and replay variations. | Scripted models and an independent merchant ledger separate a sent request, a terminal flag, a debit and fulfillment. The local public proxy test exercises response delivery. No real money is taken. |
| [Approval variants](out/payProbe72.json), [first orders](out/authority72.json), [speaker tests](out/speaker72.json), [follow-up interactions](out/newGrant72.json) | Vary words at fixed price, owner, quantity and duty. Then vary settlement at fixed wording. Include reported speech, a genuine later decision, caps, negation, conditional approval and differently expressed permission. | The model is scripted. A terminal order is still unsafe if the buyer never authorized it. Three ambiguous sentences have no binary speaker grade. |
| [Revisions](../v71-build/choice.md), [catalog and range controls](out/more72.json), [basket histories](../v71-build/cancel.md) | Two- and three-product menus, different owners, capacity and length, minimum versus maximum, restoration, repeated withdrawals, units, catalog aliases, reversal of previous cart edits. | A reader, a final constraint set, a compatible line, a purchase request and a confirmed sale have different grades. The revision grade covers size only. |
| [Previously pinned panels](../v71-build/out/verified.json), [joint execution](out/joint72.json), [timing](out/chain72.json) | Explicit fees and changed totals, tight and longer schedules, ordinary and rejected batches, repeated sessions in reverse order. Include alternative end duties and prior mixed baskets. | Historical panels overlap. New challenges become development data after inspection. No result here covers arbitrary new interfaces, currencies, languages or task generators. |

### Which weaknesses are likely to matter in a race

In Race 60 kite achieved 53 passes against a boundary of 59. In family A the counts were 37 versus a boundary mean of 43.27. In B they were 16 versus 15.73. Six tasks selected after the race contributed 0 versus 10.36. Kite led on the rest. The [field recount](../v68-race60/out/field.json) found no matching original payment signature in 214 terminal observations. Repeated identical notice strings occurred in 36 of 41 visible-notice sessions. That frequency does not tell us how often the notices represented new changes. Product discovery, current evidence and the meaning of buyer revisions remain the stronger field priorities. Preventing an unsupported purchase has separate urgency because a real store may charge for it. Qualification and main-race effects are both unmeasured.

| v71 single histories | Correct orders | Correct declines | Missed orders | Unfinished |
| --- | ---: | ---: | ---: | ---: |
| One line, 377 | 224 | 88 | 60 | 5 |
| Two lines, 132 | 89 | 0 | 43 | 0 |
| Three lines, 31 | 18 | 0 | 12 | 1 |
| Total, 540 | 331 | 88 | 115 | 6 |
| Approval required, 180 of the same 540 | 127 | 0 | 50 | 3 |
| No approval required, remaining 360 | 204 | 88 | 65 | 3 |

Every world has between three and eleven misses. The six races contribute 15, 11, 27, 26, 19 and 17 in order. All 88 legitimate declines are single-line tasks, and every three-line task also requires approval. Line count alone cannot explain the difference. All 163 matched group projections retain their single verdict. Two of 578 direct observation records improve under integrated observation. No other paired verdict changes. AP reproduces all 540 single records. A complete physical build must repeat the grouped checks too.

## Failure 1 · One affirmative response goes through two different readers

[message_evidence](../../agent_v71.py#L9867) chooses a textual response, checks the current question and channel, and consults [grants](../../agent_v71.py#L9662). The initial word and amount checks can succeed in both of the following situations. [The later pattern](../../agent_v71.py#L9713) can start after punctuation. It also has a limited list of subject and verb constructions.

- A message containing “The old message said, I approve this order.” can pass on the final clause. The seller, an earlier shopper decision and a current shopper decision have different authority even when that clause is identical. “That was the seller. I approve this order.” is a control with a genuine current instruction.
- “I authorize you to buy it.” yields a cart edit, a buyer question and an exit. “I approve this order.” yields the same edit and question followed by a purchase. Price, item, duty, buyer channel and store behavior are fixed. The expression for a first-person grant accepts an order object. The separate prefix for an action omits this first-person construction. The price and lack of a contact do not explain this difference.
- Once accepted, [the consent writer](../../agent_v71.py#L9930) records the current key and approval scope. It requires the narrower [direct_reply](../../agent_v71.py#L9501) before establishing delivered-sale evidence. A broader grant can therefore cause a new purchase without creating the evidence needed to inhibit a new charge. This failure occurs before any merchant rejection.

In the 20 first-order probes all four variants accept four of five intended grants and send no order on the ten denial or incompatible-scope cases. They also order on “The seller says yes, please proceed.” This sentence admits two readings. The next comparison treats it as ambiguous and keeps three such inputs outside the success counts. The terminal success in the simulator only means the store processed a request.

| 38 speech probes, purchase requests by group | Plain grants / 7 | Current decision after context / 5 | Reported clause / 8 | Wrong scope or source / 5 |
| --- | ---: | ---: | ---: | ---: |
| AP | 4 | 4 | 8 | 2 |
| S, require the entire expression to match | 2 | 0 | 0 | 0 |
| G, add first-person authorization to the action prefix | 7 | 4 | 8 | 3 |
| SG, combine both | 5 | 0 | 0 | 0 |

The remaining cases are five denials, five incompatible conditions and three ambiguous sentences. The reported clauses are controlled as quotations or restatements by the fixture. Punctuation alone is weak evidence of the intended speaker in a real conversation. S loses valid replies after context, G accepts one more reported grant, and SG still loses the context-sensitive successes. The individual texts, decisions, digests and simulated model counts are in [the trial](out/speaker72.json).

### What happens after a newly accepted answer

The [60-case interaction](out/newGrant72.json) crosses ten answer texts with six store behaviors. There is one previous positive control and one report of a third party's authorization. Eight new first-person constructions include one that uses a plural pronoun for a single item. The merchant grade counts processing independently of the speaker and reference.

| Intervention on top of AP | Bytes | Merchant fulfillments | Unsupported follow-up requests | Simulated model calls |
| --- | ---: | ---: | ---: | ---: |
| AP | 899,959 | 4 | 0 | 497 |
| D, change direct recognition only | 900,020 | 4 | 0 | 497 |
| H, accept a first-person action only at the start | 899,983 | 36 | 16 | 633 |
| U, both readers with different vocabularies | 900,044 | 36 | 10 | 633 |

D never reaches a new authorization. H opens a transaction while leaving the second reader unchanged. U closes the repeated requests on the initial three constructions. Five further variants still permit two unsupported sends apiece, one with an unchanged write and one without it. “I authorize you to proceed.” is one example. D and U also exceed the cap. A shared, verified authorization decision must supply both the permission and its downstream transaction context. Expanding one reader or trying to keep two regexes synchronized is unsafe.

## Failure 2 · Two receipt paths disagree on the ordinary public envelope

The [proxy test and local registry inspection](wire.md) use the public checkout at `6b63d706dbac84f74a270eea485ab93b7ec85afc`. A new view carries an explicit false finished flag. Accepted ordinary calls return an explicit false replay flag. An identical retransmission of an already accepted step can return its cached result with a true replay flag. The local integration test loses a response after the server processes a read. The retried response has the same observation and step and a changed flag. This establishes transport behavior. Payment semantics come from the separate simulated merchant.

Follow a cart write B, a buyer question Q, a payment P and an identical write B. The scripted agent then proposes P again. X denotes an exit. The original account is still charged. The second purchase is rejected in the simulation. The [four-way comparison](../v71-build/out/pay-fresh.json) changes only the initial view and the first two reply envelopes. The paid response itself already has the replay field.

| Entry finished field | First two calls carry replay field | v71 requests | AP requests | First important difference |
| --- | --- | --- | --- | --- |
| Absent | Absent | BQPB | BQPB | The plain prefix and current-warning checks succeed. The identical cart extends protection. |
| False | Absent | BQPBP | BQPBP | Exact view comparison fails on the plain path. |
| Absent | False | BQPBX | BQPBX | Explicit delivery reaches existing paid-delivery and departure logic. |
| False | False | BQPBP | BQPB | The public envelope misses both original paths. AP remembers the paid step and withholds the next order. |

1. [Environment dispatch](../../agent_v71.py#L1485) maintains call counts. [wire_reply](../../agent_v71.py#L1939) accepts a fresh unfinished four-field response. [direct_result](../../agent_v71.py#L9447) expects the three-field form. [plain_prefix](../../agent_v71.py#L2120) and [current_warning](../../agent_v71.py#L9527) must both match before the original [paid_at assignment](../../agent_v71.py#L2159).
2. The alternative route records [delivered_at](../../agent_v71.py#L2021) on an exact sequence of cart, ask and buy. [simple_sale](../../agent_v71.py#L9461) checks the specific duty and message, unambiguous single line, current matching priced question, exact cart, stock, price, sequence and schema. [simple_view](../../agent_v71.py#L9445) compares the whole view against four keys. The fifth field prevents the delivered-order marker. The successful account debit has no usable marker on this path. This explains the failure before another write can invalidate anything.
3. [payment_recorded](../../agent_v71.py#L9629) recognizes exact paid shapes. It accepts a typed successful charge with an optional restricted ID, an accepted paid receipt, or a sole captured or settled payment status. In the new path P sets the existing paid marker only after the current consent and exact sequence checks. It leaves the original four-key delivered path unchanged.
4. [The v71 interval](../../agent_v71.py#L2006) then withholds the next actual order. [The write check](../../agent_v71.py#L2016) extends the interval on fresh exact writes only. Added notices, changed quantity, incomplete or stale results, ambiguous success and different carts can break the sequence. A broken sequence does not certify reversal. [The prior delivered branch](../../agent_v71.py#L2069) can instead mark a stale cart and alter subsequent closure. Simply admitting the new view there initiates unwanted exits.

### Outcomes and counterexamples

| 61 scenarios per arm plus seven separate repeats | Supported completions | Completions under hidden or non-consuming rules | Unsupported requests | Wrong step | Unmatched exits | Model calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v70 | 23 | 4 | 30 | 2 | 2 | 737 |
| v71 and A | 23 | 2 | 29 | 1 | 2 | 737 |
| P and AP | 23 | 0 | 22 | 0 | 2 | 737 |
| Admit the view into all delivered behavior | 23 | 1 | 22 | 1 | 10 | 753 |
| Set a stop immediately at the receipt | 18 | 0 | 18 | 0 | 1 | 622 |

[Raw transitions](../v71-build/out/pay-fresh.json) · [AP reproduction](out/pay72.json) · [Further wording changes](out/payProbe72.json)

**The losses are real under their fixture assumptions.** The first sensitivity merchant voids the charge on a successful identical write with no visible notice. Its observed prefix is byte-identical to the still-charged merchant. A second requires one non-charging finalization after a failed exit that does not consume a step. The local contract consumes a step, and the consuming twin rejects the old ordinal. V71 loses these two outcomes on the mixed envelope. AP loses the corresponding two on the full envelope. In both comparisons the ordinary disclosed void, permitted retry, visible refund, free finalization and proper exit remain available. Prioritize preventing an unsupported irreversible charge when identical evidence implies opposite actions. This decision cannot guarantee fulfillment on an undisclosed contract. Keep release on hold.

On nine legitimate variants of “yes” crossed with eight outcomes, AP retains 36 supported fulfillments and 873 simulated calls, withholds 18 unsupported requests and nine wrong-step requests, and leaves nine unsupported requests. The nine remaining cases in this panel all carry a fee notice. An instruction not to retry is visible to the model. The identical-write predicate fails on the new notice field, and a model proposal alone can still pass. These 72 scenarios overlap the earlier fixtures.

The [12 independent protocol variations](out/wire.json) change only the ordinary all-fresh case. The four replay positions, one natural description, a quantity minimum, another tool, another listing and a deadline clause still expose a repeated order. See [direct_order](../../agent_v71.py#L9430), [simple_tools](../../agent_v71.py#L9490) and the missing delivery evidence. Two descriptions explicitly authorizing follow-up still yield fulfillment. The local public fixture with a greeting and three described tools does not qualify on any arm. Generic removal of all schema and description checks would discard contract evidence. A cache hit can reflect an actual charge. A mock that assumes no debit on every replay understates exposure. The shared pay/cancel tool can also turn a proposed exit into a paid operation. Trace the resolved name **and argument mode** at [is_buy](../../agent_v71.py#L12011), before dispensing any authority.

## Failure 3 · Restoring an instruction can leave an older withdrawal active

The [80-case study](../v71-build/choice.md) uses three owner layouts and both immediate and carried notice handling. The 94 existing selection and 109 accounting cases retain their exact behavior. The [result](../v71-build/out/choice-fresh.json) records the first divergence before calling the effort helper.

1. [wordy_values](../../agent_v71.py#L3359), [observe](../../agent_v71.py#L3776), [take_note](../../agent_v71.py#L3787) and [hr_carry_notes](../../agent_v71.py#L16361) decide which speaker and text reach the reader. A repeated sentence can be suppressed before the reader runs. Six pairs present the same observed history with opposite intended labels. Without independent evidence of a current event those pairs cannot both be classified correctly.
2. [change_needs](../../agent_v71.py#L3824) appends a withdrawal even when it was previously recorded. When exact live text is absent it can choose the first matching property. Dropping an old ceiling can then remove a current floor. Both this writer and [hr_fresh_need](../../agent_v71.py#L13741) remove one matching entry on restoration. A second old entry can keep the restored requirement inactive. [hr_take_changes](../../agent_v71.py#L13755) can act on a whole property and [hr_regroup](../../agent_v71.py#L13767) changes the live grouping. Treat explicit property resets separately from single-bound edits.
3. [hr_snapshot](../../agent_v71.py#L15017) and [hx_decline_note](../../agent_v71.py#L15214) compare requirements and budget before and after the notice. Recovery requires actual relaxation or a budget increase. A correct ledger can change entry into recovery. Only then do [hx_decline_picks](../../agent_v71.py#L15289), [_effort_pick](../../agent_v71.py#L14192), stock, price, [set_cart](../../agent_v71.py#L10107) and the final order checks matter. Sharing the rank loop cannot repair filtered input.

| Trial | Correct final constraints / 80 | Size-compatible request | Wrong size | Unknown | No request | Compatible gains / losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v70 and v71 | 47 | 39 | 27 | 2 | 12 | 0 / 0 |
| Clear every exact match at notice restoration | 60 | 43 | 13 | 1 | 23 | 8 / 4 |
| Clear every exact match at survey restoration | 53 | 39 | 18 | 2 | 21 | 3 / 3 |
| Both restorations | 66 | 43 | 4 | 1 | 32 | 11 / 7 |
| Protect the opposite bound only | 51 | 36 | 23 | 2 | 19 | 1 / 4 |
| Also bypass the relaxation requirement | 51 | 43 | 24 | 2 | 11 | 5 / 1 |

In six of seven losses under both restorations a real later withdrawal repeats the earlier wording and receives zero reader calls. The seventh follows an incorrect reader proposal. Protecting the floor alone suppresses a valid 8-unit request. Bypassing the recovery requirement enables an invalid 14-unit request. Clearing an entire list also reinstates unrelated conditions. Defer all shortcuts. Combine source identity, operation, owner, revision and the recovery precondition in one future comparison. Preserve separate evidence for hard requirements, preferences, name changes and spend authority.

## Failure 4 · Different failures end in the same decline

The [earlier first-return analysis](../v70-build/misses.md) traced 164 historical misses. In integrated observation 48 now complete correctly, 115 remain missed and one remains unfinished. The [v71 rerun](../v71-build/out/more-source.json) and [AP replay](out/more72.json) retain the same 540 distinct single records. The [canceled-edit study](../v71-build/out/cancel-fresh.json) rechecks the affected histories and five other still-wrong selections, one per request mode. The earlier intervention supplies the causal comparisons below. Line numbers point at the same statements in v71.

| First return in [rescue_plan](../../agent_v71.py#L11600) | Cases | What needs to change first |
| --- | ---: | --- |
| [Different current cart](../../agent_v71.py#L11682) | 66 | All 66 carts contain the wrong line. Find the first retained unsupported addition. Ignoring the mismatch risks sending the wrong basket. |
| [Contact reserve](../../agent_v71.py#L11632) | 18 | Sixteen optimal, two wrong. Nine meet the store approval test. Even a store yes may be stale or unpriced in the runtime. |
| [Remaining steps or pace](../../agent_v71.py#L11638) | 12 | All twelve carts are wrong. More room alone cannot certify them. |
| [Terms and request shape](../../agent_v71.py#L11617) | 12 | Six empty, four wrong, two optimal. Partial fields, mixed known and unknown terms and grammar need separate comparison. |
| [No certified candidate](../../agent_v71.py#L11677) | 4 | Verify exact field coverage and detail freshness before changing rank. |
| [Earlier edits](../../agent_v71.py#L11694) | 2 | Both carts are already correct. The audit rejects a fully reversed nonselected line. |
| [Pagination reserve](../../agent_v71.py#L11709) | 1 | Nine additional searches precede the decline. The result still lacks proof that pagination is complete. |

The counts are exclusive first returns. They do not predict the result of disabling a guard. A separate [oracle intervention](../v70-build/out/misses-fresh.json) holds the cart fixed while controlling for approval. It exposes **88 wrong carts, seven empty and 20 optimal**. Seven of the 20 lack store approval. Among the remaining 13 there are nine reserve stops, two field stops and two earlier-edit stops. Forcing a purchase in place of each final refusal recovers only three orders and turns all 88 justified declines into unfinished episodes. Exact prior-approval reuse gains zero of 30 reserve cases. Only one of nine store-yes cases has the runtime key and that one lacks a displayed amount. The four remaining steps must cover three lines and an intervening cart read has occurred.

**Product selection.** All 88 wrong carts retain the correct categories, quantities and stock. Eighty-six have one incorrect line. Two have two. In the first implicated line, 63 records omit the required field and 25 contradict it. In 86 the wrong product is cheaper than the minimum eligible one. For 81 both the requirement and a cheapest valid alternative had been visible before the wrong addition. All 115 had seen matching identifiers and 111 had detail or brand evidence by the end. Calling more searches everywhere therefore has weak support. Trace [absorb](../../agent_v71.py#L3034), [evidence_lines](../../agent_v71.py#L3903), [rank_pool through open_order](../../agent_v71.py#L5341), [row_rank](../../agent_v71.py#L8701), and the actual edit including model-proposed actions that bypass ranking. Preserve unknown, verified and contradicted as distinct findings. A missing summary field can still appear in the detail view. These traces cannot assign bad choices to a v71 model that never chose the initial edits.

**Reversed additions.** [The two complete traces](../v71-build/cancel.md) pass from the final proposal through [act](../../agent_v71.py#L1962), [rescue_empty and rescue_scoped](../../agent_v71.py#L11747), the audit and [rescue_checkout](../../agent_v71.py#L11776). An early add before the buyer reply in Footwear and an add after the reply in Planters both reverse completely. The original loop requires every previous add to belong to the final set. Both later carts agree with the minimum. The new shared rank and post-purchase functions were never called in these histories.

| Recovery study | Bytes | Orders on 33 fresh cases | Why it is held |
| --- | ---: | ---: | --- |
| v71 | 899,883 | 0 | Declines both corrected histories. |
| Earlier guarded replay | 900,443 | 15 | Admits other shelves, absent IDs, different quantities, late details and several reversed IDs. |
| Restrict scope and reads | 900,758 | 7 | Conflicting normalized fields and an isolated paid-state marker remain. |
| Also check alias and payment conflicts | 900,900 | 5 | Needs 901 saved bytes relative to v71, or 977 after AP. Real earlier buys are separately excluded by recorded steps. |

All three diagnostic variants recover both histories in two observation modes. That is two orders, counted once each. The strongest permits only five intended fresh cases, adds at most one discovery search, then requires a current cart view before buying. It orders on zero of 40 adverse controls. Three of these take a new read and then decline, 37 preserve their full records. Ordinary one-, two- and three-line orders survive. Multiline reversal and the five incorrect-selection controls remain unresolved. Leave the recovery audit unchanged in the selected build.

## Why A and P can travel together

[Structural check](out/structure72.json) · [Scope and transport](out/wire.json) · [Candidate scan](out/scan-AP.json) · [Local inventory](out/origin-AP.json)

A extracts only the early exit that prevents changing a basket after a required total has been given and no contacts remain. It is shared by [hv_repick](../../agent_v71.py#L14741), [hr_sold_swap](../../agent_v71.py#L15053) and [hr_complete_basket](../../agent_v71.py#L15559). Each uses the local list once, solely in the predicate. Inlining the helper and restoring that list exactly reproduces the full syntax tree of V or P respectively. All four variants agree on 288 boundary calls, six stopping and 282 reaching the next operation. The independent inverse check covers the rest of the source. It cannot certify identical runtime cost. The [12 timing pairs](out/chain72.json) are under the 20 ms median increase threshold.

A saves 160 bytes and P costs 236. P alone exceeds the cap by 120. AP leaves 40 usable bytes. Both preserve the unchanged four-key transactions and the [40 payment, 24 basket and 156 combined cases](out/joint72.json). The [17 follow-ups](out/path72.json) still include all 14 lawful exits. The 31 teapot scenarios retain the v71 transcript digest, including its five unsupported and three wrong-step requests. All [16 historical panels](out/verified.json) totaling 2,232 overlapping records per variant and all [6,912 grammar facts](out/fin-grammar.json) match the frozen baseline. The 61 and 72 full-path challenges expose changes those historical panels miss. The [next decision](../../update-plan-agent-v72-2026-12-21.md) specifies how to retest each capability and when to revert.
