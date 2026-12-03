# 0727-VII — version 14

Version: `06a7f697-edd7-7aa8-8000-1970c7309383`. SHA-256: `0818185f64c627cc9d4823d01c2427262c4a7e9e89d1ce25a02019d8ebd0c626`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 3 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,903 lines, 566 function/method definitions and 74 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 8885](agent.py#L8885).

Class structure: [FN_ShoppingTaskType](agent.py#L65), [FN_Vocab](agent.py#L79), [FN_JsonModel](agent.py#L89), [FN_SubQuery](agent.py#L126), [FN_VoucherOption](agent.py#L139), [FN_QueryInfo](agent.py#L147), [FN_SearchOption](agent.py#L154), [FN_Product](agent.py#L182), [FN_Weight](agent.py#L232), [FN_MiscUtil](agent.py#L264), [FN_EngineUtil](agent.py#L324), [FN_ProxyUtil](agent.py#L605), [FN_Debugger](agent.py#L802), [FN_Prompt](agent.py#L841), [FN_SearchSession](agent.py#L1455), [FN_QueryPipeline](agent.py#L1675) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3235), `/search/view_product_information` (line 3238), `/inference/chat/completions` (line 670), `/inference/chat/c` (line 4033).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 607), `Qwen/Qwen3.5-397B-A17B-TEE` (line 607), `Qwen/Qwen3.6-27B-TEE` (line 607), `google/gemma-4-31B-turbo-TEE` (line 607), `deepseek-ai/DeepSeek-V3.2-TEE` (line 607), `Qwen/Qwen3-32B-TEE` (line 607), `deepseek-ai/DeepSeek-V3.1-TEE` (line 607), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 607), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 607), `z-ai/glm-5.2` (line 608), `moonshotai/kimi-k2.6` (line 608), `openai/gpt-oss-120b` (line 608), `z-ai/glm-5.1` (line 608), `google/gemma-4-31b-it` (line 608), `deepseek/deepseek-v3.2` (line 608), `qwen/qwen3.5-397b-a17b` (line 608), `qwen/qwen3.6-27b` (line 608), `deepseek/deepseek-chat-v3.1` (line 608), `deepseek/deepseek-chat-v3-0324` (line 608), `deepseek/deepseek-r1-0528` (line 608), `qwen/qwen3-32b` (line 608).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 607](agent.py#L607); [Qwen/Qwen3.5-397B-A17B-TEE, line 607](agent.py#L607); [Qwen/Qwen3.6-27B-TEE, line 607](agent.py#L607); [google/gemma-4-31B-turbo-TEE, line 607](agent.py#L607); [deepseek-ai/DeepSeek-V3.2-TEE, line 607](agent.py#L607); [Qwen/Qwen3-32B-TEE, line 607](agent.py#L607); [deepseek-ai/DeepSeek-V3.1-TEE, line 607](agent.py#L607); [deepseek-ai/DeepSeek-V3-0324-TEE, line 607](agent.py#L607).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 717](agent.py#L717); [find_products, line 751](agent.py#L751); [view_products, line 772](agent.py#L772); [find_products, line 4092](agent.py#L4092); [view_products, line 4115](agent.py#L4115); [search, line 6811](agent.py#L6811); [view, line 6837](agent.py#L6837); [trigger_llm, line 676](agent.py#L676).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 593](agent.py#L593); [__verify_shortlist__, line 2476](agent.py#L2476); [__build_targeted_sos_llm__, line 2544](agent.py#L2544); [promptfy_price, line 3947](agent.py#L3947); [promptfy_price, line 7093](agent.py#L7093); [_LOO_restore_identity, line 8701](agent.py#L8701); [_LOO_restore_identity, line 8705](agent.py#L8705); [__finalize__, line 8737](agent.py#L8737).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3235](agent.py#L3235); [/search/view_product_information, line 3238](agent.py#L3238).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [LOO_Agent.__finalize__, line 8740](agent.py#L8740); [FN_QueryPipeline._identify_task_type, line 8825](agent.py#L8825); [AT_QueryPipeline._identify_task_type, line 8847](agent.py#L8847); [LOO_Agent.__classify__, line 8870](agent.py#L8870).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
