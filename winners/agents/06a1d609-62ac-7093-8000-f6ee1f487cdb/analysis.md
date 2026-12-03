# K — version 5

Version: `06a1d609-62ac-7093-8000-f6ee1f487cdb`. SHA-256: `bf396747d5e7cfe1d42df39fee1578806a7d52b47f627df26a0042091b10b96d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,306 lines, 213 function/method definitions and 8 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 5265](agent.py#L5265).

Class structure: [InferenceProfileMatrix](agent.py#L23), [DialogueRunState](agent.py#L177), [RequestsPerMinuteGate](agent.py#L197), [JournalingProxyHttpClient](agent.py#L253), [SameShopMultiSpecBundle](agent.py#L320), [DialogueRunContext](agent.py#L328), [SingleProductRecommendationFlow](agent.py#L342), [EarlyRecommendationSuccessAbort](agent.py#L344).

Observed service route literals: `/search/find_product` (line 98), `/search/view_product_information` (line 952), `/inference/chat/completions` (line 2053).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 19), `google/gemma-4-31B-turbo-TEE` (line 19), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 19), `deepseek/deepseek-v3.2` (line 20), `google/gemma-4-31b-it` (line 20), `deepseek/deepseek-chat-v3.1` (line 20), `z-ai/glm-5.1` (line 89).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 19](agent.py#L19); [google/gemma-4-31B-turbo-TEE, line 19](agent.py#L19); [deepseek-ai/DeepSeek-V3-0324-TEE, line 19](agent.py#L19); [deepseek/deepseek-v3.2, line 20](agent.py#L20); [google/gemma-4-31b-it, line 20](agent.py#L20); [deepseek/deepseek-chat-v3.1, line 20](agent.py#L20); [z-ai/glm-5.1, line 89](agent.py#L89).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [invoke_sandbox_tool_with_gap_and_retry, line 737](agent.py#L737); [acquire, line 244](agent.py#L244); [invoke_sandbox_tool_with_gap_and_retry, line 753](agent.py#L753).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [sum_leader_cart_total, line 1060](agent.py#L1060); [safe_rounded_heuristic_score_or_none, line 1652](agent.py#L1652); [top_alternate_listings_for_narration, line 2227](agent.py#L2227); [append_single_product_alternatives_step, line 5192](agent.py#L5192); [append_multi_product_step, line 5159](agent.py#L5159).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 98](agent.py#L98); [/search/view_product_information, line 952](agent.py#L952).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [iterate_flat_attribute_pairs_from_detail, line 1440](agent.py#L1440); [score_attribute_text_overlap, line 1479](agent.py#L1479); [score_case_sensitive_attribute_overlap, line 1500](agent.py#L1500); [case_sensitive_attribute_score, line 1530](agent.py#L1530); [probe_sorted_price_edges_for_specs, line 3120](agent.py#L3120); [probe_price_edges_without_shop_filter, line 3131](agent.py#L3131); [probe_price_edges_within_shop, line 3157](agent.py#L3157); [build_seller_vocabulary_hyde_probe_query, line 3524](agent.py#L3524).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
