# Berry — version 1

Version: `06a9d8e3-4245-7467-8000-8ef13b9b3d2f`. SHA-256: `605f033a74a6ac39fe41c4456ba144815d6bb8dc2912a6df2b48b39edf2cf442`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,226 lines, 587 function/method definitions and 69 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 9206](agent.py#L9206).

Class structure: [pA_FN_ShoppingTaskType](agent.py#L53), [pA_FN_Vocab](agent.py#L71), [pA_FN_JsonModel](agent.py#L82), [pA_FN_SubQuery](agent.py#L139), [pA_FN_VoucherOption](agent.py#L160), [pA_FN_QueryInfo](agent.py#L169), [pA_FN_SearchOption](agent.py#L177), [pA_FN_Product](agent.py#L226), [pA_FN_Weight](agent.py#L291), [pA_FN_MiscUtil](agent.py#L332), [pA_FN_EngineUtil](agent.py#L410), [pA_FN_ProxyUtil](agent.py#L785), [pA_FN_Debugger](agent.py#L1007), [pA_FN_Prompt](agent.py#L1060), [pA_FN_SearchSession](agent.py#L1228), [pA_FN_QueryPipeline](agent.py#L1476) (first 16 classes).

Observed service route literals: `/search/find_product` (line 40), `/search/view_product_information` (line 44), `/inference/chat/completions` (line 4037).

Observed model literals: `Qwen/Qwen3.6-27B-TEE` (line 787), `moonshotai/Kimi-K2.6-TEE` (line 787), `Qwen/Qwen3.5-397B-A17B-TEE` (line 787), `deepseek-ai/DeepSeek-V3.2-TEE` (line 787), `google/gemma-4-31B-turbo-TEE` (line 787), `Qwen/Qwen3-32B-TEE` (line 787), `z-ai/glm-5.2` (line 788), `qwen/qwen3.6-27b` (line 788), `moonshotai/kimi-k2.6` (line 788), `z-ai/glm-5.1` (line 788), `qwen/qwen3.5-397b-a17b` (line 788), `deepseek/deepseek-v3.2` (line 788), `google/gemma-4-31b-it` (line 788), `qwen/qwen3-32b` (line 788), `deepseek/deepseek-chat-v3.1` (line 788), `deepseek/deepseek-chat-v3-0324` (line 788), `deepseek/deepseek-r1-0528` (line 788), `openai/gpt-oss-120b` (line 788).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [Qwen/Qwen3.6-27B-TEE, line 787](agent.py#L787); [moonshotai/Kimi-K2.6-TEE, line 787](agent.py#L787); [Qwen/Qwen3.5-397B-A17B-TEE, line 787](agent.py#L787); [deepseek-ai/DeepSeek-V3.2-TEE, line 787](agent.py#L787); [google/gemma-4-31B-turbo-TEE, line 787](agent.py#L787); [Qwen/Qwen3-32B-TEE, line 787](agent.py#L787); [z-ai/glm-5.2, line 788](agent.py#L788); [qwen/qwen3.6-27b, line 788](agent.py#L788).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 914](agent.py#L914); [find_products, line 954](agent.py#L954); [view_products, line 978](agent.py#L978); [find_products, line 4076](agent.py#L4076); [view_products, line 4103](agent.py#L4103); [search, line 7517](agent.py#L7517); [view, line 7539](agent.py#L7539); [trigger_llm, line 871](agent.py#L871).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_install_voucher_tools, line 9199](agent.py#L9199); [_install_voucher_tools, line 9203](agent.py#L9203); [promptfy_price, line 768](agent.py#L768); [__verify_shortlist__, line 2381](agent.py#L2381); [__build_targeted_sos_llm__, line 2469](agent.py#L2469); [promptfy_price, line 3872](agent.py#L3872); [promptfy_price, line 7663](agent.py#L7663).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 40](agent.py#L40); [/search/view_product_information, line 44](agent.py#L44).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [Angel_S_QueryPipeline._identify_task_type, line 6689](agent.py#L6689).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cross_attribute_pool, line 6128](agent.py#L6128); [_probe_shop_slot, line 6224](agent.py#L6224).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
