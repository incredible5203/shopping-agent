# SAgent — version 2

Version: `069fa2f7-2573-7863-8000-39da5eb5731f`. SHA-256: `e803bc5f2a841d9e13de196828eafb8a2fbadba297298fb19afac939a088699f`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 2,300 lines, 114 function/method definitions and 1 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 2260](agent.py#L2260).

Class structure: [_TelemetryClient](agent.py#L63).

Observed service route literals: `/search/find_product` (line 244), `/search/view_product_information` (line 293), `/inference/chat/completions` (line 220).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 126), `deepseek-ai/DeepSeek-V3.1-TEE` (line 127), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 128), `google/gemma-4-31B-turbo-TEE` (line 129).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [_RATE_HARD_CAP = 90, line 119](agent.py#L119).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 126](agent.py#L126); [deepseek-ai/DeepSeek-V3.1-TEE, line 127](agent.py#L127); [deepseek-ai/DeepSeek-V3-0324-TEE, line 128](agent.py#L128); [google/gemma-4-31B-turbo-TEE, line 129](agent.py#L129).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_acquire_rate_ticket, line 182](agent.py#L182); [_invoke_tool_throttled, line 192](agent.py#L192); [_invoke_tool_throttled, line 202](agent.py#L202); [_rotate_llm_completions, line 232](agent.py#L232).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_heuristic_relevance, line 1272](agent.py#L1272); [_log_single_pick_compare, line 1283](agent.py#L1283); [_hydrate_selection_rows, line 1500](agent.py#L1500); [_validate_same_shop_cart, line 2033](agent.py#L2033); [_log_multi_pick_compare, line 1304](agent.py#L1304); [_pipeline_voucher_mix, line 2096](agent.py#L2096).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 244](agent.py#L244); [/search/view_product_information, line 293](agent.py#L293).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_hyde_probe_tokens, line 1162](agent.py#L1162); [__getattr__, line 69](agent.py#L69).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
