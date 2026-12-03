# Key — version 1

Version: `069de7e9-5022-7c49-8000-01324237f12d`. SHA-256: `45f91bf6755ac28116756756869396e7ca222d44e4c8f98be9462cbc1558c768`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 998 lines, 36 function/method definitions and 1 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 984](agent.py#L984).

Class structure: [_RunCtx](agent.py#L541).

Observed service route literals: `/inference/chat/completions` (line 43), `/search/view_product_information` (line 171), `/search/find_product` (line 103).

Observed model literals: `Qwen/Qwen3-235B-A22B-Instruct-2507-TEE` (line 35).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Product matching can erase an explicit attribute conflict (high)

Review method: manual_static_review.

Evidence: [check_product_match, line 188](agent.py#L188); [check_product_match, line 202](agent.py#L202); [check_product_match, line 206](agent.py#L206).

After an exact attribute fails, the matcher searches the union of every attribute, all variant options, and descriptions for the requested value. A value from an unrelated field or another variant can turn a known mismatch into matched=true.

Development response: Keep requirements associated with their fields and the selected SKU. Treat contradictory explicit facts as rejection, and use documented aliases only when the target field is absent.

Conditional counterexample: The request requires color=blue. The listing says color=black, while its model name or description includes blue. The global fallback finds blue and accepts the color despite the explicit black fact.

### 2. Same-shop discovery silently relaxes mandatory filters (high)

Review method: manual_static_review.

Evidence: [_find_product_rows_for_same_shop_spec, line 247](agent.py#L247); [_find_product_rows_for_same_shop_spec, line 257](agent.py#L257); [find_products_in_same_shop._attempt, line 324](agent.py#L324); [find_products_in_same_shop._attempt, line 329](agent.py#L329).

Search retries remove service filters; shortened-query branches also omit price. A partial-shop completion omits the spec's service argument. The join returns found=true after one title-overlap choice per spec, without restoring relaxed requirements.

Development response: Separate candidate discovery from eligibility. Retain all original constraints through every retry, then verify every selected listing and common seller before reporting success.

Conditional counterexample: A common seller has both requested items, but one is not COD eligible. The initial COD search is empty, the service-free retry returns it, and the same-shop tool reports success.

### 3. Emergency finalization confuses observed candidates with a verified solution (high)

Review method: manual_static_review.

Evidence: [_note_pids, line 660](agent.py#L660); [_dispatch_tools, line 860](agent.py#L860); [_finalise, line 960](agent.py#L960).

If the model never recommends, Product tasks use the first seen ID while Shop/Voucher tasks recommend every seen ID. The candidate accumulator includes search results, not a validated one-item-per-requirement basket.

Development response: Store complete validated selections separately from discovery results. Finalization may use only a currently verified selection or an explicit failure outcome.

Conditional counterexample: Two searches return ten alternatives each from different sellers. A model timeout sends all twenty IDs as a shop/voucher recommendation, with extra products, incompatible sellers and an unverified total.

### 4. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [Qwen/Qwen3-235B-A22B-Instruct-2507-TEE, line 35](agent.py#L35).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 5. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_fetch_params, line 698](agent.py#L698).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 6. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_seed_product, line 819](agent.py#L819).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 7. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/view_product_information, line 171](agent.py#L171); [/search/find_product, line 103](agent.py#L103).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
