# London — version 1

Version: `06a3e028-e3d9-7791-8000-c638a88dd49b`. SHA-256: `e7d411592a75b6a3d8307a20bdd28f208138aee13e28d0da7ff76f363c7ecd44`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 3,939 lines, 177 function/method definitions and 28 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 3918](agent.py#L3918).

Class structure: [Prompt](agent.py#L36), [Challenge](agent.py#L522), [Vocab](agent.py#L537), [JsonModel](agent.py#L577), [SubQuery](agent.py#L649), [VoucherOption](agent.py#L670), [QueryInfo](agent.py#L679), [SearchOption](agent.py#L689), [Product](agent.py#L737), [Weight](agent.py#L816), [MiscUtil](agent.py#L873), [ProxyUtil](agent.py#L958), [EngineUtil](agent.py#L1186), [SegTree](agent.py#L1431), [Debugger](agent.py#L1468), [Session](agent.py#L1525) (first 16 classes).

Observed service route literals: `/search/find_product` (line 20), `/search/view_product_information` (line 25), `/inference/chat/completions` (line 1040).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 964), `moonshotai/Kimi-K2.5-TEE` (line 964), `Qwen/Qwen3.5-397B-A17B-TEE` (line 966), `deepseek-ai/DeepSeek-V3.2-TEE` (line 968), `deepseek-ai/DeepSeek-V3.1-TEE` (line 968), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 968), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 968), `google/gemma-4-31B-turbo-TEE` (line 969), `Qwen/Qwen3-32B-TEE` (line 969), `deepseek/deepseek-v3.2` (line 972), `deepseek/deepseek-chat-v3.1` (line 972), `deepseek/deepseek-chat-v3-0324` (line 972), `google/gemma-4-31b-it` (line 973), `openai/gpt-oss-120b` (line 973), `moonshotai/kimi-k2.5` (line 973), `qwen/qwen3-32b` (line 973).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 964](agent.py#L964); [moonshotai/Kimi-K2.5-TEE, line 964](agent.py#L964); [Qwen/Qwen3.5-397B-A17B-TEE, line 966](agent.py#L966); [deepseek-ai/DeepSeek-V3.2-TEE, line 968](agent.py#L968); [deepseek-ai/DeepSeek-V3.1-TEE, line 968](agent.py#L968); [deepseek-ai/DeepSeek-V3-0324-TEE, line 968](agent.py#L968); [deepseek-ai/DeepSeek-R1-0528-TEE, line 968](agent.py#L968); [google/gemma-4-31B-turbo-TEE, line 969](agent.py#L969).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1136](agent.py#L1136); [view_products, line 1165](agent.py#L1165); [trigger_llm, line 1048](agent.py#L1048).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 1414](agent.py#L1414).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 20](agent.py#L20); [/search/view_product_information, line 25](agent.py#L25).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
