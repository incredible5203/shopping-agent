# sharp — version 2

Version: `069cfb8f-e41a-7719-8000-e90eaa1611e4`. SHA-256: `95ad1e778b06528f7f697efef74ea94c243a9a874582c0a04844d6082ef6c638`.

Competition scope: suite 1: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 0 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 701 lines, 24 function/method definitions and 0 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 664](agent.py#L664).

Observed service route literals: `/search/find_product` (line 191), `/inference/chat/completions` (line 418), `/search/view_product_information` (line 323).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Voucher flow chooses the first search hit without a feasibility check (high)

Review method: manual_static_review.

Evidence: [_run_voucher_search, line 638](agent.py#L638); [_run_voucher_search, line 650](agent.py#L650); [_run_voucher_search, line 654](agent.py#L654).

The voucher branch uses found[0] for each requested product and finishes whenever any IDs exist. It performs no voucher calculation, basket budget test or selected-item attribute verification.

Development response: Verify candidates, solve the complete eligible basket and compute final cost with exact voucher rules before recommending; do not use search order as a purchase decision.

Conditional counterexample: The first relevant listing costs 150 under a voucher with threshold 150, fixed discount 20 and budget 100. Its actual final total is 130, yet the path recommends it without checking.

### 2. Shop fallback can succeed with different sellers or missing items (high)

Review method: manual_static_review.

Evidence: [_run_same_shop_search, line 584](agent.py#L584); [_run_same_shop_search, line 607](agent.py#L607); [_run_same_shop_search, line 623](agent.py#L623).

After a failed shop join, the code searches each item separately, omits failed slots, and declares success if pids is merely nonempty. expected_product_count is computed but never enforced on this path, and seller identity is not checked.

Development response: Enforce exactly one validated match for each requested requirement and a shared seller throughout every recovery path.

Conditional counterexample: A three-item request finds one product from sellerA, another from sellerB and no third product. The two IDs still trigger success despite both incomplete coverage and a broken common-shop requirement.

### 3. Partial-shop completion discards price and service constraints (high)

Review method: manual_static_review.

Evidence: [find_products_in_same_shop, line 261](agent.py#L261); [find_products_in_same_shop, line 265](agent.py#L265); [find_products_in_same_shop, line 268](agent.py#L268).

When a candidate shop lacks broad-search coverage for a slot, its shop-specific query sends only q/page/shop_id. Original per-item price and service filters are lost, and relevance selection does not restore them.

Development response: Copy all original constraints into every targeted lookup and validate the selected result against them before marking the slot complete.

Conditional counterexample: A missing item must cost at most 50 and support COD. The shop-specific retry returns a 90 non-COD item; it can complete the join because neither restriction was included or checked.

### 4. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_wait_for_oro_request_slot, line 129](agent.py#L129); [safe_tool_call, line 143](agent.py#L143); [safe_tool_call, line 158](agent.py#L158).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 191](agent.py#L191); [/search/view_product_information, line 323](agent.py#L323).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
