# Areez — version 15

Version: `06a48b90-9c7b-7e90-8000-34d16ae86b58`. SHA-256: `31b7db5c5e41b7f44f6913104ea03b3be5ebad011dbc7d562ea5a706aaa2af9a`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,563 lines, 568 function/method definitions and 84 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 5533](agent.py#L5533).

Class structure: [y0y_p_DialogueRunState](agent.py#L280), [y0y_p_RequestsPerMinuteGate](agent.py#L298), [y0y_p_JournalingProxyHttpClient](agent.py#L348), [y0y_p_DialogueRunContext](agent.py#L393), [y0y_p_SingleProductRecommendationFlow](agent.py#L399), [kdp_Prompt](agent.py#L2404), [kdp_Challenge](agent.py#L2572), [kdp_Vocab](agent.py#L2587), [kdp_JsonModel](agent.py#L2599), [kdp_SubQuery](agent.py#L2669), [kdp_VoucherOption](agent.py#L2690), [kdp_QueryInfo](agent.py#L2699), [kdp_SearchOption](agent.py#L2707), [kdp_Product](agent.py#L2758), [kdp_Weight](agent.py#L2825), [kdp_MiscUtil](agent.py#L2863) (first 16 classes).

Observed service route literals: `/search/find_product` (line 251), `/search/view_product_information` (line 858), `/inference/chat/completions` (line 1458).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 180), `google/gemma-4-31B-turbo-TEE` (line 180), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 180), `deepseek/deepseek-v3.2` (line 181), `google/gemma-4-31b-it` (line 181), `deepseek/deepseek-chat-v3.1` (line 181), `z-ai/glm-5.1` (line 242), `moonshotai/Kimi-K2.6-TEE` (line 2945), `moonshotai/Kimi-K2.5-TEE` (line 2945), `Qwen/Qwen3.5-397B-A17B-TEE` (line 2945), `deepseek-ai/DeepSeek-V3.2-TEE` (line 2945), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 2945), `Qwen/Qwen3-32B-TEE` (line 2945), `deepseek/deepseek-chat-v3-0324` (line 2946), `openai/gpt-oss-120b` (line 2946), `moonshotai/kimi-k2.5` (line 2946), `qwen/qwen3-32b` (line 2946).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 180](agent.py#L180); [google/gemma-4-31B-turbo-TEE, line 180](agent.py#L180); [deepseek-ai/DeepSeek-V3-0324-TEE, line 180](agent.py#L180); [deepseek/deepseek-v3.2, line 181](agent.py#L181); [google/gemma-4-31b-it, line 181](agent.py#L181); [deepseek/deepseek-chat-v3.1, line 181](agent.py#L181); [z-ai/glm-5.1, line 242](agent.py#L242); [moonshotai/Kimi-K2.6-TEE, line 2945](agent.py#L2945).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_attempt_claim, line 334](agent.py#L334); [_enforce_inter_call_gap, line 684](agent.py#L684); [acquire, line 4691](agent.py#L4691); [acquire, line 4698](agent.py#L4698); [run, line 713](agent.py#L713); [_attempt_once, line 2983](agent.py#L2983); [run, line 3028](agent.py#L3028); [run, line 3060](agent.py#L3060).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [y0y_p_top_alternate_listings_for_narration, line 1605](agent.py#L1605); [y0y_p_pick_alt_via_model, line 1624](agent.py#L1624); [y0y_p_append_single_product_alternatives_step, line 2139](agent.py#L2139); [promptfy_price, line 3344](agent.py#L3344); [boost_weight_from_flower_scorer, line 5106](agent.py#L5106); [run, line 1199](agent.py#L1199); [y0y_p_llm_elect_best_listing_from_pool, line 1407](agent.py#L1407).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 251](agent.py#L251); [/search/view_product_information, line 858](agent.py#L858).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [y0y_p_build_inference_profile_matrix, line 184](agent.py#L184); [y0y_p_iterate_flat_attribute_pairs_from_detail, line 1028](agent.py#L1028); [y0y_p_score_attribute_text_overlap, line 1068](agent.py#L1068); [y0y_p_case_sensitive_attribute_score, line 1082](agent.py#L1082); [y0y_p_build_seller_vocabulary_hyde_probe_query, line 1824](agent.py#L1824); [y0y_p_single_product_may_run_probe_by_time, line 1866](agent.py#L1866); [y0y_p_run_fast_accept_verification_probes, line 1942](agent.py#L1942); [y0y_p_apply_structured_attribute_coverage_gate, line 1998](agent.py#L1998).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
