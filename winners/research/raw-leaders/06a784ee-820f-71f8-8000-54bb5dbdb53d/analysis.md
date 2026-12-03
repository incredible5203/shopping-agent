# Runfaster — version 2

Version: `06a784ee-820f-71f8-8000-54bb5dbdb53d`. SHA-256: `49d035c40ff2401e738610964fa0726579992062580871b395a346154cf7601d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,606 lines, 630 function/method definitions and 92 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11575](agent.py#L11575).

Class structure: [LP_Prompt](agent.py#L172), [LP_Vocab](agent.py#L355), [LP_ExtTool](agent.py#L437), [LP_Challenge](agent.py#L456), [LP_JsonModel](agent.py#L473), [LP_Voucher](agent.py#L524), [LP_SubQuery](agent.py#L578), [LP_Query](agent.py#L599), [LP_Keywords](agent.py#L609), [LP_Filter](agent.py#L630), [LP_Product](agent.py#L656), [LP_Weight](agent.py#L702), [LP_BundleScore](agent.py#L765), [LP_Misc](agent.py#L797), [LP_Proxy](agent.py#L963), [LP_Util](agent.py#L1138) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3627), `/search/view_product_information` (line 3630), `/inference/chat/completions` (line 3271).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 968), `deepseek-ai/DeepSeek-V3.2-TEE` (line 968), `deepseek-ai/DeepSeek-V3.1-TEE` (line 968), `Qwen/Qwen3.5-397B-A17B-TEE` (line 968), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 969), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 969), `Qwen/Qwen3-32B-TEE` (line 970), `google/gemma-4-31B-turbo-TEE` (line 970), `deepseek/deepseek-v3.2` (line 3572), `google/gemma-4-31b-it` (line 3574), `deepseek/deepseek-chat-v3.1` (line 3576), `moonshotai/Kimi-K2.5-TEE` (line 4353), `deepseek/deepseek-chat-v3-0324` (line 4361), `openai/gpt-oss-120b` (line 4362), `moonshotai/kimi-k2.5` (line 4362), `qwen/qwen3-32b` (line 4362).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 968](agent.py#L968); [deepseek-ai/DeepSeek-V3.2-TEE, line 968](agent.py#L968); [deepseek-ai/DeepSeek-V3.1-TEE, line 968](agent.py#L968); [Qwen/Qwen3.5-397B-A17B-TEE, line 968](agent.py#L968); [deepseek-ai/DeepSeek-V3-0324-TEE, line 969](agent.py#L969); [deepseek-ai/DeepSeek-R1-0528-TEE, line 969](agent.py#L969); [Qwen/Qwen3-32B-TEE, line 970](agent.py#L970); [google/gemma-4-31B-turbo-TEE, line 970](agent.py#L970).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [invoke_registered_sandbox_tool_with_retry, line 3220](agent.py#L3220); [call_api, line 3429](agent.py#L3429); [search, line 1058](agent.py#L1058); [view, line 1084](agent.py#L1084); [invoke_registered_sandbox_tool_with_retry, line 3232](agent.py#L3232); [call_api, line 3441](agent.py#L3441); [find_products, line 4547](agent.py#L4547); [view_products, line 4568](agent.py#L4568).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [LP__alt_quiet_probe, line 2760](agent.py#L2760); [LP__alt_model_choose, line 3290](agent.py#L3290); [LP__enrich_listings, line 3478](agent.py#L3478); [V_resolve_engine_cls, line 7902](agent.py#L7902); [V_cast_model, line 8252](agent.py#L8252); [_bind_harness_tool, line 11331](agent.py#L11331); [_bind_harness_tool, line 11339](agent.py#L11339); [_combo_route, line 11420](agent.py#L11420).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3627](agent.py#L3627); [/search/view_product_information, line 3630](agent.py#L3630).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [QueryPipeline._identify_task_type, line 11510](agent.py#L11510); [V_QueryPipeline._identify_task_type, line 11551](agent.py#L11551).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [LP__alt_quiet_probe, line 2754](agent.py#L2754); [LP__alt_probe_product, line 3313](agent.py#L3313); [_probe, line 3324](agent.py#L3324).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
