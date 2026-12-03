# share — version 1

Version: `069de80c-b656-7fad-8000-6a4972751f6b`. SHA-256: `233400cf2d7af42fab36cad453eb0d326d42636f7b4f2d7a0e4df6c283f79496`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 1,191 lines, 31 function/method definitions and 0 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1049](agent.py#L1049).

Observed service route literals: `/search/view_product_information` (line 148), `/search/find_product` (line 80), `/inference/chat/completions` (line 595).

Observed model literals: `Qwen/Qwen3-235B-A22B-Instruct-2507-TEE` (line 37), `deepseek-ai/DeepSeek-V3.1-TEE` (line 38).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Voucher-aware search floors fractional price bounds (high)

Review method: manual_static_review.

Evidence: [_max_total_price, line 463](agent.py#L463); [_run_first_action, line 961](agent.py#L961); [_run_first_action, line 991](agent.py#L991).

The mathematically derived maximum pre-discount price is converted to int before searching. A valid listing with fractional price between int(maximum) and the true maximum is excluded from the initial candidate set.

Development response: Preserve decimal price precision, use inclusive bounds that cannot exclude feasible amounts, and apply voucher feasibility to exact minor-unit totals.

Conditional counterexample: Budget=100, fixed discount=5.75, threshold=100, and the sole matching item costs 105.50. It is affordable at 99.75, but the initial single-item filter is 100-105.

### 2. Same-shop voucher selection optimizes title overlap rather than feasible basket cost (high)

Review method: manual_static_review.

Evidence: [_shop_total_score, line 210](agent.py#L210); [find_products_in_same_shop._rank_key, line 298](agent.py#L298); [find_products_in_same_shop._resolve, line 307](agent.py#L307); [_run_first_action, line 978](agent.py#L978).

The tool returns the first shop and the highest title-overlap listing for each requirement. It does not expose a cheaper alternate combination or evaluate voucher-adjusted basket cost, so a feasible combination can be hidden behind a more expensive lexical match.

Development response: Keep several verified options per requirement and seller, then solve the small basket-selection problem using actual voucher scope, threshold and price before returning a solution.

Conditional counterexample: One seller has two fully compliant alternatives per requested item at 100 and 120. The 120 titles contain extra matching words, so the join returns 240. A 20 discount leaves 220, although the 100+100 basket would cost 180 and fit a 200 budget.

### 3. Voucher search widening overwrites independent per-product price constraints (medium)

Review method: manual_static_review.

Evidence: [_run_first_action, line 970](agent.py#L970); [_run_first_action, line 973](agent.py#L973); [_run_first_action, line 989](agent.py#L989).

When a voucher-derived total limit exists, every copied spec's price filter is replaced by it. The original per-item range is no longer enforced by discovery, even though a basket-level discount does not repeal an item-level requirement.

Development response: Represent basket totals and per-item constraints separately. Intersect each item's original allowed range with a sound basket upper bound instead of replacing it.

Conditional counterexample: The shopper requires one item under 50 and a basket voucher allows a total up to 200. The widened 0-200 search admits a 90 item; a title-only join can select it and leave the model to notice the lost 50 cap.

### 4. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [Qwen/Qwen3-235B-A22B-Instruct-2507-TEE, line 37](agent.py#L37); [deepseek-ai/DeepSeek-V3.1-TEE, line 38](agent.py#L38).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 5. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_parse_query, line 624](agent.py#L624).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 6. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_run_first_action, line 945](agent.py#L945); [_run_first_action, line 1039](agent.py#L1039); [_run_first_action, line 984](agent.py#L984); [_run_first_action, line 1032](agent.py#L1032); [_run_first_action, line 1009](agent.py#L1009).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 7. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/view_product_information, line 148](agent.py#L148); [/search/find_product, line 80](agent.py#L80).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
