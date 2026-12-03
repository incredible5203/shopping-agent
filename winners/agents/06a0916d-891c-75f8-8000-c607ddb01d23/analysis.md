# 722 — version 1

Version: `06a0916d-891c-75f8-8000-c607ddb01d23`. SHA-256: `dc7b9558656fd855be8010ed887f110c33cbab0f59db3ddea49c8c7e925ea885`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,699 lines, 228 function/method definitions and 4 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6697](agent.py#L6697).

Class structure: [_RateLimiter](agent.py#L390), [_TracedProxy](agent.py#L465), [_ShopResult](agent.py#L3646), [_PipeCtx](agent.py#L3656).

Observed service route literals: `/search/find_product` (line 126), `/inference/chat/completions` (line 504), `/search/view_product_information` (line 832).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 31), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 33), `google/gemma-4-31B-turbo-TEE` (line 34), `deepseek/deepseek-v3.2` (line 42), `google/gemma-4-31b-it` (line 44), `deepseek/deepseek-chat-v3.1` (line 46).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 31](agent.py#L31); [deepseek-ai/DeepSeek-V3-0324-TEE, line 33](agent.py#L33); [google/gemma-4-31B-turbo-TEE, line 34](agent.py#L34); [deepseek/deepseek-v3.2, line 42](agent.py#L42); [google/gemma-4-31b-it, line 44](agent.py#L44); [deepseek/deepseek-chat-v3.1, line 46](agent.py#L46).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_tool_api_enforce_spacing, line 557](agent.py#L557); [acquire, line 419](agent.py#L419); [_call_api, line 582](agent.py#L582).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_safe_score, line 1628](agent.py#L1628); [_m_top_alternatives_for_narration, line 1790](agent.py#L1790); [_pipe_weigh_single, line 3838](agent.py#L3838); [_pipe_weigh_multi, line 3908](agent.py#L3908).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 126](agent.py#L126); [/search/view_product_information, line 832](agent.py#L832).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_score, line 996](agent.py#L996); [_case_attr_score, line 1011](agent.py#L1011); [_candidate_clip_attributes, line 1180](agent.py#L1180); [_probe_edges, line 2247](agent.py#L2247); [_probe_edges_base, line 2254](agent.py#L2254); [_probe_edges_shop, line 2282](agent.py#L2282); [_attr_coverage, line 3541](agent.py#L3541); [_product_probe_time_ok, line 3574](agent.py#L3574).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
