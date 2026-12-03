# GodKnowsIt — version 5

Version: `06a8aa19-beaa-74e9-8000-dd3123501aa3`. SHA-256: `5803eb7b11fa2acca23593f4a63e8030e9803ccb9cc9fbd257d002bebcfcdcba`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 15,648 lines, 711 function/method definitions and 83 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 15625](agent.py#L15625).

Class structure: [ShoppingTaskType](agent.py#L86), [Vocab](agent.py#L118), [JsonModel](agent.py#L190), [VoucherOption](agent.py#L262), [SubQuery](agent.py#L291), [SearchOption](agent.py#L322), [Weight](agent.py#L424), [Product](agent.py#L491), [QueryInfo](agent.py#L585), [MiscUtil](agent.py#L604), [EngineUtil](agent.py#L693), [ProxyUtil](agent.py#L1028), [SegTree](agent.py#L1608), [Debugger](agent.py#L1676), [EnhancementBenchSettings](agent.py#L1739), [EdgeCaseProcessor](agent.py#L1769) (first 16 classes).

Observed service route literals: `/search/find_product` (line 8277), `/search/view_product_information` (line 8282), `/inference/chat/completions` (line 1329).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 1072), `deepseek/deepseek-v3.2` (line 1077), `google/gemma-4-31b-it` (line 1077), `google/gemma-4-31B-turbo-TEE` (line 1081), `moonshotai/Kimi-K2.6-TEE` (line 8982), `Qwen/Qwen3.5-397B-A17B-TEE` (line 8982), `Qwen/Qwen3-32B-TEE` (line 8982), `deepseek/deepseek-chat-v3.1` (line 8983), `deepseek/deepseek-chat-v3-0324` (line 8983), `openai/gpt-oss-120b` (line 8983), `moonshotai/kimi-k2.6` (line 8983), `qwen/qwen3-32b` (line 8983), `Qwen/Qwen3.6-27B-TEE` (line 12142), `deepseek-ai/DeepSeek-V3.1-TEE` (line 12142), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 12142), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 12142), `z-ai/glm-5.2` (line 12143), `z-ai/glm-5.1` (line 12143), `qwen/qwen3.5-397b-a17b` (line 12143), `qwen/qwen3.6-27b` (line 12143), `deepseek/deepseek-r1-0528` (line 12143).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 1072](agent.py#L1072); [deepseek/deepseek-v3.2, line 1077](agent.py#L1077); [google/gemma-4-31b-it, line 1077](agent.py#L1077); [google/gemma-4-31B-turbo-TEE, line 1081](agent.py#L1081); [moonshotai/Kimi-K2.6-TEE, line 8982](agent.py#L8982); [Qwen/Qwen3.5-397B-A17B-TEE, line 8982](agent.py#L8982); [Qwen/Qwen3-32B-TEE, line 8982](agent.py#L8982); [deepseek/deepseek-chat-v3.1, line 8983](agent.py#L8983).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1393](agent.py#L1393); [view_products, line 1432](agent.py#L1432); [find_products, line 9119](agent.py#L9119); [view_products, line 9143](agent.py#L9143); [find_products, line 12323](agent.py#L12323); [view_products, line 12351](agent.py#L12351); [_trigger_llm, line 1209](agent.py#L1209); [trigger_llm, line 9077](agent.py#L9077).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_product_pipeline_main, line 11130](agent.py#L11130); [_bind_tool, line 11221](agent.py#L11221); [_bind_tool, line 11229](agent.py#L11229); [agent_main, line 15637](agent.py#L15637); [promptfy_price, line 1009](agent.py#L1009); [promptfy_price, line 8963](agent.py#L8963); [_voucher_clause_ok, line 9889](agent.py#L9889); [_restore_lane_identity, line 11286](agent.py#L11286).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 8277](agent.py#L8277); [/search/view_product_information, line 8282](agent.py#L8282).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [yk_QueryPipeline._identify_task_type, line 11124](agent.py#L11124); [V_QueryPipeline._identify_task_type, line 15448](agent.py#L15448).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cross_attribute_pool, line 6811](agent.py#L6811); [_probe_shop_slot, line 6993](agent.py#L6993); [attr_key_bonus, line 13430](agent.py#L13430); [attr_line_ok, line 13448](agent.py#L13448); [prep_attr_combs, line 13501](agent.py#L13501); [__probe_price_edges__, line 14342](agent.py#L14342).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
