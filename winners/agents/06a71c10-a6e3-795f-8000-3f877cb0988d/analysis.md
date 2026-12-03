# Emerge victorious — version 2

Version: `06a71c10-a6e3-795f-8000-3f877cb0988d`. SHA-256: `e0409f5717b86e5dd8aae2e07550a236826faac8b395342b570d45e2ad4c76bf`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 15,177 lines, 861 function/method definitions and 99 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 15155](agent.py#L15155).

Class structure: [FN_ShoppingTaskType](agent.py#L67), [FN_Vocab](agent.py#L81), [FN_JsonModel](agent.py#L91), [FN_SubQuery](agent.py#L128), [FN_VoucherOption](agent.py#L141), [FN_QueryInfo](agent.py#L149), [FN_SearchOption](agent.py#L156), [FN_Product](agent.py#L184), [FN_Weight](agent.py#L234), [FN_MiscUtil](agent.py#L266), [FN_EngineUtil](agent.py#L326), [FN_ProxyUtil](agent.py#L607), [FN_Debugger](agent.py#L804), [FN_Prompt](agent.py#L843), [FN_SearchSession](agent.py#L1457), [FN_QueryPipeline](agent.py#L1677) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3238), `/search/view_product_information` (line 3242), `/inference/chat/completions` (line 672).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 609), `Qwen/Qwen3.5-397B-A17B-TEE` (line 609), `Qwen/Qwen3.6-27B-TEE` (line 609), `google/gemma-4-31B-turbo-TEE` (line 609), `deepseek-ai/DeepSeek-V3.2-TEE` (line 609), `Qwen/Qwen3-32B-TEE` (line 609), `deepseek-ai/DeepSeek-V3.1-TEE` (line 609), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 609), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 609), `z-ai/glm-5.2` (line 610), `moonshotai/kimi-k2.6` (line 610), `openai/gpt-oss-120b` (line 610), `z-ai/glm-5.1` (line 610), `google/gemma-4-31b-it` (line 610), `deepseek/deepseek-v3.2` (line 610), `qwen/qwen3.5-397b-a17b` (line 610), `qwen/qwen3.6-27b` (line 610), `deepseek/deepseek-chat-v3.1` (line 610), `deepseek/deepseek-chat-v3-0324` (line 610), `deepseek/deepseek-r1-0528` (line 610), `qwen/qwen3-32b` (line 610).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [_HOST_SOFT_CAP_EASY = 220.0, line 14410](agent.py#L14410); [_HOST_SOFT_CAP_HARD = 125.0, line 14411](agent.py#L14411).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 609](agent.py#L609); [Qwen/Qwen3.5-397B-A17B-TEE, line 609](agent.py#L609); [Qwen/Qwen3.6-27B-TEE, line 609](agent.py#L609); [google/gemma-4-31B-turbo-TEE, line 609](agent.py#L609); [deepseek-ai/DeepSeek-V3.2-TEE, line 609](agent.py#L609); [Qwen/Qwen3-32B-TEE, line 609](agent.py#L609); [deepseek-ai/DeepSeek-V3.1-TEE, line 609](agent.py#L609); [deepseek-ai/DeepSeek-V3-0324-TEE, line 609](agent.py#L609).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 719](agent.py#L719); [find_products, line 753](agent.py#L753); [view_products, line 774](agent.py#L774); [find_products, line 4138](agent.py#L4138); [view_products, line 4162](agent.py#L4162); [find_products, line 7057](agent.py#L7057); [view_products, line 7103](agent.py#L7103); [find_products, line 11270](agent.py#L11270).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_dual_bind_tool, line 14468](agent.py#L14468); [_install_side_product_tools, line 14479](agent.py#L14479); [_product_pipeline_main, line 14945](agent.py#L14945); [promptfy_price, line 595](agent.py#L595); [__verify_shortlist__, line 2478](agent.py#L2478); [__build_targeted_sos_llm__, line 2546](agent.py#L2546); [promptfy_price, line 3777](agent.py#L3777); [__so2_vsf__, line 5462](agent.py#L5462).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3238](agent.py#L3238); [/search/view_product_information, line 3242](agent.py#L3242).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [L_Planner._identify_task_type, line 14903](agent.py#L14903); [FN_QueryPipeline._identify_task_type, line 14941](agent.py#L14941); [KAK_QueryPipeline._identify_task_type, line 15135](agent.py#L15135).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 7. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 12377](agent.py#L12377); [attr_line_ok, line 12395](agent.py#L12395); [prep_attr_combs, line 12448](agent.py#L12448); [__probe_price_edges__, line 13289](agent.py#L13289).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
