# first — version 1

Version: `069cd647-e051-7a2e-8000-6fba7f394157`. SHA-256: `55501f822ffeaeb810d50bd59a0f0e77edece801709a332940088946093a6059`.

Competition scope: suite 1: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 0 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 854 lines, 42 function/method definitions and 0 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 818](agent.py#L818).

Observed service route literals: `/inference/chat/completions` (line 518), `/search/find_product` (line 100), `/search/view_product_information` (line 179).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Voucher handling never evaluates the actual discount or basket total (high)

Review method: manual_static_review.

Evidence: [_handle_voucher_search, line 795](agent.py#L795); [_handle_voucher_search, line 807](agent.py#L807); [_handle_voucher_search, line 815](agent.py#L815).

The voucher path searches items without price filters, picks relevance-weighted candidates with a small cheaper-item preference, and immediately recommends them. It does not evaluate voucher threshold, fixed/percentage discount, cap, eligible subtotal or final basket budget.

Development response: Parse voucher rules into a typed record, compute eligible totals and discount exactly, and search or optimize until the complete basket is feasible before recommending.

Conditional counterexample: Budget 100, minimum spend 150 and fixed discount 20; selected items total 150, so final cost 130 violates the budget. The implemented path has no arithmetic gate to reject it.

### 2. Failed common-shop discovery becomes a cross-seller recommendation (high)

Review method: manual_static_review.

Evidence: [_handle_same_shop_search, line 777](agent.py#L777); [_handle_same_shop_search, line 783](agent.py#L783); [_handle_same_shop_search, line 792](agent.py#L792).

If the same-shop tool fails, the fallback independently chooses each requested product and then finalizes without checking seller identity. The fallback can violate the defining Shop requirement and also shop-scoped voucher eligibility.

Development response: Maintain seller identity as an invariant across fallback. Continue common-shop discovery or report failure instead of replacing the join constraint with independent searches.

Conditional counterexample: Only sellerA carries the first item and sellerB carries the second. The join correctly fails, but independent fallback recommends both as a successful completed shop request.

### 3. Additive relevance can select a product with a known hard mismatch (high)

Review method: manual_static_review.

Evidence: [_score_product_relevance, line 242](agent.py#L242); [_score_product_relevance, line 270](agent.py#L270); [_select_best_product, line 312](agent.py#L312); [_select_best_product, line 322](agent.py#L322).

The score awards matching query words in titles, facts and variant pools but does not disqualify contradictory required attributes. max(final_score) can choose a verbose, partially matching listing over a concise fully compliant one.

Development response: First build a per-requirement proof for a concrete product/SKU, reject explicit contradictions and unresolved mandatory facts, then rank only eligible choices.

Conditional counterexample: A black item repeats many use-case and brand terms while the shorter red listing meets the mandatory red color. Extra lexical matches can outweigh the one missing color because there is no hard-constraint eligibility stage.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 100](agent.py#L100); [/search/view_product_information, line 179](agent.py#L179).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
