# toporo — version 1

Version: `06a63b16-bf9e-7f05-8000-e4e57df14e4c`. SHA-256: `5b4faf5fbf75d00d2b8c39382d06449aaf44812bd1380d004e78f13e08fb68aa`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 20,699 lines, 953 function/method definitions and 129 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 20662](agent.py#L20662).

Class structure: [ShoppingTaskType](agent.py#L40), [Vocab](agent.py#L65), [JsonModel](agent.py#L116), [VoucherOption](agent.py#L188), [SubQuery](agent.py#L206), [SearchOption](agent.py#L227), [Weight](agent.py#L280), [Product](agent.py#L338), [QueryInfo](agent.py#L421), [MiscUtil](agent.py#L436), [EngineUtil](agent.py#L521), [ProxyUtil](agent.py#L817), [Debugger](agent.py#L1074), [SearchSession](agent.py#L1132), [Prompt](agent.py#L1465), [QueryPipeline](agent.py#L2231) (first 16 classes).

Observed service route literals: `/search/find_product` (line 4000), `/search/view_product_information` (line 4005), `/inference/chat/completions` (line 940).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 834), `moonshotai/Kimi-K2.5-TEE` (line 834), `Qwen/Qwen3.5-397B-A17B-TEE` (line 836), `deepseek-ai/DeepSeek-V3.2-TEE` (line 838), `deepseek-ai/DeepSeek-V3.1-TEE` (line 838), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 838), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 838), `google/gemma-4-31B-turbo-TEE` (line 839), `Qwen/Qwen3-32B-TEE` (line 839), `deepseek/deepseek-v3.2` (line 842), `deepseek/deepseek-chat-v3.1` (line 842), `deepseek/deepseek-chat-v3-0324` (line 842), `google/gemma-4-31b-it` (line 843), `openai/gpt-oss-120b` (line 843), `moonshotai/kimi-k2.5` (line 843), `qwen/qwen3-32b` (line 843).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 834](agent.py#L834); [moonshotai/Kimi-K2.5-TEE, line 834](agent.py#L834); [Qwen/Qwen3.5-397B-A17B-TEE, line 836](agent.py#L836); [deepseek-ai/DeepSeek-V3.2-TEE, line 838](agent.py#L838); [deepseek-ai/DeepSeek-V3.1-TEE, line 838](agent.py#L838); [deepseek-ai/DeepSeek-V3-0324-TEE, line 838](agent.py#L838); [deepseek-ai/DeepSeek-R1-0528-TEE, line 838](agent.py#L838); [google/gemma-4-31B-turbo-TEE, line 839](agent.py#L839).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1037](agent.py#L1037); [view_products, line 1065](agent.py#L1065); [find_products, line 4999](agent.py#L4999); [view_products, line 5027](agent.py#L5027); [find_products, line 8271](agent.py#L8271); [view_products, line 8293](agent.py#L8293); [find_products, line 10184](agent.py#L10184); [view_products, line 10208](agent.py#L10208).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [module configuration, line 11358](agent.py#L11358); [_ens_cap_proxy, line 20522](agent.py#L20522); [promptfy_price, line 802](agent.py#L802); [promptfy_price, line 4769](agent.py#L4769); [promptfy_price, line 8479](agent.py#L8479); [add_tool_result, line 8549](agent.py#L8549); [promptfy_price, line 10356](agent.py#L10356); [soft_ok, line 11821](agent.py#L11821).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 4000](agent.py#L4000); [/search/view_product_information, line 4005](agent.py#L4005).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [B__p_t34_ProductAgent.__identify_challenge__, line 11286](agent.py#L11286).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
