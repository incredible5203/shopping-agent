# power — version 10

Version: `06a6e1c9-2b06-7e1c-8000-0f15c8af088e`. SHA-256: `facb6a71327136134bbaa279e3d484dc2dd9a0c72463c4bc6753457f9d3e0b35`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 13,467 lines, 626 function/method definitions and 80 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 13447](agent.py#L13447).

Class structure: [P_ShoppingTaskType](agent.py#L42), [P_Vocab](agent.py#L61), [P_JsonModel](agent.py#L102), [P_SubQuery](agent.py#L174), [P_VoucherOption](agent.py#L195), [P_QueryInfo](agent.py#L204), [P_SearchOption](agent.py#L214), [P_Product](agent.py#L262), [P_Weight](agent.py#L357), [P_MiscUtil](agent.py#L420), [P_EngineUtil](agent.py#L507), [P_ProxyUtil](agent.py#L798), [P_SegTree](agent.py#L1093), [P_Debugger](agent.py#L1154), [P_Prompt](agent.py#L1213), [P_SearchSession](agent.py#L2102) (first 16 classes).

Observed service route literals: `/search/find_product` (line 13222), `/search/view_product_information` (line 13229), `/inference/chat/completions` (line 919), `/inference/chat/c` (line 9128).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 801), `Qwen/Qwen3.5-397B-A17B-TEE` (line 803), `deepseek-ai/DeepSeek-V3.2-TEE` (line 804), `google/gemma-4-31B-turbo-TEE` (line 805), `Qwen/Qwen3-32B-TEE` (line 805), `google/gemma-4-31b-it` (line 808), `deepseek/deepseek-v3.2` (line 808), `deepseek/deepseek-chat-v3.1` (line 808), `deepseek/deepseek-chat-v3-0324` (line 808), `openai/gpt-oss-120b` (line 809), `moonshotai/kimi-k2.6` (line 809), `qwen/qwen3-32b` (line 809).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 801](agent.py#L801); [Qwen/Qwen3.5-397B-A17B-TEE, line 803](agent.py#L803); [deepseek-ai/DeepSeek-V3.2-TEE, line 804](agent.py#L804); [google/gemma-4-31B-turbo-TEE, line 805](agent.py#L805); [Qwen/Qwen3-32B-TEE, line 805](agent.py#L805); [google/gemma-4-31b-it, line 808](agent.py#L808); [deepseek/deepseek-v3.2, line 808](agent.py#L808); [deepseek/deepseek-chat-v3.1, line 808](agent.py#L808).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1017](agent.py#L1017); [view_products, line 1045](agent.py#L1045); [find_products, line 5576](agent.py#L5576); [view_products, line 5599](agent.py#L5599); [find_products, line 9201](agent.py#L9201); [view_products, line 9231](agent.py#L9231); [trigger_llm, line 927](agent.py#L927); [trigger_llm, line 5535](agent.py#L5535).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 13458](agent.py#L13458); [promptfy_price, line 783](agent.py#L783); [promptfy_price, line 5439](agent.py#L5439); [promptfy_price, line 9011](agent.py#L9011); [__so2_vsf__, line 11546](agent.py#L11546); [__so2_pick_with_judge__, line 11579](agent.py#L11579); [_product_pipeline_main, line 13371](agent.py#L13371); [_shop_pipeline_main, line 13401](agent.py#L13401).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 13222](agent.py#L13222); [/search/view_product_information, line 13229](agent.py#L13229).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 4358](agent.py#L4358); [__probe_price_edges__, line 11795](agent.py#L11795).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
