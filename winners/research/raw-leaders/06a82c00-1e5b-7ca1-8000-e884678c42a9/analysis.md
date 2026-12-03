# Happy — version 1

Version: `06a82c00-1e5b-7ca1-8000-e884678c42a9`. SHA-256: `3d80365d61d59b98f361ed9a0a3a4285cd228ac9b2965d9f2b11114236b8e312`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,835 lines, 869 function/method definitions and 102 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11829](agent.py#L11829).

Class structure: [ECB_EK_EnhanceKit](agent.py#L39), [ECB_L_DualSolveConfig](agent.py#L117), [ECB_P_ShoppingTaskType](agent.py#L120), [ECB_P_Vocab](agent.py#L134), [ECB_P_JsonModel](agent.py#L144), [ECB_P_SubQuery](agent.py#L181), [ECB_P_VoucherOption](agent.py#L194), [ECB_P_QueryInfo](agent.py#L202), [ECB_P_SearchOption](agent.py#L209), [ECB_P_Product](agent.py#L237), [ECB_P_Weight](agent.py#L287), [ECB_P_MiscUtil](agent.py#L319), [ECB_P_EngineUtil](agent.py#L379), [ECB_P_ProxyUtil](agent.py#L660), [ECB_P_Debugger](agent.py#L857), [ECB_P_Prompt](agent.py#L896) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3287), `/search/view_product_information` (line 3291), `/inference/chat/completions` (line 725).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 662), `Qwen/Qwen3.5-397B-A17B-TEE` (line 662), `Qwen/Qwen3.6-27B-TEE` (line 662), `google/gemma-4-31B-turbo-TEE` (line 662), `deepseek-ai/DeepSeek-V3.2-TEE` (line 662), `Qwen/Qwen3-32B-TEE` (line 662), `deepseek-ai/DeepSeek-V3.1-TEE` (line 662), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 662), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 662), `z-ai/glm-5.2` (line 663), `moonshotai/kimi-k2.6` (line 663), `openai/gpt-oss-120b` (line 663), `z-ai/glm-5.1` (line 663), `google/gemma-4-31b-it` (line 663), `deepseek/deepseek-v3.2` (line 663), `qwen/qwen3.5-397b-a17b` (line 663), `qwen/qwen3.6-27b` (line 663), `deepseek/deepseek-chat-v3.1` (line 663), `deepseek/deepseek-chat-v3-0324` (line 663), `deepseek/deepseek-r1-0528` (line 663), `qwen/qwen3-32b` (line 663), `moonshotai/Kimi-K2.5-TEE` (line 6929), `moonshotai/kimi-k2.5` (line 6930).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [ECB_D__HOST_SOFT_CAP_EASY = 220.0, line 5720](agent.py#L5720); [ECB_D__HOST_SOFT_CAP_HARD = 125.0, line 5721](agent.py#L5721).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 662](agent.py#L662); [Qwen/Qwen3.5-397B-A17B-TEE, line 662](agent.py#L662); [Qwen/Qwen3.6-27B-TEE, line 662](agent.py#L662); [google/gemma-4-31B-turbo-TEE, line 662](agent.py#L662); [deepseek-ai/DeepSeek-V3.2-TEE, line 662](agent.py#L662); [Qwen/Qwen3-32B-TEE, line 662](agent.py#L662); [deepseek-ai/DeepSeek-V3.1-TEE, line 662](agent.py#L662); [deepseek-ai/DeepSeek-V3-0324-TEE, line 662](agent.py#L662).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 772](agent.py#L772); [find_products, line 806](agent.py#L806); [view_products, line 827](agent.py#L827); [find_products, line 4185](agent.py#L4185); [view_products, line 4209](agent.py#L4209); [find_products, line 7055](agent.py#L7055); [view_products, line 7079](agent.py#L7079); [view_products, line 9706](agent.py#L9706).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_resolve_field_hints, line 36](agent.py#L36); [ECB_D__dual_bind_tool, line 5777](agent.py#L5777); [ECB_D__install_side_product_tools, line 5787](agent.py#L5787); [_fallback_search_recommend, line 11736](agent.py#L11736); [_install_shop_tools, line 11761](agent.py#L11761); [_install_voucher_tools, line 11771](agent.py#L11771); [promptfy_price, line 648](agent.py#L648); [__verify_shortlist__, line 2531](agent.py#L2531).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3287](agent.py#L3287); [/search/view_product_information, line 3291](agent.py#L3291).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [ECB_L_Planner._identify_task_type, line 6189](agent.py#L6189); [ECB_P_QueryPipeline._identify_task_type, line 6226](agent.py#L6226); [ECB_S_QueryPipeline._identify_task_type, line 11795](agent.py#L11795).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 7. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 10392](agent.py#L10392); [attr_line_ok, line 10404](agent.py#L10404); [prep_attr_combs, line 10434](agent.py#L10434); [__probe_price_edges__, line 11253](agent.py#L11253).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
