# chewv1 — version 1

Version: `06a96fd6-ac10-7e6e-8000-0e355d472a49`. SHA-256: `ec00beaf6aa0dff018754fc5c6fc69328d407a71289332e68f214635e68bce5a`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,314 lines, 712 function/method definitions and 89 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12291](agent.py#L12291).

Class structure: [NvShoppingTaskType](agent.py#L51), [NvSpecs](agent.py#L64), [NvJsonModel](agent.py#L139), [NvSubQuery](agent.py#L176), [NvVoucherOption](agent.py#L189), [NvQueryInfo](agent.py#L197), [NvSearchOption](agent.py#L204), [NvProduct](agent.py#L232), [NvWeight](agent.py#L282), [NvSupport](agent.py#L310), [NvGateway](agent.py#L768), [NvTrace](agent.py#L951), [NvSession](agent.py#L982), [NvPlanner](agent.py#L1173), [NvEngine](agent.py#L1522), [NvProductEngine](agent.py#L1905) (first 16 classes).

Observed service route literals: `/search/find_product` (line 5264), `/search/view_product_information` (line 5267), `/inference/chat/completions` (line 827).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 116), `Qwen/Qwen3.5-397B-A17B-TEE` (line 116), `Qwen/Qwen3.6-27B-TEE` (line 116), `google/gemma-4-31B-turbo-TEE` (line 116), `deepseek-ai/DeepSeek-V3.2-TEE` (line 116), `Qwen/Qwen3-32B-TEE` (line 116), `deepseek-ai/DeepSeek-V3.1-TEE` (line 116), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 116), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 116), `z-ai/glm-5.2` (line 117), `moonshotai/kimi-k2.6` (line 117), `openai/gpt-oss-120b` (line 117), `z-ai/glm-5.1` (line 117), `google/gemma-4-31b-it` (line 117), `deepseek/deepseek-v3.2` (line 117), `qwen/qwen3.5-397b-a17b` (line 117), `qwen/qwen3.6-27b` (line 117), `deepseek/deepseek-chat-v3.1` (line 117), `deepseek/deepseek-chat-v3-0324` (line 117), `deepseek/deepseek-r1-0528` (line 117), `qwen/qwen3-32b` (line 117), `moonshotai/Kimi-K2.5-TEE` (line 6920).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [_HOST_SOFT_CAP_EASY = 220.0, line 5523](agent.py#L5523); [_HOST_SOFT_CAP_HARD = 125.0, line 5524](agent.py#L5524).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 116](agent.py#L116); [Qwen/Qwen3.5-397B-A17B-TEE, line 116](agent.py#L116); [Qwen/Qwen3.6-27B-TEE, line 116](agent.py#L116); [google/gemma-4-31B-turbo-TEE, line 116](agent.py#L116); [deepseek-ai/DeepSeek-V3.2-TEE, line 116](agent.py#L116); [Qwen/Qwen3-32B-TEE, line 116](agent.py#L116); [deepseek-ai/DeepSeek-V3.1-TEE, line 116](agent.py#L116); [deepseek-ai/DeepSeek-V3-0324-TEE, line 116](agent.py#L116).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 894](agent.py#L894); [view_products, line 922](agent.py#L922); [find_products, line 2886](agent.py#L2886); [find_products, line 2920](agent.py#L2920); [view_products, line 2941](agent.py#L2941); [search, line 6969](agent.py#L6969); [view, line 6990](agent.py#L6990); [search, line 10204](agent.py#L10204).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 536](agent.py#L536); [out_of_time, line 805](agent.py#L805); [__so2_vsf__, line 2049](agent.py#L2049); [__so2_pick_with_judge__, line 2082](agent.py#L2082); [promptfy_price, line 2762](agent.py#L2762); [__verify_shortlist__, line 4674](agent.py#L4674); [__build_targeted_sos_llm__, line 4735](agent.py#L4735); [prepare, line 5185](agent.py#L5185).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 5264](agent.py#L5264); [/search/view_product_information, line 5267](agent.py#L5267).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
