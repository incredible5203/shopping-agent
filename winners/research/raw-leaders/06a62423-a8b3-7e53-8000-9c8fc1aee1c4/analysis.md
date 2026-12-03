# dcoo — version 1

Version: `06a62423-a8b3-7e53-8000-9c8fc1aee1c4`. SHA-256: `773cbf9f11ca6789e25b5879a3756a5739fa1ba48c337899156088a645ca124d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 3,722 lines, 144 function/method definitions and 23 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 25](agent.py#L25).

Class structure: [Prompt](agent.py#L56), [Vocab](agent.py#L1044), [Challenge](agent.py#L1128), [JsonModel](agent.py#L1146), [Voucher](agent.py#L1198), [SubQuery](agent.py#L1253), [Query](agent.py#L1275), [Filter](agent.py#L1288), [Product](agent.py#L1322), [Weight](agent.py#L1377), [MiscUtil](agent.py#L1441), [ProxyUtil](agent.py#L1657), [ExtTool](agent.py#L1819), [EngineUtil](agent.py#L1839), [SegTree](agent.py#L1953), [Stoppable](agent.py#L2012) (first 16 classes).

Observed service route literals: `/search/find_product` (line 1822), `/search/view_product_information` (line 1827), `/inference/chat/completions` (line 1681).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 1662), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1662), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1662), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1662), `moonshotai/Kimi-K2.6-TEE` (line 1663), `moonshotai/Kimi-K2.5-TEE` (line 1663), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1664), `Qwen/Qwen3-32B-TEE` (line 1664), `google/gemma-4-31B-turbo-TEE` (line 1664).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 1662](agent.py#L1662); [deepseek-ai/DeepSeek-V3.1-TEE, line 1662](agent.py#L1662); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1662](agent.py#L1662); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1662](agent.py#L1662); [moonshotai/Kimi-K2.6-TEE, line 1663](agent.py#L1663); [moonshotai/Kimi-K2.5-TEE, line 1663](agent.py#L1663); [Qwen/Qwen3.5-397B-A17B-TEE, line 1664](agent.py#L1664); [Qwen/Qwen3-32B-TEE, line 1664](agent.py#L1664).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 1742](agent.py#L1742); [view, line 1767](agent.py#L1767).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 1935](agent.py#L1935); [add_tool_result, line 2046](agent.py#L2046).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1822](agent.py#L1822); [/search/view_product_information, line 1827](agent.py#L1827).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
