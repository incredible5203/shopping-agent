# VALID — version 2

Version: `06a9b0a9-3b07-7f8c-8000-a76e9af99510`. SHA-256: `4c83b4a8c0bb7fb0ee52bcaa6a4dc5b61cd291cca2193d489419a6165a291c49`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 2,299 lines, 174 function/method definitions and 27 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 14](agent.py#L14).

Class structure: [Prompt](agent.py#L51), [Vocab](agent.py#L230), [ExtTool](agent.py#L248), [Challenge](agent.py#L261), [JsonModel](agent.py#L274), [Voucher](agent.py#L304), [SubQuery](agent.py#L344), [Query](agent.py#L358), [Filter](agent.py#L367), [Product](agent.py#L388), [Weight](agent.py#L431), [MiscUtil](agent.py#L460), [ProxyUtil](agent.py#L628), [EngineUtil](agent.py#L723), [SegTree](agent.py#L798), [Debuggable](agent.py#L837) (first 16 classes).

Observed service route literals: `/search/find_product` (line 251), `/search/view_product_information` (line 255), `/inference/chat/completions` (line 653).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 631), `deepseek-ai/DeepSeek-V3.1-TEE` (line 631), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 631), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 631), `moonshotai/Kimi-K2.6-TEE` (line 631), `moonshotai/Kimi-K2.5-TEE` (line 631), `Qwen/Qwen3.5-397B-A17B-TEE` (line 631), `Qwen/Qwen3-32B-TEE` (line 631), `google/gemma-4-31B-turbo-TEE` (line 631).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 631](agent.py#L631); [deepseek-ai/DeepSeek-V3.1-TEE, line 631](agent.py#L631); [deepseek-ai/DeepSeek-V3-0324-TEE, line 631](agent.py#L631); [deepseek-ai/DeepSeek-R1-0528-TEE, line 631](agent.py#L631); [moonshotai/Kimi-K2.6-TEE, line 631](agent.py#L631); [moonshotai/Kimi-K2.5-TEE, line 631](agent.py#L631); [Qwen/Qwen3.5-397B-A17B-TEE, line 631](agent.py#L631); [Qwen/Qwen3-32B-TEE, line 631](agent.py#L631).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 682](agent.py#L682); [view, line 701](agent.py#L701).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 788](agent.py#L788); [add_tool_result, line 859](agent.py#L859); [__bundle_select__, line 1700](agent.py#L1700); [__select__, line 1959](agent.py#L1959).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 251](agent.py#L251); [/search/view_product_information, line 255](agent.py#L255).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
