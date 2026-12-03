# fly — version 1

Version: `06a269ce-983b-7cb9-8000-bb33d91c567c`. SHA-256: `7089c0af6672a2d2fa9617e880ba9c6478913c12a3c372f73457605f3fdd1315`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,929 lines, 543 function/method definitions and 60 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11910](agent.py#L11910).

Class structure: [p_InferenceProfileMatrix](agent.py#L67), [p_DialogueRunState](agent.py#L449), [p_RequestsPerMinuteGate](agent.py#L472), [p_JournalingProxyHttpClient](agent.py#L505), [p_DialogueRunContext](agent.py#L540), [p_SingleProductRecommendationFlow](agent.py#L547), [s_BibiModelCatalog](agent.py#L2902), [s_PrismModelLattice](agent.py#L2937), [s_PrismInferenceProfileSnapshot](agent.py#L2967), [s_PrismChatRelay](agent.py#L2980), [s_LotusIngressProbe](agent.py#L3011), [s_LotusTelemetryLattice](agent.py#L3016), [s_HelixLexiconRegistry](agent.py#L3060), [s_HelixRuntimeManifest](agent.py#L3077), [s_HelixConstantBridge](agent.py#L3129), [s_PrismAuditTape](agent.py#L3202) (first 16 classes).

Observed service route literals: `/search/find_product` (line 166), `/search/view_product_information` (line 1255), `/inference/chat/completions` (line 1921).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 40), `google/gemma-4-31B-turbo-TEE` (line 43), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 44), `deepseek/deepseek-v3.2` (line 51), `google/gemma-4-31b-it` (line 54), `deepseek/deepseek-chat-v3.1` (line 56), `z-ai/glm-5.1` (line 102), `openai/gpt-oss-120b` (line 2914).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 40](agent.py#L40); [google/gemma-4-31B-turbo-TEE, line 43](agent.py#L43); [deepseek-ai/DeepSeek-V3-0324-TEE, line 44](agent.py#L44); [deepseek/deepseek-v3.2, line 51](agent.py#L51); [google/gemma-4-31b-it, line 54](agent.py#L54); [deepseek/deepseek-chat-v3.1, line 56](agent.py#L56); [z-ai/glm-5.1, line 102](agent.py#L102); [openai/gpt-oss-120b, line 2914](agent.py#L2914).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [p_invoke_sandbox_tool_with_gap_and_retry, line 1136](agent.py#L1136); [acquire, line 503](agent.py#L503); [_throttle, line 2996](agent.py#L2996); [acquire, line 3314](agent.py#L3314); [_call_api, line 3712](agent.py#L3712); [acquire, line 6201](agent.py#L6201); [call_api, line 6282](agent.py#L6282); [p_invoke_sandbox_tool_with_gap_and_retry, line 1161](agent.py#L1161).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [p_safe_rounded_heuristic_score_or_none, line 1544](agent.py#L1544); [p_top_alternate_listings_for_narration, line 2117](agent.py#L2117); [p_append_single_product_alternatives_step, line 2666](agent.py#L2666); [complete, line 3003](agent.py#L3003); [_safe_score, line 4312](agent.py#L4312); [safe_score, line 7355](agent.py#L7355); [v__pipe_weigh_multi, line 9316](agent.py#L9316); [_pipe_weigh_multi, line 5146](agent.py#L5146).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 166](agent.py#L166); [/search/view_product_information, line 1255](agent.py#L1255).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [p_iterate_flat_attribute_pairs_from_detail, line 1394](agent.py#L1394); [p_score_attribute_text_overlap, line 1417](agent.py#L1417); [p_case_sensitive_attribute_score, line 1432](agent.py#L1432); [p_build_seller_vocabulary_hyde_probe_query, line 2269](agent.py#L2269); [p_single_product_may_run_probe_by_time, line 2312](agent.py#L2312); [p_run_fast_accept_verification_probes, line 2416](agent.py#L2416); [p_apply_structured_attribute_coverage_gate, line 2497](agent.py#L2497); [v__probe_edges, line 7946](agent.py#L7946).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
