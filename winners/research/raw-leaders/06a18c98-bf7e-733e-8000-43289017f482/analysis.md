# YYY — version 10

Version: `06a18c98-bf7e-733e-8000-43289017f482`. SHA-256: `5705f3b55b829aad012b248c22e825fbaa12c840e9d3d1d5495a53f737f4b9ef`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 3,394 lines, 229 function/method definitions and 9 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 3392](agent.py#L3392).

Class structure: [_WorkbenchConfig](agent.py#L48), [_RateLimiter](agent.py#L203), [_TracedProxy](agent.py#L236), [_ShopResult](agent.py#L2043), [SessionTape](agent.py#L2053), [_PipeCtx](agent.py#L2057), [BenchRunController](agent.py#L2078), [_SingleProductOrchestrator](agent.py#L2700), [_AbortPipeline](agent.py#L2702).

Observed service route literals: `/search/find_product` (line 52), `/search/view_product_information` (line 452), `/inference/chat/completions` (line 1959).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 27), `google/gemma-4-31B-turbo-TEE` (line 27), `deepseek/deepseek-v3.2` (line 28), `google/gemma-4-31b-it` (line 28), `deepseek/deepseek-chat-v3.2` (line 28).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 27](agent.py#L27); [google/gemma-4-31B-turbo-TEE, line 27](agent.py#L27); [deepseek/deepseek-v3.2, line 28](agent.py#L28); [google/gemma-4-31b-it, line 28](agent.py#L28); [deepseek/deepseek-chat-v3.2, line 28](agent.py#L28).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_enforce_inter_tool_gap, line 281](agent.py#L281); [acquire, line 233](agent.py#L233); [_execute_tool_with_exponential_backoff, line 296](agent.py#L296).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_enrich_listings, line 484](agent.py#L484); [_safe_score, line 984](agent.py#L984); [_m_top_alternatives_for_narration, line 1061](agent.py#L1061); [_pipe_weigh_single, line 2202](agent.py#L2202); [_pipe_weigh_multi, line 2224](agent.py#L2224).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 52](agent.py#L52); [/search/view_product_information, line 452](agent.py#L452).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_flatten_attribute_blob_into, line 563](agent.py#L563); [_attr_score, line 585](agent.py#L585); [_case_attr_score, line 598](agent.py#L598); [_bounded_attribute_blob, line 748](agent.py#L748); [_probe_edges, line 1288](agent.py#L1288); [_probe_edges_base, line 1291](agent.py#L1291); [_probe_edges_shop, line 1309](agent.py#L1309); [_attr_coverage, line 1985](agent.py#L1985).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
