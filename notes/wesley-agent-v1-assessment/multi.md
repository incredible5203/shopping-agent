# Independent assessment of Wesley's multi agent_v1 review

Assessment date: 2026-12-04. Assessment only; no miner repair is authorized by this task.

## Identity and method

The reviewed file is [miners/02_multi_optimizer/agent_v1.py](../../miners/02_multi_optimizer/agent_v1.py), **180,792 UTF-8 bytes**, SHA-256 **`012e17c8fa5d22ce8f978a4a2e7525d41c40156d316868a804aeb4771bd93044`**. It is byte-identical to the current implementation input. Source citations below refer to that exact snapshot, not an earlier round-four agent. The original [Wesley review](../../miners/02_multi_optimizer/REVIEW_Wesley_agent_v1.md) is unchanged.

I read `AGENTS.md` and independently exercised the reviewed current implementation. Wesley's `review5/*` and `v1-regression` scratch scripts are not committed, so **these are new reproductions and counterexamples, not a replay of P20–P29 or verification of their finish totals**. The runner imports ordinary private external-store fixtures, injects a scripted proxy, disables sockets, and executes no archived winner/control. All model outputs and tool results are local and scripted; no paid inference or network is used.

Reproduce from `private/oro`:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 notes/wesley-agent-v1-assessment/probe_multi.py
```

Evidence: [probe_multi.py](probe_multi.py), [probe_multi.json](probe_multi.json). **48 scenarios: 46 actual-entrypoint scenarios and 2 direct current-table proof-bound controls; 41 explicit assertions pass.** The JSON contains actions, messages, terminal status, relevant telemetry, pending proposals and repair payloads. Its `purchases` field records **purchase action dispatches**, including deliberately rejected attempts; it is not an independent success certificate. `finished` and the synthetic response determine the scenario's terminal outcome. Timing values from the two table controls are local observations, not live performance estimates.

These probes are deliberately different from Wesley's unavailable scripts. Different step totals do not establish that Wesley's stated totals are fabricated, and matching symptoms do not verify an unavailable fixture.

## High findings

### H1 — Confirmed, with distinct over-blocking and under-blocking causes

Source: `agent_v1.py:2025–2053,2077–2084,2138–2151,2611–2617`.

The harmless replies containing “but please be quick”, “if it is still in stock”, and “must be in stock” each stop after one approval message even when the scripted interpreter returns yes. `H1_0`–`H1_2` stop after four environment actions. The stock facts are actually true. The blanket lexical guard prevents the consent from being used without testing whether the added condition is already established. This is a demonstrated liveness limitation, not permission to ignore an unverified condition.

“Sounds great, why not? Go ahead.” also fails (`H1_3`), but its question mark enters the bounded factual-response/reapproval path and uses three messages in this fixture. It does **not** follow the same single-message exit as all the other examples. “Silently” should mean **without a terminal `blocked` reason**: `shopper_reply` telemetry is still emitted.

The converse safety problem is independently reproduced: `H1_4`, with “Yes, as long as it costs under 25 credits.” and a model that incorrectly returns yes without a typed revision, buys the 30-credit offer. The exact quotation check proves provenance, not that the whole reply was unconditional consent. `H1_5` blocks an actual cheaper-item condition, and ordinary `Yes.` succeeds (`H1_6`).

Accepted direction: preserve full reply conditions, test their scoped meaning against actual evidence, and use bounded fresh confirmation for unresolved approval. Do not blanket-accept all “but/if” replies or treat the counterquestion itself as consent.

### H2 — Confirmed for repeated ordered-meaning and parent-membership questions

Source: `agent_v1.py:1113–1149,1183–1231,1990–1995,2085–2091,2149–2151,2235–2288`.

`H2_numeric_meaning` asks the identical capacity question **24 times in 26 actions** under an explicitly declared 26-question allowance. The listing contains `20000mAh`, while the hard predicate is `ge 10000 mAh`. A shopper yes returns progress, but the meaning handler records an equality/difference relation only for `eq/ne`; it records no ordered verdict. The proposal ledger is populated only for unresolved answers, so the answered but ineffective proposition is repeatedly asked. A structured numeric value with an actual `mAh` unit succeeds without any question (`H2_numeric_structured_control`).

`H2_parent_membership` also repeats one identity question 24 times. `confirm_member` writes a record, but `member` returns unknown before consulting it whenever `offer.parent` is true. Shopper identity confirmation cannot turn a product-level parent into a purchasable SKU. The fixture explicitly marks the record as a parent; no purchasable child is invented.

Accepted direction: remember outcomes at their actual source/request/evidence scope; do not re-ask a proposition that cannot change verification. Select and verify a real child SKU rather than accepting a parent. An ordered answer can be retained as a scoped condition verdict, or a numeric label can be interpreted with source-backed operator/unit/component preservation. “Remember every proposal forever” would be too broad: changed evidence and a changed request must invalidate the old scope.

### H3 — Confirmed wrong purchase for the explanatory negative reply; NOT itself is sound

Source: `agent_v1.py:604–642,1161–1181,2087–2091,2272–2288`.

`H3_negated_explanation` independently buys `a`, the Tritan product, for the explicit request **not plastic**. The compiled tree is `not(atom material eq plastic)`. The question asks whether Tritan satisfies “your condition eq plastic”, without exposing that this atom is nested under NOT. The actual shopper says: “No, that doesn't satisfy it - Tritan is a plastic and I said no plastic.” A no-only extraction is recorded as *different from plastic*, then the enclosing NOT passes. The full reply explicitly says the opposite fact; its first word is not sufficient evidence for that atom relation.

Two counterexamples locate the defect precisely. With a neutral atom answer yes for Tritan-is-plastic and no for steel-is-plastic, the same NOT tree buys steel (`H3_negated_neutral_yes`). With the flat whole-condition `material ne plastic`, a no for Tritan and yes for steel also buys steel (`H3_flat_ne`). Thus the Boolean evaluator is not generally reversing negative conditions. The defect is the ambiguous question/answer proposition and the loss of the reply's factual explanation.

Accepted direction: ask the atomic fact neutrally and explicitly, then apply polarity in the table; alternatively store a verdict for the exact full condition. Preserve component, operator, reference and unit, and reject contradictory extraction. Do not “fix” this by flipping every answer under NOT or by converting soft preferences into passing eligibility branches (`agent_v1.py:505–510,628–635`).

### H4 — Partially supported: alphabetical generation is real; undisclosed-need recall is not a proven hard-condition failure

Source: `agent_v1.py:2345–2384`.

The first newly generated field is indeed selected by `sorted(fields-explicit)` at line 2364. Only one new hint is generated per pass. The later hint sorter at line 2373 already ranks outstanding hints by observed value distinctions, but it cannot rank fields that were never proposed. This distinction matters: the implementation has some discriminative ranking, but its **generation bottleneck** remains alphabetical.

`H4_hidden_sugar`, with three messages including required approval, asks brand and caffeine and buys sugar-containing `a`; the hidden sugar need is disclosed by the synthetic shopper **only if sugar is asked**. `H4_hidden_brand`, with the same candidates/budget and a need disclosed on the first field, buys the requested brand `b`. These establish sensitivity to field order and the limited message allowance. They do not establish a hidden-need detection rate or live loss frequency.

The undisclosed sugar need was not an explicit initial or later received instruction in the failing trace. Calling this a violation of an already-known hard rule is therefore incorrect. It can still be a hidden-need/task-success failure in a grader that assigns such a latent need. Better ranking or a carefully structured multi-field question is a reasonable refinement, but no fixed field order can guarantee discovery of an unknown shopper need. Partial answers must leave unaddressed fields unresolved; approval messages and finishing reserve remain protected. The “6–12 steps” concern is a reserve/coverage tradeoff, not proof that optional questioning should displace required terminal work.

### H5 — Partially supported: unresolvable confirmations are real; unsupported updates must remain blocking

Source: `agent_v1.py:1544–1664,1675–1683,2038–2049,2092–2106,2208–2240`.

`H5_title_only_new_need` starts with actual material observations and a title containing “dishwasher-safe”. The shopper introduces that hard need during a material question. A typed new predicate names a field that no record exposes. The agent asks one confirmation, receives yes, then stops with **unresolved request revisions** after six actions. Confirmation cannot create the missing field/evidence, and replaying the same typed update fails again. The prompt shows a Python dict and `None` for the unavailable prior requirement. This confirms a useful recovery/communication gap.

However, three different cases must not be conflated:

- A title/description-backed need could be grounded through actual quoted listing text with a correctly scoped semantic binding; the current add path requires an observed attribute field and cannot do that generally.
- Removing one OR branch without a revised formula is deliberately unresolved. A yes cannot decide whether the shopper means to require the other branch or to drop the whole disjunction. Existing positive/negative entrypoint tests in `tests/test_multi_semantic_update.py:346–390` cover conjunct removal and explicit remaining OR formulas.
- A malformed revision row is not a valid new instruction representation. It must be repaired or clarified rather than silently omitted from an atomic patch.

Accepted direction: carry a recoverable missing-binding/schema reason, ask a question that can actually resolve it, and display the intended change plainly. **Reject** the proposal to delete all pending entries that confirmation cannot resolve. Deleting a newly expressed hard need would permit an invalid purchase. Safe exhaustion may remain unfinished.

### H6 — Partially supported, with separate cart, record and reply contracts

**H6(a): confirmed recorded compatibility gap; conditional compiler omission is a separate issue.** Source: `agent_v1.py:732–741,897–916,2302–2343,2588–2592`.

The recorded TF6 interface really has `add_to_cart(product_id,sku)` without quantity and `inspect_cart` rows without quantity. Evidence is not merely a synthetic schema: in `../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json`, `/episode/call_trace/3` (turn 4, call ID `718d027db80a468895d35fcbc5fbbc2c-turn-4-1`) adds the red variant and reports stockout while it remains in the cart; `/episode/call_trace/7` (turn 8, `...-turn-8-1`) returns two cart records with `product_id`, `sku`, `currency`, `price_at_add` and no quantity. The successful one-variant order is `/episode/call_trace/13`, turn 14. Tool descriptions and schemas are under `/episode/bootstrap/policy_view/tools`.

The source admits missing row quantity only when the actual cart description explicitly says **each row is one unit**. TF6's description is merely “Inspect the current cart.” `H6_no_quantity_cart_True` independently reaches the same blocked cart-establishment behavior with coherent one-unit selection and missing row quantities. This is a real compatibility limitation with the observed representation.

`H6_no_quantity_cart_False` also shows that if the compiled contract incorrectly omits `requires_cart`, the agent dispatches an order without adding the variant, despite a description requiring cart presence. Our external simulator enforces that prerequisite and rejects the action; it does **not** claim a successful real order was placed. The defect class is failure to carry/validate a material tool precondition from the description, contingent on that compiler omission.

The suggested remedy must not assume that every quantity-less add increments quantity. No quantity argument alone does not distinguish set membership, one-unit add, duplicate rejection or replacement semantics. Support the actual one-variant/unit contract, observed cart identities, and applicable order semantics; retain quantity/stock/physical-cart safety for other interfaces.

**H6(b): confirmed full-record search/offer scheduling gap, but bare IDs do not prove eligibility.** Source: `agent_v1.py:798–807,835–871,2169–2188,2559–2575`.

`H6_search_only_True` supplies actual full records, including current stock, price, currency and attributes, but no detail tool. Search records remain unopened and the run cannot finish. `offer` is a declared role and ingestion supports it, yet no scheduler calls `table.action('offer')`; `available_detail` only selects `detail`. A full/current authoritative record contract therefore needs a supported acquisition route.

`H6_search_only_False` confirms bare-string IDs are skipped. This is a representation limitation, but a bare identifier alone is not stock, cost, variant or product-meaning evidence. The public `subnet/tests/world_pack_fixture.py:1–14,30–65,85–93` is a hand-written validator smoke fixture: `find` returns IDs, its catalog has only IDs/titles, and its answer mapping is task-specific. It is evidence that such tool shapes exist, not proof that the miner can safely invent missing required facts or identify a hidden arbitrary answer. A narrow full-record or source-declared ID-search contract is needed; do not universally mark summaries opened or default missing facts.

**H6(c): confirmed generic metadata-wrapper limitation; retain the material-wrapper negative.** Source: `agent_v1.py:79–88,1970–1988,2025–2053,2073–2076`.

Both two-key replies (`reply+turn`, `sent+reply`) stop in our probes; a singleton `{"reply":"Yes."}` buys. The code treats every multi-key object as a compound material reply. A declared authoritative reply path can distinguish harmless metadata, but blindly selecting its yes member would hide `change`/`condition` siblings. Existing material-wrapper safety must remain. Nested shopper event authority is separate from exact purchase consent and must not automatically approve a proposal.

### H7 — Partially supported: brittle repair is demonstrated; incomplete evidence and invalid required actions correctly block

Source: `agent_v1.py:473–480,557–575,1904–1908,2516–2519`; protocol at `1710–1722`.

`H7_span`, `H7_incomplete` and `H7_empty_duty` each produce zero environment actions after two compiler responses, with a repair payload containing only `error_class:ValueError` and a generic instruction. The absence of the actual failed clause/message deprives the model of useful repair information. Computing a unique exact quote's position locally is a reasonable robustness improvement; repeated quotes, contradictory spans and unresolved meaning must remain explicit.

The optional protocol does **not** make a clause ledger mandatory for every episode: legacy absence remains accepted. Nor does every stock/step/decline sentence need an invented reserved target. Context clauses can have an empty target list; `H7_valid_context_ledger_control` passes a full-request context ledger and purchases. The current reserved names are `budget`, `objective`, `same_seller`, `question_limit` plus actual represented IDs. Publishing that vocabulary and actionable gap diagnostics would help.

That full-request context control demonstrates validator acceptance only. Calling a binding shopping obligation `context` violates the intended compiler protocol; it is **not** an accepted workaround or proof that the omission ledger preserved the request's meaning. Preserve actual stock, step, message and no-fit obligations with valid represented targets and authority rather than relabeling them merely to pass validation.

**Rejected subclaims/fixes:** `coverage_complete:false` is deliberately blocking, as the review itself acknowledges elsewhere. An approval duty whose concrete tool requires a message argument but has `args:{}` is an invalid required action, not an optional cosmetic field. Dropping an invalid optional ledger wholesale can erase explicit incomplete/unresolved obligations or a hard negative clause. Repair safely from exact source text; do not downgrade explicit incomplete coverage to ordinary legacy completion. The live frequency/“Critical” loss magnitude from non-thinking extraction has not been measured by these scripted cases.

### H8 — Confirmed unsupported textual-stock capability; prevalence and severity remain unresolved

Source: `agent_v1.py:861,1194–1215,1724`.

`H8_stock_In stock` and `H8_stock_Only 2 left` stay unfinished; boolean true and numeric two controls purchase. The relate schema has meanings/value equivalences/binding proposals, but no scoped textual availability/quantity result consumed by `assess`. Thus this is a demonstrated capability gap when a real interface supplies textual stock.

The TF5/TF6 records cited by Wesley use booleans. These probes cannot establish how common other shapes are. A source-backed typed availability reading could address the gap; ambiguous, reservation/backorder, contradictory and quantity-insufficient text must remain pending or failed. Fixed category/unit/stock defaults are not justified.

## Medium findings

| ID | Verdict | Evidence, accepted scope and rejected extension |
|---|---|---|
| **M1** | **Partially supported** | No-contract `error.code:stockout` and `status:rejected` stop after one purchase dispatch with uncertain completion (`M1_error`, `M1_status`; source `1773–1779,2641–2658`). This does **not** prove those arbitrary payloads guarantee no external order. The claim that **only** `recoverable:true` can recover is false: `M1_declared_no_order_without_recoverable` uses a description-grounded `result_contract.refusal_path`, refreshes and finishes with `b`, without that flag. Validation is at `581–602`. **Reject** “all delivered error + finished:false means no-order”: public `docs/miner-guide.md:42–47` says unknown-tool/invalid-argument/over-budget calls do not run; it does not extend that guarantee to every business-result JSON. Preserve unknown-effect/idempotency guards. Add recovery only for an actual declared no-effect or known pre-execution result contract. |
| **M2** | **Partially supported** | Source `2138–2147,2161–2167`. `M2_counterquestion_3` finishes with exactly three messages: approval question, factual total response, fresh approval. The same unlimited control finishes. `M2_OK_approval_control` also purchases after a model-interpreted `OK.`. Therefore the broad three-message/plain-OK failure is not intrinsic. `M2_counterquestion_after_optional` does reproduce stopping after an earlier optional field question plus a counterquestion: one remaining message cannot fund both the current separate factual response and another approval. Keeping the approval reserve is correct. Combining the actual total and a fresh exact consent question could improve this bounded path; never count a factual question or informational acknowledgement as purchase consent. |
| **M3** | **Partially supported, intentional safe uncertainty** | `M3_money_unit` has an actual USD-priced record and a `450 US cents` request; no purchase follows. `listed_payable` preserves the record unit (`1258–1304`), and the basket requires matching money units (`1350–1357`). Unit-relation conversions at `1113–1119` do not convert basket totals. This is a real unsupported conversion capability, not a justification for silently treating USD dollars as cents or normalizing arbitrary currency strings. The review correctly notes the recorded examples use matching units. Actual source-backed monetary semantics/conversion and complete current totals are required; live impact is unmeasured. |
| **M4** | **Partially supported, bounded-proof/efficiency limitation** | Direct current-table controls `M4_bound_4096`/`M4_bound_5000` use three same-kind logical items and 16 fully opened, classified offers with ample shared stock. At 4096 visited nodes the result is unknown/`joint proof budget exceeded`; at 5000 it is ready. `1443–1477` counts internal nodes, and `1482–1485` forms each domain from all non-failing, not-known-nonmember offers. This verifies the budget issue, not Wesley's exact latency or paid-episode incidence. Unknown is the correct bounded-proof result; no optimum has been falsely certified. Safe branch ordering, caching and proven lower bounds are refinement candidates. Do not discard unopened records merely because a title/category suggests another kind; their membership can still be unknown, and vouchers/quotes can invalidate naive subtotal domination. |
| **M5** | **Partially supported** | The selected/reference brand-label relation stays unknown with no dedicated relation question in `M5_relation_labels`; `1335–1349` has no pair-specific interpreted relation store, while acquisition questions at `2272–2288` handle predicates. The unstructured string and non-record list detail probes repeatedly read/search (26 actions) because an empty scoped read invalidates all offers/scopes (`921–935`). This confirms excessive invalidation/retry for those malformed/unbound results. **Reject** the claim that any list detail resets the store: `M5_valid_list_records_control` supplies a list of full dictionaries and purchases. `798–802` and `835–861` already support a list selected by the declared rows mapping. Handle actual record shapes and invalidate only affected evidence when the contract permits; never reinterpret an arbitrary string/list as a verified listing. |

## Low findings

Wesley supplied no IDs for these four bullets; the stable local labels below follow their original order.

| ID | Verdict | Evidence and scope |
|---|---|---|
| **L1 — refinement k** | **Confirmed for an omitted backend default** | `L1_implicit_default_k` declares schema default `k=10`; refinement sends `k=2` after one observed record. `2407–2415` compares against `base.args.get(k,0)`, not the actual default. If k is explicit, the greater-than check prevents shrinking below that explicit value. This is a retrieval/efficiency issue, not permission to infer exhaustive coverage from a larger k. |
| **L2 — duplicate shared-SKU purchase lines** | **Partially supported; representation is real, wrong quantity is not established** | `L2_shared_purchase_lines` sends two lines for the same `(id,sku)`, each quantity one. `705–731` does not aggregate purchase lines, while `1322–1328` checks combined stock and `1240–1246`/`2302–2343` aggregate physical-cart quantities. The tested tool schema allows duplicate lines and total requested quantity remains exactly two. This does not prove a contract violation or duplicate unintended purchase. Aggregate if the actual order contract requires it, while preserving logical allocations and their predicates. |
| **L3 — dominated accessory membership question** | **Unresolved for Wesley's exact case** | P26's fixture is unavailable. Initial acquisition can inspect up to four records without a completed dominance proof (`2568–2575`), and later pending membership questions exist (`2242–2288`). However, `competitive` already filters a known strictly worse item under an applicable objective (`1421–1440`), and an opened nonparent record is required before membership can pass (`1137–1149`). I did not independently reproduce the specific **dominated, unopened** accessory question. The efficiency concern is plausible, but its exact reachability/preconditions and loss require the original trace or a new targeted fixture. Do not treat metadata or provisional kind labels as proof of irrelevance. |
| **L4 — missing loop-exit telemetry** | **Confirmed, narrow observability gap** | `2614–2617`, `2619–2623`, `2627–2628` can break without a terminal blocked reason. Approval replies still emit `shopper_reply` (`2137`), so the entire exit is not telemetry-free. The harmless H1 traces independently show this missing terminal reason. Add a precise reason rather than changing consent/procedure behavior. |

## Previous O1–O15 status claims

These classify the **status assertions in the new review**, not a new replay of the old probes. Source and current evidence can validate a behavior without validating Wesley's old/new finish counts.

| ID | Assessment of new review's status |
|---|---|
| **O1** | **Partially supported / intended policy.** Global objective stays unknown without complete relevant scope (`1513–1542`). This is correct for top-k-only evidence; it is not a newly demonstrated optimizer defect. Exact P26 steps and benchmark-loss fraction are not replayed. |
| **O2** | **Partially supported / intended policy.** “Nothing found?” alone does not license a global no-fit proof. A typed, sourced bounded-decline path already exists (`467–472,1006–1024`), so “every no-fit request stays unfinished” is too broad. |
| **O3** | **Partially supported.** Message capability still uses actual interface/effect recognition (`677–697,1919–1925`). H6(b)'s no-detail/full-record incompatibility is separate from message phrasing. Do not trust a compiled message role for an arbitrary read tool. |
| **O4** | **Partially supported.** Refused/unknown approval proposals are remembered and a bounded factual counterquestion can complete (`2138–2151`, M2 controls). Repeated ineffective meaning/parent questions are independently confirmed in H2; the three-message generalization in M2 is rejected. |
| **O5** | **Partially supported.** Actual observed-field typed updates and fresh consent are supported (`1544–1683`; `tests/test_multi_semantic_update.py:211–239,405–420`). Title-only binding and ineffective pending confirmation remain H5. A new arbitrary field or missing revised Boolean tree is deliberately not auto-accepted. |
| **O6** | **Partially supported.** Required-approval allowance is reserved (`2007–2013,2345–2359`), and existing tests cover it (`tests/test_multi_semantic_update.py:433–441`). Alphabetical hint generation persists (H4), although later hint ranking is already discriminative. |
| **O7** | **Partially supported.** The reviewed cart source supports explicit quantities, aggregation and current stock recovery (`897–920,2302–2343,2588–2603`). H6(a)'s recorded quantity-less representation remains incompatible; no assertion here replays the prior three shapes. |
| **O8** | **Partially supported.** Detail errors invalidate the targeted offer locally (`784–797,2175–2179`). Non-record empty reads invalidate globally (M5). Order recovery is **not** limited to `recoverable:true` (M1 counterexample), and unknown order effects must remain guarded. |
| **O9** | **Partially supported.** Typed reply validation exists (`112–129`), and bounded compiler repair exists (`1834–1912`). H7 proves coarse diagnostics/offset brittleness; rejection of explicit incomplete coverage and invalid required actions is correct. |
| **O10** | **Confirmed supported behavior.** Bounded sourced query refinement is implemented (`2387–2427`); L1 independently executes it and exposes the implicit-k-default limitation. No live retrieval gain is inferred. |
| **O11** | **Confirmed retained policy, with a coarse-shape limit.** Unknown-cost or unknown-transport accounting suppresses optional specialist use (`238–241,261–274`), consistent with the settled cost policy. The shape key is still a hash of only `response:json_object` and purpose (`1837`); a 400/422 disables the model for that shape (`1881–1882`), not globally across every purpose. Thus content-specific failures can affect later calls of the same purpose, as the older review warned. This assessment does not reopen the settled unknown-cost policy, does not call unknown transport free, and runs no new provider-failure probe. |
| **O12** | **Partially supported.** Singleton wrapped and bare replies are both parsed (`1970–1988`); compound wrappers remain guarded. H1 confirms over/under-blocking, and H6(c) distinguishes harmless metadata from material siblings. |
| **O13** | **Confirmed implemented.** Procedure phase routing and phase gates exist (`2429–2479,2512–2538,2580–2623`), with current source tests including fresh procedure changes (`tests/test_multi_semantic_update.py:476–499`). This does not claim every possible new procedure can be grounded retroactively. |
| **O14** | **Partially supported.** Actual purchase approvals name quantity, title, exact ID and current payable amount (`2153–2159,2458–2461`). Budget confirmations now name target and old/new value (`2208–2240`; `tests/test_multi_semantic_update.py:260–275`). New-field H5 confirmations still expose dict/None internals; not all revision wording is readable. |
| **O15** | **Partially supported.** Interpretation routing can select Sonnet (`238–241`, bounded specialist accounting), and wasted ineffective questions are confirmed in H2. Exact model counts, optimal call budgets and race benefit are not independently measured by this assessment. |

## Cross-cutting claims and recommendations

- **§2.4 — Partially supported.** Multi's bad-offset zero-step case and weak repair diagnostics are reproduced (H7). Its optional ledger is not mandatory for all legacy episodes; safe quote-derived repair is different from discarding explicit incomplete evidence. No extraction-error prevalence or universal Critical severity is established by scripted output.
- **§2.5 — Partially supported as a policy consequence, unmeasured as a loss ranking.** Incomplete top-k evidence cannot prove a global cheapest/no-fit decision. Explicit bounded decline and sufficient full scope are exceptions. The claimed 9/30 share and “largest known loss category” are not independently validated from unavailable probe fixtures and cannot be promoted to live-world frequency.
- **§2.6/P24/§2.2 — Unresolved quantitative claims in this assessment.** The absent original scripts prevent independently checking the 49→59 finish totals, every optimizer-core example or the normalized structural percentages. They are reported review evidence, not reproduced results here. This task does not dispute family independence, run archived control code, or replace root's current structural/preservation checks.
- **§6.1/§5 proposed repair order — Partially supported.** Address demonstrated unsafe purchases and actionable liveness/compatibility defects before efficiency refinement. The list must exclude blanket error→no-order recovery, removal of unresolved requirements, and guessed quantity/currency facts. Shared behavioral acceptance cases are appropriate; each architecture must implement its own engine changes. No miner repair or branch change is made during this review-check task.
- **§6.2–§6.3 — Supported as measurement proposals, not measured conclusions.** These scripted probes reveal correctness/liveness risks but do not establish population loss distribution, provider cost, latency or comparative race scores. A paid practice run requires the user's separate authorization; it is not undertaken here. A completed checkpoint/control must remain distinct from frozen development baselines.
- **§6.4 — Supported instruction.** Preserve independent architectures and actual structural/preservation checks. A low local similarity percentage is evidence, not official clearance.

## Decision boundary

The most consequential independently demonstrated safety defects are **H3's explanatory-negative meaning path** and **H1's unrecognized “as long as” condition when extraction incorrectly returns unconditional yes**. H2, title-only need recovery, recorded quantity-less cart compatibility, full-current search-only acquisition, coarse compile repair and non-record retry scope have concrete supported liveness/capability gaps. H4 is a genuine routing limitation with a synthetic latent-need miss, not proof of ignoring an already disclosed hard requirement. M1's blanket repair is unsafe and its exclusive-flag diagnosis is disproven. Incomplete scope, explicit incomplete coverage, unavailable unit/effect guarantees and unresolved Boolean changes must continue blocking a purchase.

No source, generated artifact, original review, historical evidence, builder or baseline was modified. Only this note and its new runner/result were created.
