# Ellis — version 6

Version: `06a9f907-eeb5-7e41-8000-7e6fba58430d`. SHA-256: `46a9a20ff6a0880595cc05343b77b00552076627430790dfe162b9305622071a`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 17,085 lines, 1021 function/method definitions and 106 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 17078](agent.py#L17078).

Class structure: [Util](agent.py#L39), [P_ShoppingTaskType](agent.py#L97), [P_Vocab](agent.py#L123), [P_JsonModel](agent.py#L135), [P_SubQuery](agent.py#L205), [P_VoucherOption](agent.py#L233), [P_QueryInfo](agent.py#L243), [P_SearchOption](agent.py#L252), [P_Product](agent.py#L320), [P_Weight](agent.py#L401), [P_MiscUtil](agent.py#L459), [P_EngineUtil](agent.py#L569), [P_ProxyUtil](agent.py#L1051), [P_Debugger](agent.py#L1331), [P_Prompt](agent.py#L1400), [P_SearchSession](agent.py#L1598) (first 16 classes).

Observed service route literals: `/search/find_product` (line 4277), `/search/view_product_information` (line 4342), `/inference/chat/completions` (line 9824).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1053), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1053), `Qwen/Qwen3.6-27B-TEE` (line 1053), `google/gemma-4-31B-turbo-TEE` (line 1053), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1053), `Qwen/Qwen3-32B-TEE` (line 1053), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1053), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1053), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1053), `z-ai/glm-5.2` (line 1054), `moonshotai/kimi-k2.6` (line 1054), `openai/gpt-oss-120b` (line 1054), `z-ai/glm-5.1` (line 1054), `google/gemma-4-31b-it` (line 1054), `deepseek/deepseek-v3.2` (line 1054), `qwen/qwen3.5-397b-a17b` (line 1054), `qwen/qwen3.6-27b` (line 1054), `deepseek/deepseek-chat-v3.1` (line 1054), `qwen/qwen3-32b` (line 1054), `deepseek/deepseek-chat-v3-0324` (line 1054), `deepseek/deepseek-r1-0528` (line 1054).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1053](agent.py#L1053); [Qwen/Qwen3.5-397B-A17B-TEE, line 1053](agent.py#L1053); [Qwen/Qwen3.6-27B-TEE, line 1053](agent.py#L1053); [google/gemma-4-31B-turbo-TEE, line 1053](agent.py#L1053); [deepseek-ai/DeepSeek-V3.2-TEE, line 1053](agent.py#L1053); [Qwen/Qwen3-32B-TEE, line 1053](agent.py#L1053); [deepseek-ai/DeepSeek-V3.1-TEE, line 1053](agent.py#L1053); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1053](agent.py#L1053).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 6592](agent.py#L6592); [view, line 6618](agent.py#L6618); [find_products, line 9888](agent.py#L9888); [view_products, line 9927](agent.py#L9927); [search, line 15153](agent.py#L15153); [view, line 15175](agent.py#L15175); [m01__body_68, line 1221](agent.py#L1221); [m01__body_68, line 1261](agent.py#L1261).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [S__bench_open_workflow, line 4642](agent.py#L4642); [promptfy_price, line 66](agent.py#L66); [_bind_tool, line 89](agent.py#L89); [__exit__, line 4428](agent.py#L4428); [beat, line 4466](agent.py#L4466); [register, line 4499](agent.py#L4499); [checkpoint, line 4584](agent.py#L4584); [_on_span_enter, line 4592](agent.py#L4592).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 4277](agent.py#L4277); [/search/view_product_information, line 4342](agent.py#L4342).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [S_Agent.__run_newstart_shop__, line 14616](agent.py#L14616); [P_QueryPipeline._identify_task_type, line 4235](agent.py#L4235); [V_Agent.__classify__, line 16967](agent.py#L16967).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cross_attribute_pool, line 13950](agent.py#L13950); [_probe_shop_slot, line 14095](agent.py#L14095).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
