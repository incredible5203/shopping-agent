# v-killer — version 4

Version: `06a625f1-6afc-73e6-8000-402d9859dd3f`. SHA-256: `2f182afc72d847541066155aa9c70123076c513ef00ee30c1a024c98f071d052`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,614 lines, 170 function/method definitions and 29 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 33](agent.py#L33).

Class structure: [cupboard_DataUtils](agent.py#L125), [Prompt](agent.py#L237), [Vocab](agent.py#L1235), [ExtTool](agent.py#L1324), [Challenge](agent.py#L1357), [JsonModel](agent.py#L1380), [Voucher](agent.py#L1437), [SubQuery](agent.py#L1497), [Query](agent.py#L1524), [Filter](agent.py#L1543), [Product](agent.py#L1583), [Weight](agent.py#L1645), [MiscUtil](agent.py#L1715), [ProxyUtil](agent.py#L1946), [EngineUtil](agent.py#L2120), [SegTree](agent.py#L2239) (first 16 classes).

Observed service route literals: `/search/find_product` (line 1327), `/search/view_product_information` (line 1332), `/inference/chat/completions` (line 1970).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 1951), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1951), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1951), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1951), `moonshotai/Kimi-K2.6-TEE` (line 1952), `moonshotai/Kimi-K2.5-TEE` (line 1952), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1953), `Qwen/Qwen3-32B-TEE` (line 1953), `google/gemma-4-31B-turbo-TEE` (line 1953).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 1951](agent.py#L1951); [deepseek-ai/DeepSeek-V3.1-TEE, line 1951](agent.py#L1951); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1951](agent.py#L1951); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1951](agent.py#L1951); [moonshotai/Kimi-K2.6-TEE, line 1952](agent.py#L1952); [moonshotai/Kimi-K2.5-TEE, line 1952](agent.py#L1952); [Qwen/Qwen3.5-397B-A17B-TEE, line 1953](agent.py#L1953); [Qwen/Qwen3-32B-TEE, line 1953](agent.py#L1953).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 2037](agent.py#L2037); [view, line 2063](agent.py#L2063).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [build_recovery_dialog, line 95](agent.py#L95); [build_recovery_dialog, line 100](agent.py#L100); [promptfy_price, line 2216](agent.py#L2216); [best_effort, line 2892](agent.py#L2892).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1327](agent.py#L1327); [/search/view_product_information, line 1332](agent.py#L1332).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
