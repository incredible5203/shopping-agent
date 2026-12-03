# I-believe — version 17

Version: `06a9ee3a-cf6c-7879-8000-69736e1467e7`. SHA-256: `8ab2b8f798a160da36a963023f4be23c1957c7b43c3aa368dd667db61d705614`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,597 lines, 538 function/method definitions and 71 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11575](agent.py#L11575).

Class structure: [_NoopTraceStore](agent.py#L40), [Prompt](agent.py#L83), [Vocab](agent.py#L1298), [ExtTool](agent.py#L1393), [Challenge](agent.py#L1412), [JsonModel](agent.py#L1431), [Voucher](agent.py#L1482), [SubQuery](agent.py#L1542), [Query](agent.py#L1563), [Filter](agent.py#L1576), [Product](agent.py#L1614), [Weight](agent.py#L1675), [MiscUtil](agent.py#L1743), [ProxyUtil](agent.py#L1972), [EngineUtil](agent.py#L2136), [SegTree](agent.py#L2253) (first 16 classes).

Observed service route literals: `/search/find_product` (line 8944), `/search/view_product_information` (line 8948), `/inference/chat/completions` (line 1992).

Observed model literals: `deepseek/deepseek-v3.2` (line 1976), `moonshotai/kimi-k2.6` (line 1976), `z-ai/glm-5.1` (line 1976), `deepseek/deepseek-chat-v3.1` (line 1976), `deepseek/deepseek-chat-v3-0324` (line 1976), `deepseek/deepseek-r1-0528` (line 1976), `qwen/qwen3.5-397b-a17b` (line 1976), `qwen/qwen3-32b` (line 1976), `google/gemma-4-31b-it` (line 1976), `moonshotai/Kimi-K2.6-TEE` (line 5204), `Qwen/Qwen3.5-397B-A17B-TEE` (line 5204), `deepseek-ai/DeepSeek-V3.2-TEE` (line 5204), `google/gemma-4-31B-turbo-TEE` (line 5204), `Qwen/Qwen3-32B-TEE` (line 5204), `openai/gpt-oss-120b` (line 5205), `z-ai/glm-5.2` (line 9802).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 1976](agent.py#L1976); [moonshotai/kimi-k2.6, line 1976](agent.py#L1976); [z-ai/glm-5.1, line 1976](agent.py#L1976); [deepseek/deepseek-chat-v3.1, line 1976](agent.py#L1976); [deepseek/deepseek-chat-v3-0324, line 1976](agent.py#L1976); [deepseek/deepseek-r1-0528, line 1976](agent.py#L1976); [qwen/qwen3.5-397b-a17b, line 1976](agent.py#L1976); [qwen/qwen3-32b, line 1976](agent.py#L1976).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 2059](agent.py#L2059); [view, line 2085](agent.py#L2085); [find_products, line 5396](agent.py#L5396); [view_products, line 5432](agent.py#L5432); [search, line 9843](agent.py#L9843); [view, line 9864](agent.py#L9864); [trigger_llm, line 5307](agent.py#L5307).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [V___empty_task_dialog__, line 9017](agent.py#L9017); [_product_pipeline_main, line 11501](agent.py#L11501); [_shop_pipeline_main, line 11524](agent.py#L11524); [_voucher_pipeline_main, line 11563](agent.py#L11563); [agent_main, line 11587](agent.py#L11587); [promptfy_price, line 5169](agent.py#L5169); [V___recover_query__, line 8984](agent.py#L8984); [promptfy_price, line 9984](agent.py#L9984).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 8944](agent.py#L8944); [/search/view_product_information, line 8948](agent.py#L8948).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [V_Agent.__identify_challenge__, line 11556](agent.py#L11556).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
