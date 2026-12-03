# YouKnowIt — version 5

Version: `06a1c33a-18a8-748e-8000-f2cc51456165`. SHA-256: `562a5d7babdd9e953fb38caa8f2d82f7a65d77434a49f593e0306ad7d6e02c08`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,225 lines, 366 function/method definitions and 9 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11215](agent.py#L11215).

Class structure: [_CallThrottler](agent.py#L487), [_InstrumentedProxy](agent.py#L562), [_MultiSpecResult](agent.py#L3569), [_SessionState](agent.py#L3579), [CobaltConfig](agent.py#L6443), [CobaltDifficultyPolicy](agent.py#L6710), [CobaltClock](agent.py#L6950), [CobaltTransport](agent.py#L8836), [CobaltDialog](agent.py#L9312).

Observed service route literals: `/search/find_product` (line 129), `/inference/chat/completions` (line 601), `/search/view_product_information` (line 913).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 35), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 37), `google/gemma-4-31B-turbo-TEE` (line 38), `deepseek/deepseek-v3.2` (line 46), `google/gemma-4-31b-it` (line 48), `deepseek/deepseek-chat-v3.1` (line 50).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 35](agent.py#L35); [deepseek-ai/DeepSeek-V3-0324-TEE, line 37](agent.py#L37); [google/gemma-4-31B-turbo-TEE, line 38](agent.py#L38); [deepseek/deepseek-v3.2, line 46](agent.py#L46); [google/gemma-4-31b-it, line 48](agent.py#L48); [deepseek/deepseek-chat-v3.1, line 50](agent.py#L50).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_enforce_call_spacing, line 647](agent.py#L647); [_cobalt_net_infer_respect_min_gap, line 8960](agent.py#L8960); [_cobalt_net_wait_catalog_rate_slot, line 9073](agent.py#L9073); [acquire, line 516](agent.py#L516); [execute_throttled_sandbox_tool, line 9009](agent.py#L9009); [_invoke_tool, line 670](agent.py#L670); [execute_throttled_sandbox_tool, line 9049](agent.py#L9049).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_try_score, line 1690](agent.py#L1690); [_top_display_alts, line 1852](agent.py#L1852); [_emit_single_weigh, line 3762](agent.py#L3762); [_cobalt_llm_chat_completion, line 8891](agent.py#L8891); [_cobalt_pipe_narrate, line 9634](agent.py#L9634); [_cobalt_pipe_emit_single_comparison_step, line 10048](agent.py#L10048); [_cobalt_score_safe_score, line 10381](agent.py#L10381); [_cobalt_pipe_enrich_rows_for_narration, line 10437](agent.py#L10437).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 129](agent.py#L129); [/search/view_product_information, line 913](agent.py#L913).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_score_attr_overlap, line 1067](agent.py#L1067); [_probe_price_edges, line 2294](agent.py#L2294); [_probe_price_edges_base, line 2301](agent.py#L2301); [_probe_shop_price_edges, line 2329](agent.py#L2329); [_probe_product_price_span, line 2341](agent.py#L2341); [_cobalt_score_detail_attr_values, line 7936](agent.py#L7936); [_cobalt_score_query_attr_tokens, line 7993](agent.py#L7993); [_cobalt_score_attribute_coverage_ratio, line 8009](agent.py#L8009).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
