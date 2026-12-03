# TOP-TOP-TOP — version 1

Version: `06a8a6ec-e196-7bee-8000-508b5b96ba4a`. SHA-256: `57641a06c7af81d3b6586653afb9f3af923c6fbf2b506a9fc0253c79ddd41954`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,267 lines, 650 function/method definitions and 82 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11259](agent.py#L11259).

Class structure: [ppp_Angel_P_ShoppingTaskType](agent.py#L69), [ppp_Angel_P_Vocab](agent.py#L84), [ppp_Angel_P_JsonModel](agent.py#L95), [ppp_Angel_P_SubQuery](agent.py#L147), [ppp_Angel_P_VoucherOption](agent.py#L165), [ppp_Angel_P_QueryInfo](agent.py#L173), [ppp_Angel_P_SearchOption](agent.py#L180), [ppp_Angel_P_Product](agent.py#L222), [ppp_Angel_P_Weight](agent.py#L281), [ppp_Angel_P_MiscUtil](agent.py#L317), [ppp_Angel_P_EngineUtil](agent.py#L387), [ppp_Angel_P_ProxyUtil](agent.py#L710), [ppp_Angel_P_Debugger](agent.py#L917), [ppp_Angel_P_Prompt](agent.py#L961), [ppp_Angel_P_SearchSession](agent.py#L1118), [ppp_Angel_P_QueryPipeline](agent.py#L1346) (first 16 classes).

Observed service route literals: `/search/find_product` (line 58), `/search/view_product_information` (line 62), `/inference/chat/completions` (line 3994).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 712), `Qwen/Qwen3.5-397B-A17B-TEE` (line 712), `deepseek-ai/DeepSeek-V3.2-TEE` (line 712), `google/gemma-4-31B-turbo-TEE` (line 712), `Qwen/Qwen3-32B-TEE` (line 712), `google/gemma-4-31b-it` (line 713), `deepseek/deepseek-v3.2` (line 713), `deepseek/deepseek-chat-v3.1` (line 713), `deepseek/deepseek-chat-v3-0324` (line 713), `openai/gpt-oss-120b` (line 713), `moonshotai/kimi-k2.6` (line 713), `qwen/qwen3-32b` (line 713), `qwen/qwen3.5-397b-a17b` (line 9789), `z-ai/glm-5.1` (line 9789), `z-ai/glm-5.2` (line 9789), `deepseek/deepseek-r1-0528` (line 9789).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 712](agent.py#L712); [Qwen/Qwen3.5-397B-A17B-TEE, line 712](agent.py#L712); [deepseek-ai/DeepSeek-V3.2-TEE, line 712](agent.py#L712); [google/gemma-4-31B-turbo-TEE, line 712](agent.py#L712); [Qwen/Qwen3-32B-TEE, line 712](agent.py#L712); [google/gemma-4-31b-it, line 713](agent.py#L713); [deepseek/deepseek-v3.2, line 713](agent.py#L713); [deepseek/deepseek-chat-v3.1, line 713](agent.py#L713).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 829](agent.py#L829); [find_products, line 869](agent.py#L869); [view_products, line 892](agent.py#L892); [find_products, line 4049](agent.py#L4049); [view_products, line 4076](agent.py#L4076); [search, line 9846](agent.py#L9846); [view, line 9867](agent.py#L9867); [trigger_llm, line 787](agent.py#L787).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [ppp__bind_harness_tool, line 3100](agent.py#L3100); [vvv__voucher_pipeline_main, line 11212](agent.py#L11212); [_bind_tool, line 11234](agent.py#L11234); [promptfy_price, line 696](agent.py#L696); [__verify_shortlist__, line 2205](agent.py#L2205); [__build_targeted_sos_llm__, line 2288](agent.py#L2288); [promptfy_price, line 3768](agent.py#L3768); [promptfy_price, line 10048](agent.py#L10048).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 58](agent.py#L58); [/search/view_product_information, line 62](agent.py#L62).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [ppp_Angel_P_QueryPipeline._identify_task_type, line 3069](agent.py#L3069); [vvv_ll_Agent.__classify__, line 11207](agent.py#L11207).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cross_attribute_pool, line 8173](agent.py#L8173); [_probe_shop_slot, line 8300](agent.py#L8300).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
