# prov3 — version 2

Version: `069f5e18-bcf4-78b8-8000-0dc4b491a3cf`. SHA-256: `47fd5fc2edcc775036a6db638e6e2f4d101a90b9a71076a8066a47b837fd79e9`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,214 lines, 121 function/method definitions and 2 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4178](agent.py#L4178).

Class structure: [AuroraSettings](agent.py#L104), [RunContext](agent.py#L1431).

Observed service route literals: `/search/find_product` (line 1170), `/inference/chat/completions` (line 1296), `/search/view_product_information` (line 4128).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 141), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 142), `google/gemma-4-31B-turbo-TEE` (line 143).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 141](agent.py#L141); [deepseek-ai/DeepSeek-V3-0324-TEE, line 142](agent.py#L142); [google/gemma-4-31B-turbo-TEE, line 143](agent.py#L143).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [aurora_wait_rpm, line 1159](agent.py#L1159); [aurora_post_inference, line 1179](agent.py#L1179); [call_tool, line 1210](agent.py#L1210); [call_tool, line 1224](agent.py#L1224).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [narrate, line 2014](agent.py#L2014); [enrich_for_narration, line 2094](agent.py#L2094); [_safe_score, line 2141](agent.py#L2141); [_emit_weighing_step, line 2164](agent.py#L2164); [_emit_weighing_step_multi, line 2234](agent.py#L2234).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1170](agent.py#L1170); [/search/view_product_information, line 4128](agent.py#L4128).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
