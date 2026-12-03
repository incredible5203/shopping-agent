# strong — version 6

Version: `06a7d7e9-4fbc-7ef3-8000-5ed809a15c86`. SHA-256: `8eb357f3eb6141bb405262158c93ae293150af057cdb549213c8bb86eca7c4b7`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,563 lines, 843 function/method definitions and 117 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12308](agent.py#L12308).

Class structure: [S21_ProxyUtil](agent.py#L44), [G_ProxyUtil](agent.py#L54), [_HnA_Vocab](agent.py#L68), [_HnA_Product](agent.py#L77), [_HnA_VoucherOption](agent.py#L88), [_HnA_SearchEngine](agent.py#L96), [_HnA_SearchOption](agent.py#L100), [_HnA_SearchSession](agent.py#L106), [_HnA_ProxyUtil](agent.py#L114), [_HnA_SegTree](agent.py#L293), [FN_ShoppingTaskType](agent.py#L348), [FN_Vocab](agent.py#L364), [FN_JsonModel](agent.py#L375), [FN_SubQuery](agent.py#L413), [FN_VoucherOption](agent.py#L427), [FN_QueryInfo](agent.py#L436) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3893), `/search/view_product_information` (line 3897), `/inference/chat/completions` (line 238), `/inference/chat/c` (line 7904).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 116), `moonshotai/Kimi-K2.5-TEE` (line 116), `Qwen/Qwen3.5-397B-A17B-TEE` (line 116), `deepseek-ai/DeepSeek-V3.2-TEE` (line 116), `deepseek-ai/DeepSeek-V3.1-TEE` (line 116), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 116), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 116), `google/gemma-4-31B-turbo-TEE` (line 116), `Qwen/Qwen3-32B-TEE` (line 116), `google/gemma-4-31b-it` (line 117), `deepseek/deepseek-v3.2` (line 117), `deepseek/deepseek-chat-v3.1` (line 117), `deepseek/deepseek-chat-v3-0324` (line 117), `openai/gpt-oss-120b` (line 117), `moonshotai/kimi-k2.5` (line 117), `qwen/qwen3-32b` (line 117), `Qwen/Qwen3.6-27B-TEE` (line 1031), `z-ai/glm-5.2` (line 1032), `moonshotai/kimi-k2.6` (line 1032), `z-ai/glm-5.1` (line 1032), `qwen/qwen3.5-397b-a17b` (line 1032), `qwen/qwen3.6-27b` (line 1032), `deepseek/deepseek-r1-0528` (line 1032).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [_HOST_SOFT_CAP_EASY = 220.0, line 6664](agent.py#L6664); [_HOST_SOFT_CAP_HARD = 160.0, line 6666](agent.py#L6666).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 116](agent.py#L116); [moonshotai/Kimi-K2.5-TEE, line 116](agent.py#L116); [Qwen/Qwen3.5-397B-A17B-TEE, line 116](agent.py#L116); [deepseek-ai/DeepSeek-V3.2-TEE, line 116](agent.py#L116); [deepseek-ai/DeepSeek-V3.1-TEE, line 116](agent.py#L116); [deepseek-ai/DeepSeek-V3-0324-TEE, line 116](agent.py#L116); [deepseek-ai/DeepSeek-R1-0528-TEE, line 116](agent.py#L116); [google/gemma-4-31B-turbo-TEE, line 116](agent.py#L116).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 289](agent.py#L289); [find_products, line 1140](agent.py#L1140); [find_products, line 1174](agent.py#L1174); [view_products, line 1195](agent.py#L1195); [find_products, line 5124](agent.py#L5124); [view_products, line 5148](agent.py#L5148); [find_products, line 7963](agent.py#L7963); [view_products, line 7986](agent.py#L7986).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_product_pipeline_main, line 3919](agent.py#L3919); [_dual_bind_tool, line 6680](agent.py#L6680); [_install_side_product_tools, line 6690](agent.py#L6690); [fn_self_route, line 12111](agent.py#L12111); [mk_self_route, line 12133](agent.py#L12133); [_run_product_lane, line 12236](agent.py#L12236); [_shop_pipeline_main, line 12264](agent.py#L12264); [_voucher_pipeline_main, line 12294](agent.py#L12294).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3893](agent.py#L3893); [/search/view_product_information, line 3897](agent.py#L3897).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [AT_QueryPipeline._identify_task_type, line 12258](agent.py#L12258); [mk_Agent.__identify_challenge__, line 12289](agent.py#L12289); [FN_QueryPipeline._identify_task_type, line 3915](agent.py#L3915); [L_Planner._identify_task_type, line 7112](agent.py#L7112).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
