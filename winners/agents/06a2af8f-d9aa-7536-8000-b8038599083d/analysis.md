# illumine — version 2

Version: `06a2af8f-d9aa-7536-8000-b8038599083d`. SHA-256: `6187ca419e983238ddb0111352b51e0e1879fa3f08285b65281cf53c304a7b52`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 10,003 lines, 557 function/method definitions and 47 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 9996](agent.py#L9996).

Class structure: [P_ProxyCallAuditTrail](agent.py#L36), [P_ProxyClientWithAuditLogging](agent.py#L87), [P_ApiCallPacingController](agent.py#L129), [P_Pl2ProductDispatcher](agent.py#L1137), [S_BittobyModelCatalog](agent.py#L1344), [S_BittobyInferenceMatrix](agent.py#L1374), [S_BeaconIngressProbe](agent.py#L1402), [S_BeaconTelemetryLattice](agent.py#L1407), [S_RateLimiter](agent.py#L1520), [S_TracedHttpProxy](agent.py#L1552), [S_ShopResolutionResult](agent.py#L1579), [S_PipelineContext](agent.py#L1587), [S_BittobyOpenRouterProfile](agent.py#L1597), [S_BittobyInferenceSession](agent.py#L1609), [S_BittobyCatalogProbe](agent.py#L1631), [S_BittobyListingSanitizer](agent.py#L1655) (first 16 classes).

Observed service route literals: `/search/find_product` (line 1452), `/search/view_product_information` (line 4035), `/inference/chat/completions` (line 4212).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 1325), `google/gemma-4-31B-turbo-TEE` (line 1325), `deepseek/deepseek-v3.2` (line 1326), `google/gemma-4-31b-it` (line 1326), `deepseek/deepseek-chat-v3.1` (line 1326), `deepseek-ai/DeepSeek-V3.1-TEE` (line 4336), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 4336), `deepseek/deepseek-chat-v3-0324` (line 178).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 1325](agent.py#L1325); [google/gemma-4-31B-turbo-TEE, line 1325](agent.py#L1325); [deepseek/deepseek-v3.2, line 1326](agent.py#L1326); [google/gemma-4-31b-it, line 1326](agent.py#L1326); [deepseek/deepseek-chat-v3.1, line 1326](agent.py#L1326); [deepseek-ai/DeepSeek-V3.1-TEE, line 4336](agent.py#L4336); [deepseek-ai/DeepSeek-V3-0324-TEE, line 4336](agent.py#L4336); [deepseek/deepseek-chat-v3-0324, line 178](agent.py#L178).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [S_execute_registered_tool_call, line 1731](agent.py#L1731); [S_round_robin_wait, line 1939](agent.py#L1939); [V_snip_enforce_inter_tool_gap_d69bbba4, line 4716](agent.py#L4716); [block_until_slot, line 153](agent.py#L153); [_sleep_for_tool_gap, line 158](agent.py#L158); [acquire, line 1550](agent.py#L1550); [acquire, line 4620](agent.py#L4620); [P__pl2_llm_cycle_models_until, line 220](agent.py#L220).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [S_safe_heuristic_score, line 2336](agent.py#L2336); [V_snip_safe_score_e8057b04, line 6219](agent.py#L6219); [V__jet_try_voucher_knapsack_rrf_7f1221aa, line 9912](agent.py#L9912); [chat_completion, line 1627](agent.py#L1627); [S_pipeline_weigh_multi_product, line 3311](agent.py#L3311); [V_snip_weigh_multi_a6f24014, line 8231](agent.py#L8231).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1452](agent.py#L1452); [/search/view_product_information, line 4035](agent.py#L4035).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [P__pl2_attr_score, line 587](agent.py#L587); [P__pl2_case_attr_score, line 600](agent.py#L600); [P__pl2_attr_coverage, line 904](agent.py#L904); [P__pl2_product_probe_time_ok, line 1016](agent.py#L1016); [P__pl2_product_verification_probe, line 1084](agent.py#L1084); [S_iterate_detail_attribute_pairs, line 1968](agent.py#L1968); [S_attribute_relevance_score, line 1991](agent.py#L1991); [S_case_sensitive_attribute_score, line 2004](agent.py#L2004).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
