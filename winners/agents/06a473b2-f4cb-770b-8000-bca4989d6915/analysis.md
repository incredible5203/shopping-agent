# KKK — version 7

Version: `06a473b2-f4cb-770b-8000-bca4989d6915`. SHA-256: `23dab0b8f9cb91d696f88f7305bec6bbe3f5ff930be5ad8cbf3d442ea3889b2e`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,456 lines, 406 function/method definitions and 60 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7444](agent.py#L7444).

Class structure: [Prompt](agent.py#L37), [Challenge](agent.py#L581), [Vocab](agent.py#L596), [JsonModel](agent.py#L639), [SubQuery](agent.py#L711), [VoucherOption](agent.py#L732), [QueryInfo](agent.py#L741), [SearchOption](agent.py#L753), [Product](agent.py#L799), [Weight](agent.py#L878), [MiscUtil](agent.py#L936), [ProxyUtil](agent.py#L1022), [EngineUtil](agent.py#L1207), [SegTree](agent.py#L1452), [Debugger](agent.py#L1489), [Session](agent.py#L1527) (first 16 classes).

Observed service route literals: `/search/find_product` (line 24), `/search/view_product_information` (line 28), `/inference/chat/completions` (line 1056).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1027), `moonshotai/Kimi-K2.5-TEE` (line 1027), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1029), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1031), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1031), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1031), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1031), `google/gemma-4-31B-turbo-TEE` (line 1032), `Qwen/Qwen3-32B-TEE` (line 1032), `deepseek/deepseek-v3.2` (line 3608), `deepseek/deepseek-chat-v3.1` (line 3608), `deepseek/deepseek-chat-v3-0324` (line 3608), `google/gemma-4-31b-it` (line 3608), `openai/gpt-oss-120b` (line 3608), `moonshotai/kimi-k2.5` (line 3608), `qwen/qwen3-32b` (line 3608).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1027](agent.py#L1027); [moonshotai/Kimi-K2.5-TEE, line 1027](agent.py#L1027); [Qwen/Qwen3.5-397B-A17B-TEE, line 1029](agent.py#L1029); [deepseek-ai/DeepSeek-V3.2-TEE, line 1031](agent.py#L1031); [deepseek-ai/DeepSeek-V3.1-TEE, line 1031](agent.py#L1031); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1031](agent.py#L1031); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1031](agent.py#L1031); [google/gemma-4-31B-turbo-TEE, line 1032](agent.py#L1032).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1133](agent.py#L1133); [view_products, line 1159](agent.py#L1159); [find_products, line 3672](agent.py#L3672); [view_products, line 3694](agent.py#L3694); [find_products, line 5840](agent.py#L5840); [view_products, line 5864](agent.py#L5864); [trigger_llm, line 3637](agent.py#L3637); [trigger_llm, line 5799](agent.py#L5799).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 1435](agent.py#L1435); [promptfy_price, line 3949](agent.py#L3949); [promptfy_price, line 6068](agent.py#L6068).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 24](agent.py#L24); [/search/view_product_information, line 28](agent.py#L28).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
