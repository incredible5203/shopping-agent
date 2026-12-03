# puma — version 1

Version: `06a2d8fb-04a5-7a7e-8000-e760b16aa6b5`. SHA-256: `d10e1df297648cf8ff6ba3a789b9c640cfc1f2fe7c012b7e0226c1978ed51303`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,864 lines, 599 function/method definitions and 36 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 8857](agent.py#L8857).

Class structure: [P_p_InferenceProfileMatrix](agent.py#L26), [P_p_DialogueRunState](agent.py#L95), [P_p_RequestsPerMinuteGate](agent.py#L107), [P_p_JournalingProxyHttpClient](agent.py#L139), [P_p_DialogueRunContext](agent.py#L166), [P_p_SingleProductRecommendationFlow](agent.py#L172), [S_AgentConfigRegistry](agent.py#L1552), [S_AclOperations](agent.py#L1569), [S_BuildOperations](agent.py#L1583), [S_CleanOperations](agent.py#L1694), [S_ParseOperations](agent.py#L1727), [S_ProductOperations](agent.py#L1772), [S_SharedSupportRoutines](agent.py#L1925), [S_TrajectoryProbeSnapshot](agent.py#L2922), [S_SessionTelemetryLattice](agent.py#L2927), [S__WorkbenchConfig](agent.py#L2955) (first 16 classes).

Observed service route literals: `/search/find_product` (line 64), `/search/view_product_information` (line 5599), `/inference/chat/completions` (line 934).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 22), `google/gemma-4-31B-turbo-TEE` (line 22), `deepseek/deepseek-v3.2` (line 23), `google/gemma-4-31b-it` (line 23), `deepseek/deepseek-chat-v3.1` (line 23), `Qwen/Qwen3.5-397B-A17B-TEE` (line 22), `deepseek/deepseek-chat-v3-0324` (line 23), `qwen/qwen3.5-397b-a17b` (line 23).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 22](agent.py#L22); [google/gemma-4-31B-turbo-TEE, line 22](agent.py#L22); [deepseek/deepseek-v3.2, line 23](agent.py#L23); [google/gemma-4-31b-it, line 23](agent.py#L23); [deepseek/deepseek-chat-v3.1, line 23](agent.py#L23); [Qwen/Qwen3.5-397B-A17B-TEE, line 22](agent.py#L22); [deepseek/deepseek-chat-v3-0324, line 23](agent.py#L23); [qwen/qwen3.5-397b-a17b, line 23](agent.py#L23).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [V_agent_main, line 8835](agent.py#L8835); [P_p_invoke_sandbox_tool_with_gap_and_retry, line 410](agent.py#L410); [V__call_api, line 5520](agent.py#L5520); [acquire, line 137](agent.py#L137); [_inference_retry_sleep, line 2757](agent.py#L2757); [acquire, line 3104](agent.py#L3104); [_enforce_gap, line 3145](agent.py#L3145); [V__rr_post, line 5204](agent.py#L5204).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [P_p_search_rows_for_outside_alt, line 567](agent.py#L567); [P_p_outside_alt_listing, line 594](agent.py#L594); [P_p_safe_rounded_heuristic_score_or_none, line 830](agent.py#L830); [P_p_top_alternate_listings_for_narration, line 1166](agent.py#L1166); [P_p_append_single_product_alternatives_step, line 1436](agent.py#L1436); [S__search_rows_for_outside_alt, line 3288](agent.py#L3288); [S__outside_alt_listing, line 3314](agent.py#L3314); [V__enrich_listings, line 5668](agent.py#L5668).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 64](agent.py#L64); [/search/view_product_information, line 5599](agent.py#L5599).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [P_p_iterate_flat_attribute_pairs_from_detail, line 703](agent.py#L703); [P_p_score_attribute_text_overlap, line 726](agent.py#L726); [P_p_case_sensitive_attribute_score, line 739](agent.py#L739); [P_p_build_seller_vocabulary_hyde_probe_query, line 1254](agent.py#L1254); [P_p_single_product_may_run_probe_by_time, line 1289](agent.py#L1289); [P_p_run_fast_accept_verification_probes, line 1332](agent.py#L1332); [P_p_apply_structured_attribute_coverage_gate, line 1360](agent.py#L1360); [V__word_attr_bonus, line 5851](agent.py#L5851).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
