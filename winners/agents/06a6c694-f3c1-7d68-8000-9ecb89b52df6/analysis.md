# King Boy — version 1

Version: `06a6c694-f3c1-7d68-8000-9ecb89b52df6`. SHA-256: `0743745313d70268da079909813c7ec09fb6846e28a70784f259207dbdfbed64`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,033 lines, 673 function/method definitions and 89 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12025](agent.py#L12025).

Class structure: [OK_ShoppingTaskType](agent.py#L93), [OK_Vocab](agent.py#L116), [OK_JsonModel](agent.py#L128), [OK_SubQuery](agent.py#L192), [OK_VoucherOption](agent.py#L213), [OK_QueryInfo](agent.py#L222), [OK_SearchOption](agent.py#L230), [OK_Product](agent.py#L280), [OK_Weight](agent.py#L345), [OK_TextCodec](agent.py#L389), [OK_MiscUtil](agent.py#L464), [OK_EngineUtil](agent.py#L490), [OK_ProxyUtil](agent.py#L780), [OK_TopKTree](agent.py#L1018), [OK_TraceLog](agent.py#L1065), [OK_Prompt](agent.py#L1111) (first 16 classes).

Observed service route literals: `/search/view_product_information` (line 57), `/search/find_product` (line 6792), `/inference/chat/completions` (line 890), `/inference/chat/c` (line 7894).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 782), `moonshotai/Kimi-K2.5-TEE` (line 782), `Qwen/Qwen3.5-397B-A17B-TEE` (line 782), `deepseek-ai/DeepSeek-V3.2-TEE` (line 782), `deepseek-ai/DeepSeek-V3.1-TEE` (line 782), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 782), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 782), `google/gemma-4-31B-turbo-TEE` (line 782), `Qwen/Qwen3-32B-TEE` (line 782), `google/gemma-4-31b-it` (line 783), `deepseek/deepseek-v3.2` (line 783), `deepseek/deepseek-chat-v3.1` (line 783), `deepseek/deepseek-chat-v3-0324` (line 783), `openai/gpt-oss-120b` (line 783), `moonshotai/kimi-k2.5` (line 783), `qwen/qwen3-32b` (line 783), `deepseek-ai/D` (line 7796), `google/gemma-4-3` (line 7796), `deepseek/deepseek-cha` (line 7797), `Qwen/Qw` (line 7796), `deepseek-ai/DeepSeek` (line 7796), `deepseek/de` (line 7797).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 782](agent.py#L782); [moonshotai/Kimi-K2.5-TEE, line 782](agent.py#L782); [Qwen/Qwen3.5-397B-A17B-TEE, line 782](agent.py#L782); [deepseek-ai/DeepSeek-V3.2-TEE, line 782](agent.py#L782); [deepseek-ai/DeepSeek-V3.1-TEE, line 782](agent.py#L782); [deepseek-ai/DeepSeek-V3-0324-TEE, line 782](agent.py#L782); [deepseek-ai/DeepSeek-R1-0528-TEE, line 782](agent.py#L782); [google/gemma-4-31B-turbo-TEE, line 782](agent.py#L782).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [view_products, line 986](agent.py#L986); [find_products, line 4316](agent.py#L4316); [view_products, line 4339](agent.py#L4339); [find_products, line 7967](agent.py#L7967); [view_products, line 7997](agent.py#L7997); [find_products, line 964](agent.py#L964); [trigger_llm, line 894](agent.py#L894); [trigger_llm, line 4275](agent.py#L4275).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_install_product_tools, line 11874](agent.py#L11874); [promptfy_price, line 763](agent.py#L763); [add_tool_result, line 1296](agent.py#L1296); [__salvage__, line 3618](agent.py#L3618); [promptfy_price, line 4179](agent.py#L4179); [promptfy_price, line 7777](agent.py#L7777); [__so2_vsf__, line 10312](agent.py#L10312); [__so2_pick_with_judge__, line 10345](agent.py#L10345).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/view_product_information, line 57](agent.py#L57); [/search/find_product, line 6792](agent.py#L6792).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [OK_QueryPipeline._identify_task_type, line 11933](agent.py#L11933); [WO_QueryPipeline._identify_task_type, line 11965](agent.py#L11965); [KB_QueryPipeline._identify_task_type, line 11999](agent.py#L11999).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 1974](agent.py#L1974); [attr_line_ok, line 1989](agent.py#L1989); [prep_attr_combs, line 2039](agent.py#L2039); [__probe_price_edges__, line 2798](agent.py#L2798); [__probe_price_edges__, line 10561](agent.py#L10561).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
