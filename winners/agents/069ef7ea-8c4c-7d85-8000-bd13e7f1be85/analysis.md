# Deep — version 2

Version: `069ef7ea-8c4c-7d85-8000-bd13e7f1be85`. SHA-256: `7200d90576fe0408ec4da54222cf61eebe89896a5f059b90d143e2fec548e639`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 2,506 lines, 62 function/method definitions and 0 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 2435](agent.py#L2435).

Observed service route literals: `/inference/chat/completions` (line 1789), `/search/find_product` (line 368), `/search/view_product_information` (line 1133).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 64), `openai/gpt-oss-120b-TEE` (line 66), `Qwen/Qwen3-235B-A22B-Instruct-2507-TEE` (line 69).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [_PROBLEM_SOFT_DEADLINE_SECS = 250.0, line 27](agent.py#L27).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 64](agent.py#L64); [openai/gpt-oss-120b-TEE, line 66](agent.py#L66); [Qwen/Qwen3-235B-A22B-Instruct-2507-TEE, line 69](agent.py#L69).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_wait_for_oro_request_slot, line 305](agent.py#L305); [safe_tool_call, line 320](agent.py#L320); [safe_tool_call, line 338](agent.py#L338).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 368](agent.py#L368); [/search/view_product_information, line 1133](agent.py#L1133).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_score_standard_attributes, line 688](agent.py#L688); [_score_product_case_attributes, line 703](agent.py#L703).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
