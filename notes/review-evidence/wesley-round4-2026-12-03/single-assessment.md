# Independent assessment of Wesley round 4: single_precision

Assessed 2026-12-03 against current HEAD `71d803d92c6e91c04ef1c7641a5cc59f5b460749` and the review's exact implementation bytes. Source and generated artifact are byte-identical: 119,033 bytes, SHA-256 `d4c6b2e66f922a80a68a66a89c6039067e6c19d868ad89083d1c203ed528e4be`. Review SHA-256: `fd79cc14cf45866f8592a7c713bfb8c2e530b04b819f2c245f0a0bdc6f4801f4`.

`single-probes.py` imports only this current implementation and existing private `World`/`TraceProxy` fixtures. Its 53 result records and 18 assertions execute offline, including actual `run_episode` entrypoints, grounded scripted interpretation, schema-valid tool variants and a few explicitly labelled isolated method probes. `single-results.json` retains calls, pending state, revisions and outcomes. No miner, original review, public reference or frozen baseline was changed. No archive agent, network or paid inference was executed. Reproduce from workspace root:

```sh
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 private/oro/notes/review-evidence/wesley-round4-2026-12-03/single-probes.py
```

Line references below are to the exact current single implementation. A passing fixture is a local behavioral observation, not an estimate of live success, relevance coverage or shopper interpretation quality.

| ID | Verdict | Independently verified scope and decision |
|---|---|---|
| S1 | Partially supported | Textual stock is unsupported; missing stock and unsupported units correctly remain unknown. Grounded explicit unit conversion already works. Reject blanket defaults and claims of measured prevalence. |
| S2 | Confirmed | Single-item `order(id)`, single-cart argumentless checkout, and full-record search without detail all fail through the current entrypoint. |
| S3 | Partially supported | Vocabulary and incidental terminal keywords block legitimate actions. Reject trusting unvalidated model role labels and the claim that every read mentioning purchase fails. |
| S4 | Confirmed | A stale listing error, message business error, or nonproduct opening ID aborts exploration. Distinguish business errors from uncertain transport delivery. |
| S5 | Partially supported | Budget-only single-item no-fit cannot decline even with complete enumeration. `global` is already defined. Global cheapest/no-fit must not be inferred from BM25 observations alone. |
| S6 | Partially supported | Generic approval wording and identical retries are reproduced. Later explicit fresh yes means the probe does not establish an approval bypass. Joint approval can name the item. |
| S7 | Partially supported | Local pending entries globally block purchase, a rejected revision remains pending, and unitless confirmed budget revision stays unresolved. Contextual disambiguation is needed before accepting an omitted unit. |
| S8 | Confirmed | Harmless incidental `if` overrides an ideal, grounded affirmative interpretation and exhausts the supplied quota. Genuine conditions still require preservation. |
| S9 | Partially supported | A clear new blue requirement with `keep` is dropped; yes-have-a-requirement gets no follow-up; newly introduced nonliteral value relations are not interpreted; field ties vary by hash seed. Soft preference is not automatically a hard exclusion. |
| S10 | Confirmed | Unchanged stock-key listing is parsed twice with conflicting bindings on each reread; revision 0→1→2→3 invalidates shopper membership confirmation with one question available. |
| S11 | Confirmed | Long identity text cannot fit a 200-character schema and blocks both essential question variants. Recovery includes raw condition JSON. |
| S12 | Partially supported | 502/503 suppress optional specialist as the accepted uncertainty policy requires; rejecting this as a defect is mistaken. Two 400s block both models for later same-task extraction, but a real distinct incompatible/compatible shape counterexample is not supplied. |
| S13 | Partially supported | Two outer deliveries and escaping Decimal Overflow are reproduced. Malformed input escapes constructor; ordinary valid episode failure is not established by that malformed fixture. The cited three-delivery rule was not found in the cited decision record. |

## S1: record shapes, stock and money units

Source: `record_product` 597–636, `single.observe` protocol 315, `check` 955–966, `convert` 737–751, `total` 1008–1019. `S1_baseline` purchases, while `S1_text_stock`, `S1_absent_stock`, `S1_alternate_stock`, `S1_absent_currency` and `S1_singular_currency` stop unresolved at two steps. The typed-path protocol has no supported grounded textual-stock interpretation; recognising an explicitly observed availability assertion is a valid improvement. An absent stock field does not prove availability, and an absent currency does not prove the request currency. Arbitrary `credit`/`credits` or `US cents`/`cents` strings do not establish equivalence under the current no-table requirement. Counterexample `S1_quoted_unit_equivalence` supplies an actual observed `{from,to,factor}` relation and purchases successfully: it is false that conversions have no evidence-based route. Accept only source-backed availability/quantity interpretation and observed money relations or tool-wide unit guarantees; retain unknown otherwise. Suite request wording is not evidence that real stock records use those shapes or how often failures occur.

## S2: schema capability limits

Source: `arguments` 486–499, summary-only records 603–605, `finish` 1741–1744 and 1776–1784. `S2_order_id_only` obtains one approval and stops at four steps with caught ValueError because finish always supplies quantity 1 despite no bound quantity slot. `S2_cart_single_checkout` inserts its single cart line and then fails on the id/quantity branch; the zero-argument checkout is schema-valid. `S2_full_search_without_detail` supplies complete current records and stops at one step because all search records remain summaries and finish requires detail. The cited upstream fixture at `public/oro/subnet/tests/world_pack_fixture.py:79` really has `buy(id)` and no detail tool; its tiny catalog alone does not demonstrate a stock/budget contract.

Accept exact supported quantity semantics: omit an unbound quantity only where the actual tool orders one and the requested quantity is one; choose checkout's cart-only shape when validated cart evidence supports it. For worlds without detail, support current full search records and repeat the actual read/search operation if refresh is required. Do not equate arbitrary partial summaries with fully verified listings.

## S3: semantic boundary misclassification

Source: `effect` 516–535 and `send` 537–548. Correctly compiled buyer/client/clarifying-question message tools all stop at their first attempted message (`S3_buyer_message`, `S3_client_message`, `S3_question_message`). Search description "Search for products you can buy." produces zero calls. A detail description "Get complete information before you purchase it." blocks after search. Counterexample `S3_detail_read_purchase` says "Read complete information before you purchase it." and purchases, because the existing read exception applies; the review's universal wording is too broad.

Accept a grounded capability/effect binding plus action-local recoverable mismatch. Reject "trust the compiled role" as an unconditional replacement: a model can label a genuine buy tool as detail, which would remove the independent terminal-action guard. Schema and ordinary description semantics must corroborate capabilities and preserve mutation authorization.

## S4: business errors abort viable exploration

Source: `send` 574–578, opening traversal 1841–1851, outer catch 1926–1928. `S4_stale_listing_error` discovers stale and good products, views stale, then exits at two steps. `S4_message_error` exits on explicit message error. `S4_store_opening_identity` views `store-7` from `{"store":{"id":"store-7"}}` and exits after one step on explicit unknown-listing error. These are successfully delivered, counted environment actions with business errors, not transport ambiguity.

Accept structured action-local failure records, invalidating affected evidence and continuing bounded discovery or clarification. Restrict opening candidates using observed product-shaped records. Do not redeliver a different action under an outstanding uncertain envelope or assume an unsuccessful purchase changed no external state. Root's separate `stockout-results.json` supplies additional actual-entrypoint stockout/recovery evidence; it does not change this isolated business-error result.

## S5: decline and objective scope

Source: protocol 314, `observe_coverage` 753–831, especially 795–798; `optimum_ready` 1180–1185; `decline` 1790–1820. `S5_budget_only_no_fit_True` proves exhaustive inventory contains only an otherwise eligible 60-credit item against a 30-credit budget, yet stops at two steps; the otherwise identical colour-infeasible enumeration declines at three. The single-item decline branch checks predicates/stock/membership and misses known payable budget infeasibility. Fix this under complete relevant coverage, exact quantities and known cost evidence. Unknown declared costs must remain unknown.

Reject the factual assertion that `global` is undefined: the exact `single.request` protocol explicitly declares `global:boolean`. `S5_BM25_global_True` and omission safely do not finish; `global:false` purchases the cheapest observed product. That setting narrows the objective and cannot be introduced merely because search failed to prove a shopper's unqualified cheapest request. `S5_enumeration_global_cheapest` purchases the true cheapest under enumeration, so the global path works with its required evidence. Qualified-query string equality is a real restrictive rule (`S5_enumeration_qualified_query` blocks), but word membership would not prove inventory coverage. Accept source-backed semantic scope only where the actual tool/result guarantees all relevant eligible candidates. No practice-score conclusion follows from request taxonomy or these probes. Reject observed-scope deadline purchase/no-fit as an automatic fix for incomplete coverage.

## S6: approval identity, rejection and repeated prompts

Source: `duty` 1256–1273 and 1281–1296, `reply` 1324–1355. Ordinary known membership uses the exact compiled "May I buy this exact cart?" prompt. `S6_no_then_yes` asks it twice and buys only after the second fresh actual "Yes.". No purchase occurs on the first no. The result confirms missing refusal/selection recovery and repetitious generic wording, but does not prove purchase without fresh approval or that the later yes could not change the shopper's choice. `S6_which_item` exhausts four questions with identical text; Wesley's 25 repetitions require a different/no quota fixture. The literal "never names the item" claim is false: joint unknown-membership approval at 1265 explicitly includes title, ID/SKU, quantity and total.

Accept concise identity/quantity/total in freely generated ordinary approvals, preserve exact fixed shopper wording, and distinguish item rejection, cart refusal, explanation request and changed mind from a generic no. Ask what to change or choose a supported alternative after rejection; bound identical retries. Do not convert every no to a permanent hard item exclusion, and retain exact action/snapshot freshness.

## S7: pending scope and budget recovery

Source: `ask` 1415–1417, `recover_pending` 1477–1506, `apply_change` 1364–1367, finish 1764 and decline 1791. `S7_unresolved_listing_and_valid_alternative` stops after one ambiguous membership answer although another listing's membership and all hard checks pass. The explicitly isolated `S7_isolated_valid_alternative_finish_gate` calls finish on that verified alternative: unrelated pending blocks it, clearing only pending allows it. `S7_rejected_budget_proposal` retains the rejected revision after "No, keep it at 100."; the attempted recovery is never retried. `S7_unitless_budget_confirmed` accepts the confirmation reply but cannot apply the stored change because it still lacks a unit.

Accept listing/requirement/procedure-scoped pending records, retirement of explicitly rejected proposals and an explicit contextual currency confirmation when needed. A pending changed hard requirement or approval remains basket-relevant. Do not silently drop all pending or assume all omitted-unit numbers use the request unit; the recovery question can state the current unit and ask the exact intended change.

## S8: false conditional veto

Source: 1340–1348. `S8_harmless_if_ideal_reply` gives the interpreter the actual affirmative "Yes, go ahead and order it. Let me know if anything comes up!"; it returns true with empty structured conditions, but the lexical `if` creates pending and the episode ends unresolved at six steps/three questions. This is a false positive, not evidence that actual conditions should be discarded. Accept using the lexical suspicion to trigger a bounded grounded reinterpretation/clarification; confirm conditions structurally before applying the gate. Retain safe unresolved behavior when the interpreter cannot account for actual conditional language. The fragment "Sounds good, but…" by itself is not a valid unconditional-approval counterexample; future arrival wishes also need actual semantic interpretation.

## S9: hidden properties and new evidence

Source: guard 1361, change adoption 1380–1407, cached relations 986–997, clarification 1546–1594. All hidden-colour probes begin with "Buy one widget" and no initial colour condition, avoiding the mistaken fixture that would silently omit an explicit red requirement. `S9_clear_blue_keep_budget` grounds the new hard blue instruction "Blue please, but keep it under budget."; `keep` rejects the entire change and clarification records no pending, then red is bought. The paired plain "Blue please." buys blue. This confirms a real lost hard requirement. `S9_hedged_soft` also buys red, but "prefer blue if possible" is a soft preference; describing red as proven hard-condition violation would be incorrect. `S9_yes_have_requirement` buys after "Yes, I do." without asking what requirement the shopper has; record unresolved property and follow up within reserve, or leave it unresolved.

`S9_new_voltage_condition_not_reinterpreted` adds a nonliteral/non-exact `eq 5V` condition after listing interpretation and immediately declines; `S9_initial_voltage_condition_ideal_relation` supplies that same non-exact condition initially, the ideal relation cites actual "5 V" evidence and the agent buys it. The difference is absent re-interpretation for a newly introduced condition. This does not authorise space normalization for explicit literal exactness or any unit conversion table. Preserve field/operator/unit/reference/hard tuple and re-interpret relevant current listings only with grounded evidence.

`S9_actual_clarification_seed_variation` executes the current clarification method on identical flat-attribute state: seeds 1,4,5 ask voltage,title,price respectively. It proves nondeterministic tie selection and identity/price eligibility when exposed as attributes. Ordinary nested records do not expose id/title/price as attributes; the review's universal reading would be wrong. The undisclosed wrong-router purchase and its exact seeds were not reproduced. Prefer deterministic, evidence-based useful distinctions; exclude structurally identified identity/offer fields without product lookup mappings.

## S10: revision churn

Source: standard extraction 671–687, record update 630–636, member/value keys 949–953. `S10_repeat_read_binding_churn` has stock in the actual `stock` field. Standard parsing first uses missing `in_stock`, and grounded model binding uses `stock`. Initial read ends revision 1. Shopper confirms membership. Refresh repeats missing→true and ends revision 3, clearing membership even though the raw product did not change; the sole message budget is spent, so no purchase occurs. Accept one canonical reconciled binding per observation and dependency-specific identity/value invalidation. Do not preserve approval or stock/cost evidence across real relevant changes.

## S11: wording and schema length

Source: 1265–1269, 1423–1430, 1486–1489. `S11_long_joint_question` and `S11_long_membership_question` use a 137-character title, UUID and maxLength 200; no shopper message is sent. Joint approval silently returns false; membership emits the existing schema-fit diagnostic. S8's actual recovery call includes a JSON array of full internal condition objects. Accept compact wording retaining unambiguous ID/SKU, quantities and required cost plus a schema-valid fallback; human-readable scoped recovery. Never truncate fixed wording or silently omit necessary identity/conditions when the actual schema cannot express them.

## S12: inference-cost and request shape

Source: 180–188, 209, 250–269. `S12_status_502`/`503` count one indeterminate dispatched call, zero successful-missing-cost responses and suppress optional specialist; 429 does not. This matches the explicit accepted policy in `notes/wesley-round3-decisions.md:56` and `notes/inference-cost-policy.md:67`: a dispatched failure may be billed and must not be assumed free. Reject the proposal to count only successful billed responses as the uncertainty policy: it would erase dispatched-without-receipt exposure. This is the chain's uncertainty/budget gate, rather than a model-wide served-model or thinking-contract quarantine.

`S12_double_400_task_scope` confirms two 400s quarantine Haiku and Luna for the same task's shape, so a later same-task call is skipped while another task succeeds. There are no tools in these JSON-mode calls; the actual extraction protocol/output contract differs by task, making task identity relevant. The probe changes input data, but arbitrary different data is not proof of a different canonical request/schema shape or that a real provider would accept one and reject the other. Mark the breadth concern unresolved pending a genuine compatible/incompatible schema counterexample. An implementation refinement can hash canonical response mode/schema/capabilities without hashing ordinary content; do not retry an actually incompatible shape as if a data change cured it.

## S13: retries, arithmetic and construction

Source: send loop 553–582, constructor 351–360 and outer wrapper 1923–1928. `S13_delivery_twice_fails` accepts the search externally but returns two uncertain receipts, proving only two identical outer deliveries occur and then unresolved. Upstream `ProxyClient._request_with_retries` uses `range(self.max_retries)` at `public/oro/src/agent/proxy_client.py:430`; constructor `max_retries=1` therefore adds no hidden third attempt. A bounded third identical delivery is a reasonable recovery option when safe under the actual replay contract and deadline; the cited round-three decision record contains no explicit three-delivery mandate, so the alleged violated count is not established.

`S13_extreme_price_overflow` uses actual record price `1e999999999` and lets `decimal.Overflow` escape `run_episode`. Catch arithmetic failures locally as unresolved invalid numeric evidence and preserve unrelated viable listings; widening the outer defensive guard is also justified. `S13_malformed_constructor` proves missing required query/tools/binding escapes before the try, but that is malformed input, not a valid world variation. A broader construction guard is reasonable defensive work; the normal-world severity remains unproven.

## Review-wide limitations

The structural-independence percentages and archived-source comparison are not reproduced here. They are evidence claims, not server-detector clearance; no detector threshold or live scoring estimate is inferred. The exact source/artifact identity is independently verified. Root owns suite preservation, compliance-source verification, stockout entrypoints, final disposition and any implementation follow-up. This record supplies assessment evidence only.
