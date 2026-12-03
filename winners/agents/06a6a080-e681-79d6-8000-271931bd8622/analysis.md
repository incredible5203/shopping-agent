# KAK_Boby — version 1

Version: `06a6a080-e681-79d6-8000-271931bd8622`. SHA-256: `ba22baff7d6487b859c706278ccaae7c85bff3059c3b84238b7b30856f1cc180`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 13,809 lines, 752 function/method definitions and 89 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 13801](agent.py#L13801).

Class structure: [KG_ShoppingTaskType](agent.py#L42), [KG_Specs](agent.py#L55), [KG_JsonModel](agent.py#L137), [KG_SubQuery](agent.py#L189), [KG_VoucherOption](agent.py#L207), [KG_QueryInfo](agent.py#L215), [KG_SearchOption](agent.py#L222), [KG_Product](agent.py#L264), [KG_Weight](agent.py#L323), [KG_Support](agent.py#L355), [KG_Gateway](agent.py#L963), [KG_Trace](agent.py#L1144), [KG_Session](agent.py#L1186), [KG_Planner](agent.py#L1435), [KG_Engine](agent.py#L1877), [KG_ProductEngine](agent.py#L2610) (first 16 classes).

Observed service route literals: `/search/find_product` (line 33), `/search/view_product_information` (line 36), `/inference/chat/completions` (line 1030), `/inference/chat/c` (line 4403).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 109), `moonshotai/Kimi-K2.5-TEE` (line 109), `Qwen/Qwen3.5-397B-A17B-TEE` (line 109), `deepseek-ai/DeepSeek-V3.2-TEE` (line 109), `deepseek-ai/DeepSeek-V3.1-TEE` (line 109), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 109), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 109), `google/gemma-4-31B-turbo-TEE` (line 109), `Qwen/Qwen3-32B-TEE` (line 109), `google/gemma-4-31b-it` (line 110), `deepseek/deepseek-v3.2` (line 110), `deepseek/deepseek-chat-v3.1` (line 110), `deepseek/deepseek-chat-v3-0324` (line 110), `openai/gpt-oss-120b` (line 110), `moonshotai/kimi-k2.5` (line 110), `qwen/qwen3-32b` (line 110), `deepseek-ai/D` (line 4312), `google/gemma-4-3` (line 4312), `deepseek/deepseek-cha` (line 4313), `Qwen/Qw` (line 4312), `deepseek-ai/DeepSeek` (line 4312), `deepseek/de` (line 4313).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 109](agent.py#L109); [moonshotai/Kimi-K2.5-TEE, line 109](agent.py#L109); [Qwen/Qwen3.5-397B-A17B-TEE, line 109](agent.py#L109); [deepseek-ai/DeepSeek-V3.2-TEE, line 109](agent.py#L109); [deepseek-ai/DeepSeek-V3.1-TEE, line 109](agent.py#L109); [deepseek-ai/DeepSeek-V3-0324-TEE, line 109](agent.py#L109); [deepseek-ai/DeepSeek-R1-0528-TEE, line 109](agent.py#L109); [google/gemma-4-31B-turbo-TEE, line 109](agent.py#L109).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1089](agent.py#L1089); [view_products, line 1117](agent.py#L1117); [find_products, line 4475](agent.py#L4475); [view_products, line 4504](agent.py#L4504); [find_products, line 9835](agent.py#L9835); [view_products, line 9865](agent.py#L9865); [trigger_llm, line 1037](agent.py#L1037); [trigger_llm, line 4410](agent.py#L4410).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 625](agent.py#L625); [__so2_vsf__, line 2701](agent.py#L2701); [__so2_pick_with_judge__, line 2733](agent.py#L2733); [promptfy_price, line 4296](agent.py#L4296); [__so2_vsf__, line 7099](agent.py#L7099); [__so2_pick_with_judge__, line 7138](agent.py#L7138); [promptfy_price, line 9645](agent.py#L9645); [__so2_vsf__, line 12180](agent.py#L12180).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 33](agent.py#L33); [/search/view_product_information, line 36](agent.py#L36).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [AT_QueryPipeline._identify_task_type, line 13741](agent.py#L13741); [AV_QueryPipeline._identify_task_type, line 13775](agent.py#L13775); [KG_Planner._identify_task_type, line 13704](agent.py#L13704); [KG_Planner._try_voucher_rescue, line 13706](agent.py#L13706).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 7519](agent.py#L7519); [__probe_price_edges__, line 12429](agent.py#L12429).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
