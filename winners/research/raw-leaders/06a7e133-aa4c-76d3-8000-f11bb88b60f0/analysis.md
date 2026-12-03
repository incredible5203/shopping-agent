# Yotta — version 23

Version: `06a7e133-aa4c-76d3-8000-f11bb88b60f0`. SHA-256: `3f0602c8a96abad504a21695238c8a6dd4cffd38979ce123533c9d202f22ec54`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 16,976 lines, 1762 function/method definitions and 100 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 16950](agent.py#L16950).

Class structure: [FN_ShoppingTaskType](agent.py#L70), [FN_Vocab](agent.py#L88), [FN_JsonModel](agent.py#L98), [FN_SubQuery](agent.py#L135), [FN_VoucherOption](agent.py#L148), [FN_QueryInfo](agent.py#L156), [FN_SearchOption](agent.py#L163), [FN_Product](agent.py#L195), [FN_Weight](agent.py#L257), [FN_MiscUtil](agent.py#L301), [FN_EngineUtil](agent.py#L377), [FN_ProxyUtil](agent.py#L742), [FN_Debugger](agent.py#L947), [FN_Prompt](agent.py#L1002), [FN_SearchSession](agent.py#L1624), [FN_QueryPipeline](agent.py#L1912) (first 16 classes).

Observed service route literals: `/search/view_product_information` (line 3629), `/search/find_product` (line 3645), `/inference/chat/completions` (line 807).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 744), `Qwen/Qwen3.5-397B-A17B-TEE` (line 744), `Qwen/Qwen3.6-27B-TEE` (line 744), `google/gemma-4-31B-turbo-TEE` (line 744), `deepseek-ai/DeepSeek-V3.2-TEE` (line 744), `Qwen/Qwen3-32B-TEE` (line 744), `deepseek-ai/DeepSeek-V3.1-TEE` (line 744), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 744), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 744), `z-ai/glm-5.2` (line 745), `moonshotai/kimi-k2.6` (line 745), `openai/gpt-oss-120b` (line 745), `z-ai/glm-5.1` (line 745), `google/gemma-4-31b-it` (line 745), `deepseek/deepseek-v3.2` (line 745), `qwen/qwen3.5-397b-a17b` (line 745), `qwen/qwen3.6-27b` (line 745), `deepseek/deepseek-chat-v3.1` (line 745), `deepseek/deepseek-chat-v3-0324` (line 745), `deepseek/deepseek-r1-0528` (line 745), `qwen/qwen3-32b` (line 745).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [_HOST_SOFT_CAP_EASY = 220.0, line 16125](agent.py#L16125); [_HOST_SOFT_CAP_HARD = 125.0, line 16126](agent.py#L16126).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 744](agent.py#L744); [Qwen/Qwen3.5-397B-A17B-TEE, line 744](agent.py#L744); [Qwen/Qwen3.6-27B-TEE, line 744](agent.py#L744); [google/gemma-4-31B-turbo-TEE, line 744](agent.py#L744); [deepseek-ai/DeepSeek-V3.2-TEE, line 744](agent.py#L744); [Qwen/Qwen3-32B-TEE, line 744](agent.py#L744); [deepseek-ai/DeepSeek-V3.1-TEE, line 744](agent.py#L744); [deepseek-ai/DeepSeek-V3-0324-TEE, line 744](agent.py#L744).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 854](agent.py#L854); [find_products, line 888](agent.py#L888); [view_products, line 909](agent.py#L909); [find_products, line 4645](agent.py#L4645); [view_products, line 4669](agent.py#L4669); [find_products, line 7900](agent.py#L7900); [view_products, line 7946](agent.py#L7946); [find_products, line 12613](agent.py#L12613).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_install_side_product_tools, line 16198](agent.py#L16198); [_product_pipeline_main, line 16732](agent.py#L16732); [__verify_shortlist__, line 2769](agent.py#L2769); [__build_targeted_sos_llm__, line 2837](agent.py#L2837); [__so2_vsf__, line 6141](agent.py#L6141); [__so2_pick_with_judge__, line 6164](agent.py#L6164); [__salvage__, line 16074](agent.py#L16074); [_P_run_side_product, line 16710](agent.py#L16710).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/view_product_information, line 3629](agent.py#L3629); [/search/find_product, line 3645](agent.py#L3645).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [L_Planner._identify_task_type, line 16690](agent.py#L16690); [FN_QueryPipeline._identify_task_type, line 16728](agent.py#L16728); [KAK_QueryPipeline._identify_task_type, line 16930](agent.py#L16930).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 7. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 13936](agent.py#L13936); [attr_line_ok, line 13958](agent.py#L13958); [prep_attr_combs, line 14019](agent.py#L14019); [__probe_price_edges__, line 14880](agent.py#L14880).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
