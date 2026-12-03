# Randomlove — version 1

Version: `06a8080e-b9e2-7526-8000-476d6402a591`. SHA-256: `6d32aa12c8e2c7a3ee59c1a1f7b3e8ae0283f29b3f6f357983e5e3a4999bba4d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 13,778 lines, 899 function/method definitions and 101 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 13756](agent.py#L13756).

Class structure: [FN_ShoppingTaskType](agent.py#L61), [FN_Vocab](agent.py#L75), [FN_JsonModel](agent.py#L85), [FN_SubQuery](agent.py#L122), [FN_VoucherOption](agent.py#L135), [FN_QueryInfo](agent.py#L143), [FN_SearchOption](agent.py#L150), [FN_Product](agent.py#L178), [FN_Weight](agent.py#L228), [FN_MiscUtil](agent.py#L260), [FN_EngineUtil](agent.py#L320), [FN_ProxyUtil](agent.py#L601), [FN_Debugger](agent.py#L798), [FN_Prompt](agent.py#L837), [FN_SearchSession](agent.py#L1451), [FN_QueryPipeline](agent.py#L1671) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3232), `/search/view_product_information` (line 3236), `/inference/chat/completions` (line 666).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 603), `Qwen/Qwen3.5-397B-A17B-TEE` (line 603), `Qwen/Qwen3.6-27B-TEE` (line 603), `google/gemma-4-31B-turbo-TEE` (line 603), `deepseek-ai/DeepSeek-V3.2-TEE` (line 603), `Qwen/Qwen3-32B-TEE` (line 603), `deepseek-ai/DeepSeek-V3.1-TEE` (line 603), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 603), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 603), `z-ai/glm-5.2` (line 604), `moonshotai/kimi-k2.6` (line 604), `openai/gpt-oss-120b` (line 604), `z-ai/glm-5.1` (line 604), `google/gemma-4-31b-it` (line 604), `deepseek/deepseek-v3.2` (line 604), `qwen/qwen3.5-397b-a17b` (line 604), `qwen/qwen3.6-27b` (line 604), `deepseek/deepseek-chat-v3.1` (line 604), `deepseek/deepseek-chat-v3-0324` (line 604), `deepseek/deepseek-r1-0528` (line 604), `qwen/qwen3-32b` (line 604), `moonshotai/Kimi-K2.5-TEE` (line 6289), `moonshotai/kimi-k2.5` (line 6298).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [_HOST_SOFT_CAP_EASY = 220.0, line 13022](agent.py#L13022); [_HOST_SOFT_CAP_HARD = 125.0, line 13023](agent.py#L13023).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 603](agent.py#L603); [Qwen/Qwen3.5-397B-A17B-TEE, line 603](agent.py#L603); [Qwen/Qwen3.6-27B-TEE, line 603](agent.py#L603); [google/gemma-4-31B-turbo-TEE, line 603](agent.py#L603); [deepseek-ai/DeepSeek-V3.2-TEE, line 603](agent.py#L603); [Qwen/Qwen3-32B-TEE, line 603](agent.py#L603); [deepseek-ai/DeepSeek-V3.1-TEE, line 603](agent.py#L603); [deepseek-ai/DeepSeek-V3-0324-TEE, line 603](agent.py#L603).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 713](agent.py#L713); [find_products, line 747](agent.py#L747); [view_products, line 768](agent.py#L768); [find_products, line 4132](agent.py#L4132); [view_products, line 4156](agent.py#L4156); [find_products, line 6413](agent.py#L6413); [view_products, line 6433](agent.py#L6433); [find_products, line 9882](agent.py#L9882).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_cxg_blob, line 8763](agent.py#L8763); [_cxg_blob, line 8770](agent.py#L8770); [_cxg_price_ok, line 8786](agent.py#L8786); [_cxg_services_ok, line 8797](agent.py#L8797); [_cxg_literals_ok, line 8818](agent.py#L8818); [_dual_bind_tool, line 13080](agent.py#L13080); [_install_side_product_tools, line 13091](agent.py#L13091); [_product_pipeline_main, line 13557](agent.py#L13557).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3232](agent.py#L3232); [/search/view_product_information, line 3236](agent.py#L3236).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [L_Planner._identify_task_type, line 13515](agent.py#L13515); [FN_QueryPipeline._identify_task_type, line 13553](agent.py#L13553); [KAK_QueryPipeline._identify_task_type, line 13736](agent.py#L13736).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 7. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 7998](agent.py#L7998); [attr_line_ok, line 8010](agent.py#L8010); [prep_attr_combs, line 8040](agent.py#L8040); [attr_key_bonus, line 10989](agent.py#L10989); [attr_line_ok, line 11007](agent.py#L11007); [prep_attr_combs, line 11060](agent.py#L11060); [__probe_price_edges__, line 11901](agent.py#L11901).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
