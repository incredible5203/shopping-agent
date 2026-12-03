# titan — version 1

Version: `06a39724-b1c3-74b6-8000-5537191736ab`. SHA-256: `c3b7dec73bb47cadb88fa23cdee66ef60229c9ab1af71ac5558da40e2ca462eb`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,281 lines, 463 function/method definitions and 19 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12274](agent.py#L12274).

Class structure: [_WorkbenchConfig](agent.py#L123), [RazgrizPrompts](agent.py#L203), [_RateLimiter](agent.py#L517), [_TracedProxy](agent.py#L560), [_ShopResult](agent.py#L3441), [_EmptyProblemDataProcessor](agent.py#L3450), [_QueryTextAnalyzer](agent.py#L3591), [_SearchParamSanitizer](agent.py#L3640), [_PipeCtx](agent.py#L3689), [_SingleProductOrchestrator](agent.py#L4959), [P50_InferenceProfileMatrix](agent.py#L6964), [P50_DialogueRunState](agent.py#L7118), [P50_RequestsPerMinuteGate](agent.py#L7138), [P50_JournalingProxyHttpClient](agent.py#L7194), [P50_SameShopMultiSpecBundle](agent.py#L7261), [P50_DialogueRunContext](agent.py#L7269) (first 16 classes).

Observed service route literals: `/search/find_product` (line 7039), `/search/view_product_information` (line 854), `/inference/chat/completions` (line 1313).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 30), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 32), `google/gemma-4-31B-turbo-TEE` (line 33), `deepseek/deepseek-v3.2` (line 41), `google/gemma-4-31b-it` (line 43), `deepseek/deepseek-chat-v3.1` (line 45), `z-ai/glm-5.1` (line 7030).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 30](agent.py#L30); [deepseek-ai/DeepSeek-V3-0324-TEE, line 32](agent.py#L32); [google/gemma-4-31B-turbo-TEE, line 33](agent.py#L33); [deepseek/deepseek-v3.2, line 41](agent.py#L41); [google/gemma-4-31b-it, line 43](agent.py#L43); [deepseek/deepseek-chat-v3.1, line 45](agent.py#L45); [z-ai/glm-5.1, line 7030](agent.py#L7030).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_tool_retry_backoff_sleep, line 641](agent.py#L641); [_respect_registered_tool_gap, line 628](agent.py#L628); [acquire, line 549](agent.py#L549); [P50_invoke_sandbox_tool_with_gap_and_retry, line 7679](agent.py#L7679); [acquire, line 7185](agent.py#L7185); [P50_invoke_sandbox_tool_with_gap_and_retry, line 7695](agent.py#L7695).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_oro_record_search, line 283](agent.py#L283); [_oro_reset_problem, line 292](agent.py#L292); [_oro_run_unrecorded_search, line 303](agent.py#L303); [_oro_pick_alt_via_model, line 335](agent.py#L335); [_enrich_prime_detail_cache, line 900](agent.py#L900); [_safe_score, line 1674](agent.py#L1674); [_m_top_alternatives_for_narration, line 1800](agent.py#L1800); [_pipe_weigh_single, line 3878](agent.py#L3878).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 7039](agent.py#L7039); [/search/view_product_information, line 854](agent.py#L854).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_score, line 1027](agent.py#L1027); [_case_attr_score, line 1042](agent.py#L1042); [_candidate_bounded_attribute_slice, line 1208](agent.py#L1208); [_probe_edges, line 2142](agent.py#L2142); [_probe_edges_base, line 2149](agent.py#L2149); [_probe_edges_shop, line 2177](agent.py#L2177); [_attr_coverage, line 3336](agent.py#L3336); [_product_probe_time_ok, line 3369](agent.py#L3369).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
