# Victory for oro — version 1

Version: `06a7db6f-d535-7545-8000-e915540dc080`. SHA-256: `827b09aea57b263208e820799233efc7ea3f5775613f65d675aedacf14cf6031`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 15,519 lines, 880 function/method definitions and 103 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 15497](agent.py#L15497).

Class structure: [QtShoppingTaskType](agent.py#L111), [QtVocab](agent.py#L141), [QtJsonModel](agent.py#L153), [QtSubQuery](agent.py#L230), [QtVoucherOption](agent.py#L252), [QtQueryInfo](agent.py#L261), [QtSearchOption](agent.py#L269), [QtProduct](agent.py#L321), [QtWeight](agent.py#L394), [QtTextCodec](agent.py#L440), [QtMiscUtil](agent.py#L537), [QtEngineUtil](agent.py#L573), [QtProxyUtil](agent.py#L899), [QtSegTree](agent.py#L1139), [QtDebugger](agent.py#L1191), [QtPrompt](agent.py#L1252) (first 16 classes).

Observed service route literals: `/search/find_product` (line 60), `/search/view_product_information` (line 68), `/inference/chat/completions` (line 1027).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 901), `Qwen/Qwen3.5-397B-A17B-TEE` (line 901), `Qwen/Qwen3.6-27B-TEE` (line 901), `google/gemma-4-31B-turbo-TEE` (line 901), `deepseek-ai/DeepSeek-V3.2-TEE` (line 901), `Qwen/Qwen3-32B-TEE` (line 901), `deepseek-ai/DeepSeek-V3.1-TEE` (line 901), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 901), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 901), `z-ai/glm-5.2` (line 902), `moonshotai/kimi-k2.6` (line 902), `openai/gpt-oss-120b` (line 902), `z-ai/glm-5.1` (line 902), `google/gemma-4-31b-it` (line 902), `deepseek/deepseek-v3.2` (line 902), `qwen/qwen3.5-397b-a17b` (line 902), `qwen/qwen3.6-27b` (line 902), `deepseek/deepseek-chat-v3.1` (line 902), `deepseek/deepseek-chat-v3-0324` (line 902), `deepseek/deepseek-r1-0528` (line 902), `qwen/qwen3-32b` (line 902).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [_HOST_SOFT_CAP_EASY = 220.0, line 14690](agent.py#L14690); [_HOST_SOFT_CAP_HARD = 125.0, line 14691](agent.py#L14691).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 901](agent.py#L901); [Qwen/Qwen3.5-397B-A17B-TEE, line 901](agent.py#L901); [Qwen/Qwen3.6-27B-TEE, line 901](agent.py#L901); [google/gemma-4-31B-turbo-TEE, line 901](agent.py#L901); [deepseek-ai/DeepSeek-V3.2-TEE, line 901](agent.py#L901); [Qwen/Qwen3-32B-TEE, line 901](agent.py#L901); [deepseek-ai/DeepSeek-V3.1-TEE, line 901](agent.py#L901); [deepseek-ai/DeepSeek-V3-0324-TEE, line 901](agent.py#L901).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1077](agent.py#L1077); [view_products, line 1105](agent.py#L1105); [find_products, line 5584](agent.py#L5584); [view_products, line 5630](agent.py#L5630); [find_products, line 9684](agent.py#L9684); [view_products, line 9712](agent.py#L9712); [find_products, line 11858](agent.py#L11858); [find_products, line 11892](agent.py#L11892).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_e3_dual_bind_tool, line 14748](agent.py#L14748); [_e3_install_side_tools, line 14759](agent.py#L14759); [_e3_product_pipeline_main, line 15216](agent.py#L15216); [promptfy_price, line 881](agent.py#L881); [__salvage__, line 4174](agent.py#L4174); [promptfy_price, line 5312](agent.py#L5312); [promptfy_price, line 9301](agent.py#L9301); [out_of_time, line 9595](agent.py#L9595).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 60](agent.py#L60); [/search/view_product_information, line 68](agent.py#L68).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [QtQueryPipeline._identify_task_type, line 15477](agent.py#L15477).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 7. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 2184](agent.py#L2184); [attr_line_ok, line 2202](agent.py#L2202); [prep_attr_combs, line 2255](agent.py#L2255); [__probe_price_edges__, line 3096](agent.py#L3096).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
