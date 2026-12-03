# 0_0 — version 5

Version: `06a69f92-6b01-7464-8000-3d2846205306`. SHA-256: `adb3c57b23fabc6c6da4ad8b75c9d7f17a78b2be39e8e18fd149f8f4b4ca8587`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,949 lines, 394 function/method definitions and 49 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4531](agent.py#L4531).

Class structure: [ShoppingTaskType](agent.py#L53), [Vocab](agent.py#L80), [JsonModel](agent.py#L121), [VoucherOption](agent.py#L171), [SubQuery](agent.py#L187), [SearchOption](agent.py#L201), [Weight](agent.py#L244), [Product](agent.py#L289), [QueryInfo](agent.py#L354), [MiscUtil](agent.py#L368), [EngineUtil](agent.py#L439), [ProxyUtil](agent.py#L644), [SegTree](agent.py#L906), [Debugger](agent.py#L932), [SearchSession](agent.py#L981), [Prompt](agent.py#L1314) (first 16 classes).

Observed service route literals: `/search/find_product` (line 4537), `/search/view_product_information` (line 4541), `/inference/chat/completions` (line 753).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 660), `moonshotai/Kimi-K2.5-TEE` (line 660), `Qwen/Qwen3.5-397B-A17B-TEE` (line 662), `deepseek-ai/DeepSeek-V3.2-TEE` (line 664), `deepseek-ai/DeepSeek-V3.1-TEE` (line 664), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 664), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 664), `google/gemma-4-31B-turbo-TEE` (line 665), `Qwen/Qwen3-32B-TEE` (line 665), `deepseek/deepseek-v3.2` (line 668), `deepseek/deepseek-chat-v3.1` (line 668), `deepseek/deepseek-chat-v3-0324` (line 668), `google/gemma-4-31b-it` (line 669), `openai/gpt-oss-120b` (line 669), `moonshotai/kimi-k2.5` (line 669), `qwen/qwen3-32b` (line 669).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 660](agent.py#L660); [moonshotai/Kimi-K2.5-TEE, line 660](agent.py#L660); [Qwen/Qwen3.5-397B-A17B-TEE, line 662](agent.py#L662); [deepseek-ai/DeepSeek-V3.2-TEE, line 664](agent.py#L664); [deepseek-ai/DeepSeek-V3.1-TEE, line 664](agent.py#L664); [deepseek-ai/DeepSeek-V3-0324-TEE, line 664](agent.py#L664); [deepseek-ai/DeepSeek-R1-0528-TEE, line 664](agent.py#L664); [google/gemma-4-31B-turbo-TEE, line 665](agent.py#L665).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 836](agent.py#L836); [view_products, line 857](agent.py#L857); [find_products, line 5210](agent.py#L5210); [view_products, line 5231](agent.py#L5231); [trigger_llm, line 760](agent.py#L760); [trigger_llm, line 5175](agent.py#L5175).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 629](agent.py#L629); [promptfy_price, line 5460](agent.py#L5460); [add_tool_result, line 5615](agent.py#L5615); [__product_vsf__, line 6491](agent.py#L6491); [_shop_verify, line 3220](agent.py#L3220); [verify_product_pick, line 5538](agent.py#L5538).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 4537](agent.py#L4537); [/search/view_product_information, line 4541](agent.py#L4541).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [t34_ProductAgent.__identify_challenge__, line 6837](agent.py#L6837); [QueryPipeline._identify_task_type, line 6911](agent.py#L6911).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
