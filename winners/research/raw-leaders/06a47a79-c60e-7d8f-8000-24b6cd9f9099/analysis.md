# keystone9 — version 1

Version: `06a47a79-c60e-7d8f-8000-24b6cd9f9099`. SHA-256: `d1afa7545ce4a3d67f7957ce7648af0e2e314bd66681a7d4dab5c735c2debefc`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 3,995 lines, 163 function/method definitions and 22 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 3974](agent.py#L3974).

Class structure: [Prompt](agent.py#L35), [Challenge](agent.py#L515), [Vocab](agent.py#L530), [JsonModel](agent.py#L570), [SubQuery](agent.py#L642), [VoucherOption](agent.py#L663), [QueryInfo](agent.py#L672), [SearchOption](agent.py#L682), [Product](agent.py#L733), [Weight](agent.py#L819), [MiscUtil](agent.py#L876), [ProxyUtil](agent.py#L961), [EngineUtil](agent.py#L1156), [SegTree](agent.py#L1401), [Debugger](agent.py#L1438), [Session](agent.py#L1480) (first 16 classes).

Observed service route literals: `/search/find_product` (line 19), `/search/view_product_information` (line 24), `/inference/chat/completions` (line 1026).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 986), `deepseek-ai/DeepSeek-V3.1-TEE` (line 986), `google/gemma-4-31B-turbo-TEE` (line 986), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 987), `Qwen/Qwen3-32B-TEE` (line 987), `moonshotai/Kimi-K2.6-TEE` (line 988), `moonshotai/Kimi-K2.5-TEE` (line 988), `Qwen/Qwen3.5-397B-A17B-TEE` (line 989), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 989).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 986](agent.py#L986); [deepseek-ai/DeepSeek-V3.1-TEE, line 986](agent.py#L986); [google/gemma-4-31B-turbo-TEE, line 986](agent.py#L986); [deepseek-ai/DeepSeek-V3-0324-TEE, line 987](agent.py#L987); [Qwen/Qwen3-32B-TEE, line 987](agent.py#L987); [moonshotai/Kimi-K2.6-TEE, line 988](agent.py#L988); [moonshotai/Kimi-K2.5-TEE, line 988](agent.py#L988); [Qwen/Qwen3.5-397B-A17B-TEE, line 989](agent.py#L989).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1110](agent.py#L1110); [view_products, line 1136](agent.py#L1136); [trigger_llm, line 1034](agent.py#L1034).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 1384](agent.py#L1384); [__proc_platform__, line 3258](agent.py#L3258); [__voucher_cart_llm_pick__, line 3424](agent.py#L3424).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 19](agent.py#L19); [/search/view_product_information, line 24](agent.py#L24).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
