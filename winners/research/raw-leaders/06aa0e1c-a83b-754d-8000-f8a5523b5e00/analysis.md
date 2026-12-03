# Egmi — version 3

Version: `06aa0e1c-a83b-754d-8000-f8a5523b5e00`. SHA-256: `8b0704c03108b9cab576d671ad35e194727f5f984fbe6d4003f75e53f93e4259`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 14,379 lines, 584 function/method definitions and 71 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 14372](agent.py#L14372).

Class structure: [Util](agent.py#L39), [P_ShoppingTaskType](agent.py#L166), [P_Vocab](agent.py#L190), [P_JsonModel](agent.py#L247), [P_SubQuery](agent.py#L320), [P_VoucherOption](agent.py#L342), [P_QueryInfo](agent.py#L352), [P_SearchOption](agent.py#L363), [P_Product](agent.py#L420), [P_Weight](agent.py#L510), [P_MiscUtil](agent.py#L588), [P_EngineUtil](agent.py#L676), [P_ProxyUtil](agent.py#L977), [P_Debugger](agent.py#L1263), [P_Prompt](agent.py#L1321), [P_SearchSession](agent.py#L2279) (first 16 classes).

Observed service route literals: `/search/find_product` (line 98), `/search/view_product_information` (line 103), `/inference/chat/completions` (line 6014).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 980), `Qwen/Qwen3.5-397B-A17B-TEE` (line 982), `deepseek-ai/DeepSeek-V3.2-TEE` (line 983), `deepseek-ai/DeepSeek-V3.1-TEE` (line 983), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 983), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 983), `google/gemma-4-31B-turbo-TEE` (line 984), `Qwen/Qwen3-32B-TEE` (line 984), `google/gemma-4-31b-it` (line 987), `deepseek/deepseek-v3.2` (line 987), `deepseek/deepseek-chat-v3.1` (line 987), `deepseek/deepseek-chat-v3-0324` (line 987), `openai/gpt-oss-120b` (line 988), `moonshotai/kimi-k2.6` (line 988), `qwen/qwen3-32b` (line 988).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 980](agent.py#L980); [Qwen/Qwen3.5-397B-A17B-TEE, line 982](agent.py#L982); [deepseek-ai/DeepSeek-V3.2-TEE, line 983](agent.py#L983); [deepseek-ai/DeepSeek-V3.1-TEE, line 983](agent.py#L983); [deepseek-ai/DeepSeek-V3-0324-TEE, line 983](agent.py#L983); [deepseek-ai/DeepSeek-R1-0528-TEE, line 983](agent.py#L983); [google/gemma-4-31B-turbo-TEE, line 984](agent.py#L984); [Qwen/Qwen3-32B-TEE, line 984](agent.py#L984).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1186](agent.py#L1186); [view_products, line 1214](agent.py#L1214); [find_products, line 6078](agent.py#L6078); [view_products, line 6117](agent.py#L6117); [search, line 12707](agent.py#L12707); [view, line 12729](agent.py#L12729); [trigger_llm, line 1096](agent.py#L1096); [_trigger_llm, line 5894](agent.py#L5894).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 66](agent.py#L66); [_bind_tool, line 89](agent.py#L89); [promptfy_price, line 961](agent.py#L961); [_voucher_clause_ok, line 3052](agent.py#L3052); [promptfy_price, line 5677](agent.py#L5677); [promptfy_price, line 12933](agent.py#L12933); [__gate_combo_still_valid__, line 4651](agent.py#L4651).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 98](agent.py#L98); [/search/view_product_information, line 103](agent.py#L103).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [P_QueryPipeline._identify_task_type, line 4824](agent.py#L4824); [V_Agent.__classify__, line 14270](agent.py#L14270).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cross_attribute_pool, line 10567](agent.py#L10567); [_probe_shop_slot, line 10749](agent.py#L10749).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
