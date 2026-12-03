# sharp — version 1

Version: `06a32a3b-32d8-7aa7-8000-0126ace3bfb7`. SHA-256: `9421640c4ceff2e5cb060f5a4f4264bc51229f0cebb4de85fdec6d60d85c011d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,982 lines, 709 function/method definitions and 56 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 9963](agent.py#L9963).

Class structure: [p_InferenceProfileMatrix](agent.py#L24), [p_DialogueRunState](agent.py#L117), [p_RequestsPerMinuteGate](agent.py#L128), [p_JournalingProxyHttpClient](agent.py#L160), [p_DialogueRunContext](agent.py#L187), [p_SingleProductRecommendationFlow](agent.py#L193), [_oroS_BestScaffoldVault](agent.py#L1521), [_oroS_BestLatticeProbe](agent.py#L1581), [_oroS_BestEchoRegistry](agent.py#L1614), [_oroS_BestPhaseStencil](agent.py#L1640), [_oroS_KokoOpenRouterModelResolver](agent.py#L1686), [_oroS__koko_AgentBenchSettings](agent.py#L1709), [_oroS_BestRateWindowKit](agent.py#L1819), [_oroS_BestProxyAuditLedger](agent.py#L1849), [_oroS_BestNormKit](agent.py#L1917), [_oroS_BestProductIdentityKit](agent.py#L1972) (first 16 classes).

Observed service route literals: `/search/find_product` (line 59), `/search/view_product_information` (line 518), `/inference/chat/completions` (line 978).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 20), `google/gemma-4-31B-turbo-TEE` (line 20), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 20), `deepseek/deepseek-v3.2` (line 21), `google/gemma-4-31b-it` (line 21), `deepseek/deepseek-chat-v3.1` (line 21), `z-ai/glm-5.1` (line 50).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 20](agent.py#L20); [google/gemma-4-31B-turbo-TEE, line 20](agent.py#L20); [deepseek-ai/DeepSeek-V3-0324-TEE, line 20](agent.py#L20); [deepseek/deepseek-v3.2, line 21](agent.py#L21); [google/gemma-4-31b-it, line 21](agent.py#L21); [deepseek/deepseek-chat-v3.1, line 21](agent.py#L21); [z-ai/glm-5.1, line 50](agent.py#L50).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [p_invoke_sandbox_tool_with_gap_and_retry, line 421](agent.py#L421); [acquire, line 158](agent.py#L158); [koko_acquire, line 2131](agent.py#L2131); [_koko_sleep_catalog_inter_call_gap, line 4726](agent.py#L4726); [acquire, line 6339](agent.py#L6339); [invoke_sandbox_tool_with_gap_and_retry, line 6464](agent.py#L6464); [p_invoke_sandbox_tool_with_gap_and_retry, line 433](agent.py#L433); [_koko_invoke_tool_with_backoff_retries, line 5813](agent.py#L5813).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [p_safe_rounded_heuristic_score_or_none, line 760](agent.py#L760); [p_top_alternate_listings_for_narration, line 1112](agent.py#L1112); [p_pick_alt_via_model, line 1131](agent.py#L1131); [p_append_single_product_alternatives_step, line 1424](agent.py#L1424); [_koko_model_pick, line 2513](agent.py#L2513); [_koko_attach_details_to_listing_summaries, line 5824](agent.py#L5824); [_koko_safe_blended_match_score, line 6186](agent.py#L6186); [attach_cached_details_to_listing_summaries, line 6625](agent.py#L6625).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 59](agent.py#L59); [/search/view_product_information, line 518](agent.py#L518).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [p_iterate_flat_attribute_pairs_from_detail, line 633](agent.py#L633); [p_score_attribute_text_overlap, line 656](agent.py#L656); [p_case_sensitive_attribute_score, line 669](agent.py#L669); [p_build_seller_vocabulary_hyde_probe_query, line 1246](agent.py#L1246); [p_single_product_may_run_probe_by_time, line 1281](agent.py#L1281); [p_run_fast_accept_verification_probes, line 1324](agent.py#L1324); [p_apply_structured_attribute_coverage_gate, line 1352](agent.py#L1352); [__getattr__, line 166](agent.py#L166).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
