# beautiful — version 3

Version: `06a26598-609c-72db-8000-27c2a1fa01a4`. SHA-256: `552ce5de3652d93370e2c4a7ae954c8c737a5fdf3d6580a2368d635b246df4b6`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 14,984 lines, 728 function/method definitions and 25 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 14964](agent.py#L14964).

Class structure: [P50_InferenceProfileMatrix](agent.py#L42), [P50_DialogueRunState](agent.py#L196), [P50_RequestsPerMinuteGate](agent.py#L216), [P50_JournalingProxyHttpClient](agent.py#L272), [P50_SameShopMultiSpecBundle](agent.py#L339), [P50_DialogueRunContext](agent.py#L347), [P50_SingleProductRecommendationFlow](agent.py#L361), [V49__CallThrottler](agent.py#L5483), [V49__InstrumentedProxy](agent.py#L5518), [V49__MultiSpecResult](agent.py#L7379), [V49__SessionState](agent.py#L7388), [S51_AgentSettings](agent.py#L8716), [S51_DifficultyPolicy](agent.py#L8797), [S51_PipelineClock](agent.py#L8868), [S51_HttpTransport](agent.py#L10385), [S51_SessionState](agent.py#L10794) (first 16 classes).

Observed service route literals: `/search/find_product` (line 117), `/inference/chat/completions` (line 5544), `/search/view_product_information` (line 12203).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 38), `google/gemma-4-31B-turbo-TEE` (line 38), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 38), `deepseek/deepseek-v3.2` (line 39), `google/gemma-4-31b-it` (line 39), `deepseek/deepseek-chat-v3.1` (line 39), `z-ai/glm-5.1` (line 108).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 38](agent.py#L38); [google/gemma-4-31B-turbo-TEE, line 38](agent.py#L38); [deepseek-ai/DeepSeek-V3-0324-TEE, line 38](agent.py#L38); [deepseek/deepseek-v3.2, line 39](agent.py#L39); [google/gemma-4-31b-it, line 39](agent.py#L39); [deepseek/deepseek-chat-v3.1, line 39](agent.py#L39); [z-ai/glm-5.1, line 108](agent.py#L108).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [V49__enforce_call_spacing, line 5571](agent.py#L5571); [P50_invoke_sandbox_tool_with_gap_and_retry, line 757](agent.py#L757); [acquire, line 5507](agent.py#L5507); [S51_netInferRespectMinGap, line 10477](agent.py#L10477); [S51_netWaitCatalogRateSlot, line 10587](agent.py#L10587); [acquire, line 263](agent.py#L263); [V49__invoke_tool, line 5590](agent.py#L5590); [S51_execute_throttled_sandbox_tool, line 10540](agent.py#L10540).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [V49__try_score, line 6261](agent.py#L6261); [V49__top_display_alts, line 6373](agent.py#L6373); [V49__emit_single_weigh, line 7490](agent.py#L7490); [S51_pipeSessionRuntimeSecs, line 8886](agent.py#L8886); [S51_pipeRemainingRuntimeSecs, line 8894](agent.py#L8894); [S51_pipeHasBroadenBudget, line 8903](agent.py#L8903); [S51_pipeProbeDeadlineOk, line 8911](agent.py#L8911); [S51_integrityIsValidCatalogPid, line 8924](agent.py#L8924).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 117](agent.py#L117); [/search/view_product_information, line 12203](agent.py#L12203).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [P50_iterate_flat_attribute_pairs_from_detail, line 1460](agent.py#L1460); [P50_score_attribute_text_overlap, line 1499](agent.py#L1499); [P50_score_case_sensitive_attribute_overlap, line 1520](agent.py#L1520); [P50_case_sensitive_attribute_score, line 1550](agent.py#L1550); [P50_probe_sorted_price_edges_for_specs, line 3140](agent.py#L3140); [P50_probe_price_edges_without_shop_filter, line 3151](agent.py#L3151); [P50_probe_price_edges_within_shop, line 3177](agent.py#L3177); [P50_build_seller_vocabulary_hyde_probe_query, line 3544](agent.py#L3544).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
