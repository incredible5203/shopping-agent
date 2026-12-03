# ProductCompass — version 16

Version: `06a92008-9b1b-7477-8000-4bac24436e25`. SHA-256: `c0ab03409347df04578f7e42ed55d5627f1d25698ace8aa62914a94b6153deaa`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 10,637 lines, 652 function/method definitions and 85 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 10612](agent.py#L10612).

Class structure: [Angel_P_ShoppingTaskType](agent.py#L48), [Angel_P_Vocab](agent.py#L63), [Angel_P_JsonModel](agent.py#L74), [Angel_P_SubQuery](agent.py#L126), [Angel_P_VoucherOption](agent.py#L144), [Angel_P_QueryInfo](agent.py#L152), [Angel_P_SearchOption](agent.py#L159), [Angel_P_Product](agent.py#L201), [Angel_P_Weight](agent.py#L260), [Angel_P_MiscUtil](agent.py#L296), [Angel_P_EngineUtil](agent.py#L366), [Angel_P_ProxyUtil](agent.py#L689), [Angel_P_Debugger](agent.py#L896), [Angel_P_Prompt](agent.py#L940), [Angel_P_SearchSession](agent.py#L1096), [Angel_P_QueryPipeline](agent.py#L1324) (first 16 classes).

Observed service route literals: `/search/find_product` (line 37), `/search/view_product_information` (line 41), `/inference/chat/completions` (line 3765).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 691), `Qwen/Qwen3.5-397B-A17B-TEE` (line 691), `deepseek-ai/DeepSeek-V3.2-TEE` (line 691), `google/gemma-4-31B-turbo-TEE` (line 691), `Qwen/Qwen3-32B-TEE` (line 691), `google/gemma-4-31b-it` (line 692), `deepseek/deepseek-v3.2` (line 692), `deepseek/deepseek-chat-v3.1` (line 692), `deepseek/deepseek-chat-v3-0324` (line 692), `openai/gpt-oss-120b` (line 692), `moonshotai/kimi-k2.6` (line 692), `qwen/qwen3-32b` (line 692), `deepseek-ai/DeepSeek-V3.1-TEE` (line 8940), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 8940), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 8940), `moonshotai/Kimi-K2.5-TEE` (line 8940).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 691](agent.py#L691); [Qwen/Qwen3.5-397B-A17B-TEE, line 691](agent.py#L691); [deepseek-ai/DeepSeek-V3.2-TEE, line 691](agent.py#L691); [google/gemma-4-31B-turbo-TEE, line 691](agent.py#L691); [Qwen/Qwen3-32B-TEE, line 691](agent.py#L691); [google/gemma-4-31b-it, line 692](agent.py#L692); [deepseek/deepseek-v3.2, line 692](agent.py#L692); [deepseek/deepseek-chat-v3.1, line 692](agent.py#L692).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 808](agent.py#L808); [find_products, line 848](agent.py#L848); [view_products, line 871](agent.py#L871); [find_products, line 3820](agent.py#L3820); [view_products, line 3847](agent.py#L3847); [search, line 8976](agent.py#L8976); [view, line 8993](agent.py#L8993); [trigger_llm, line 766](agent.py#L766).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 675](agent.py#L675); [__verify_shortlist__, line 2109](agent.py#L2109); [__build_targeted_sos_llm__, line 2192](agent.py#L2192); [promptfy_price, line 3569](agent.py#L3569); [promptfy_price, line 9079](agent.py#L9079); [add_tool_result, line 9144](agent.py#L9144); [__full_valid__, line 10033](agent.py#L10033); [__shop_search_in_shop__, line 10050](agent.py#L10050).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 37](agent.py#L37); [/search/view_product_information, line 41](agent.py#L41).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [Angel_P_QueryPipeline._identify_task_type, line 2959](agent.py#L2959); [Angel_P_QueryPipeline._identify_task_type, line 10522](agent.py#L10522); [Somy_QueryPipeline._identify_task_type, line 10556](agent.py#L10556); [Il_Agent.__identify_challenge__, line 10590](agent.py#L10590).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cross_attribute_pool, line 7615](agent.py#L7615); [_probe_shop_slot, line 7718](agent.py#L7718).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
