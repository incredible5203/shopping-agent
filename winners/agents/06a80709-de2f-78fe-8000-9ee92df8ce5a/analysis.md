# Emerge victorious VI — version 1

Version: `06a80709-de2f-78fe-8000-9ee92df8ce5a`. SHA-256: `e803008615e322461c6b2f811fc3fcbfcd1cdc48fff2ce88e1817f7796d805d1`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 13,341 lines, 856 function/method definitions and 99 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 13320](agent.py#L13320).

Class structure: [ProductShoppingTaskType](agent.py#L31), [ProductVocab](agent.py#L49), [ProductJsonModel](agent.py#L60), [ProductSubQuery](agent.py#L117), [ProductVoucherOption](agent.py#L138), [ProductQueryInfo](agent.py#L147), [ProductSearchOption](agent.py#L155), [ProductItem](agent.py#L204), [ProductWeight](agent.py#L269), [ProductMiscUtil](agent.py#L310), [ProductEngineUtil](agent.py#L388), [ProductProxyUtil](agent.py#L763), [ProductDebugger](agent.py#L976), [ProductPrompt](agent.py#L1022), [ProductSearchSession](agent.py#L1190), [ProductQueryPipeline](agent.py#L1430) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3210), `/search/view_product_information` (line 3215), `/inference/chat/completions` (line 841).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 765), `Qwen/Qwen3.5-397B-A17B-TEE` (line 765), `Qwen/Qwen3.6-27B-TEE` (line 765), `google/gemma-4-31B-turbo-TEE` (line 765), `deepseek-ai/DeepSeek-V3.2-TEE` (line 765), `Qwen/Qwen3-32B-TEE` (line 765), `deepseek-ai/DeepSeek-V3.1-TEE` (line 765), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 765), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 765), `z-ai/glm-5.2` (line 766), `moonshotai/kimi-k2.6` (line 766), `openai/gpt-oss-120b` (line 766), `z-ai/glm-5.1` (line 766), `google/gemma-4-31b-it` (line 766), `deepseek/deepseek-v3.2` (line 766), `qwen/qwen3.5-397b-a17b` (line 766), `qwen/qwen3.6-27b` (line 766), `deepseek/deepseek-chat-v3.1` (line 766), `deepseek/deepseek-chat-v3-0324` (line 766), `deepseek/deepseek-r1-0528` (line 766), `qwen/qwen3-32b` (line 766).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [HOST_SOFT_CAP_EASY = 220.0, line 12768](agent.py#L12768); [HOST_SOFT_CAP_HARD = 125.0, line 12769](agent.py#L12769).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 765](agent.py#L765); [Qwen/Qwen3.5-397B-A17B-TEE, line 765](agent.py#L765); [Qwen/Qwen3.6-27B-TEE, line 765](agent.py#L765); [google/gemma-4-31B-turbo-TEE, line 765](agent.py#L765); [deepseek-ai/DeepSeek-V3.2-TEE, line 765](agent.py#L765); [Qwen/Qwen3-32B-TEE, line 765](agent.py#L765); [deepseek-ai/DeepSeek-V3.1-TEE, line 765](agent.py#L765); [deepseek-ai/DeepSeek-V3-0324-TEE, line 765](agent.py#L765).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 886](agent.py#L886); [find_products, line 925](agent.py#L925); [view_products, line 947](agent.py#L947); [find_products, line 4407](agent.py#L4407); [view_products, line 4433](agent.py#L4433); [find_products, line 7036](agent.py#L7036); [view_products, line 7058](agent.py#L7058); [find_products, line 9721](agent.py#L9721).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [dual_bind_tool, line 12781](agent.py#L12781); [install_side_product_tools, line 12791](agent.py#L12791); [host_fetch_product_rows, line 12968](agent.py#L12968); [host_constraint_compare, line 13069](agent.py#L13069); [product_pipeline_main, line 13180](agent.py#L13180); [promptfy_price, line 746](agent.py#L746); [add_tool_result, line 1207](agent.py#L1207); [__verify_shortlist__, line 2313](agent.py#L2313).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3210](agent.py#L3210); [/search/view_product_information, line 3215](agent.py#L3215).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [ShopQueryPipeline._identify_task_type, line 13286](agent.py#L13286); [SidePlanner._identify_task_type, line 13151](agent.py#L13151); [ProductQueryPipeline._identify_task_type, line 13176](agent.py#L13176); [VoucherQueryPipeline._identify_task_type, line 13309](agent.py#L13309).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 7. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 10799](agent.py#L10799); [attr_line_ok, line 10817](agent.py#L10817); [prep_attr_combs, line 10870](agent.py#L10870); [__probe_price_edges__, line 11687](agent.py#L11687).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
