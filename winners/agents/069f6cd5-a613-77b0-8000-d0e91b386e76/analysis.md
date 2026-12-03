# race — version 2

Version: `069f6cd5-a613-77b0-8000-d0e91b386e76`. SHA-256: `4ccce83fb9fb84427d1011588188c0048320258c03a5c7b985cf05df95958840`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,315 lines, 114 function/method definitions and 1 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4246](agent.py#L4246).

Class structure: [_LoggingProxyClient](agent.py#L174).

Observed service route literals: `/search/find_product` (line 31), `/search/view_product_information` (line 1775), `/inference/chat/completions` (line 2436).

Observed model literals: `Qwen/Qwen3-32B-TEE` (line 37), `openai/gpt-oss-120b-TEE` (line 38), `deepseek-ai/DeepSeek-V3.1-TEE` (line 261), `google/gemma-4-31B-turbo-TEE` (line 263).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [_PROBLEM_SOFT_DEADLINE_SECS = 250.0, line 27](agent.py#L27).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [Qwen/Qwen3-32B-TEE, line 37](agent.py#L37); [openai/gpt-oss-120b-TEE, line 38](agent.py#L38); [deepseek-ai/DeepSeek-V3.1-TEE, line 261](agent.py#L261); [google/gemma-4-31B-turbo-TEE, line 263](agent.py#L263).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_wait_for_oro_request_slot, line 525](agent.py#L525); [safe_tool_call, line 540](agent.py#L540); [safe_tool_call, line 558](agent.py#L558).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_safe_score, line 1634](agent.py#L1634); [_emit_weighing_step, line 1653](agent.py#L1653); [_verify_shop_cart_budget, line 3678](agent.py#L3678); [_emit_weighing_step_multi, line 1720](agent.py#L1720).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 31](agent.py#L31); [/search/view_product_information, line 1775](agent.py#L1775).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_score_standard_attributes, line 910](agent.py#L910); [_score_product_case_attributes, line 925](agent.py#L925); [_attribute_coverage_ratio, line 1611](agent.py#L1611); [_voucher_probe_sort_variants, line 3605](agent.py#L3605); [__getattr__, line 178](agent.py#L178).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
