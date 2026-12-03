# Oro loves Egypt star go — version 1

Version: `06a68755-b485-7c14-8000-81859d9372ca`. SHA-256: `c5b8070c3823a2c7bfc8b980067a010bcbc613f7b953d70932efba22f7c3278b`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 10,013 lines, 642 function/method definitions and 74 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 10005](agent.py#L10005).

Class structure: [EG_ShoppingTaskType](agent.py#L37), [EG_Specs](agent.py#L52), [EG_JsonModel](agent.py#L135), [EG_SubQuery](agent.py#L192), [EG_VoucherOption](agent.py#L213), [EG_QueryInfo](agent.py#L222), [EG_SearchOption](agent.py#L230), [EG_Product](agent.py#L279), [EG_Weight](agent.py#L344), [EG_Support](agent.py#L381), [EG_Gateway](agent.py#L1035), [EG_Trace](agent.py#L1230), [EG_Session](agent.py#L1280), [EG_Planner](agent.py#L1552), [EG_Engine](agent.py#L2021), [EG_ProductEngine](agent.py#L2796) (first 16 classes).

Observed service route literals: `/search/find_product` (line 9776), `/search/view_product_information` (line 9780), `/inference/chat/completions` (line 1110).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 106), `moonshotai/Kimi-K2.5-TEE` (line 106), `Qwen/Qwen3.5-397B-A17B-TEE` (line 106), `deepseek-ai/DeepSeek-V3.2-TEE` (line 106), `deepseek-ai/DeepSeek-V3.1-TEE` (line 106), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 106), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 106), `google/gemma-4-31B-turbo-TEE` (line 106), `Qwen/Qwen3-32B-TEE` (line 106), `google/gemma-4-31b-it` (line 107), `deepseek/deepseek-v3.2` (line 107), `deepseek/deepseek-chat-v3.1` (line 107), `deepseek/deepseek-chat-v3-0324` (line 107), `openai/gpt-oss-120b` (line 107), `moonshotai/kimi-k2.5` (line 107), `qwen/qwen3-32b` (line 107).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 106](agent.py#L106); [moonshotai/Kimi-K2.5-TEE, line 106](agent.py#L106); [Qwen/Qwen3.5-397B-A17B-TEE, line 106](agent.py#L106); [deepseek-ai/DeepSeek-V3.2-TEE, line 106](agent.py#L106); [deepseek-ai/DeepSeek-V3.1-TEE, line 106](agent.py#L106); [deepseek-ai/DeepSeek-V3-0324-TEE, line 106](agent.py#L106); [deepseek-ai/DeepSeek-R1-0528-TEE, line 106](agent.py#L106); [google/gemma-4-31B-turbo-TEE, line 106](agent.py#L106).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1170](agent.py#L1170); [view_products, line 1199](agent.py#L1199); [find_products, line 4747](agent.py#L4747); [view_products, line 4771](agent.py#L4771); [find_products, line 7593](agent.py#L7593); [view_products, line 7617](agent.py#L7617); [trigger_llm, line 1117](agent.py#L1117); [trigger_llm, line 4705](agent.py#L4705).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 668](agent.py#L668); [__so2_vsf__, line 2891](agent.py#L2891); [__so2_pick_with_judge__, line 2924](agent.py#L2924); [promptfy_price, line 4598](agent.py#L4598); [promptfy_price, line 7430](agent.py#L7430).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 9776](agent.py#L9776); [/search/view_product_information, line 9780](agent.py#L9780).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 3097](agent.py#L3097); [attr_key_bonus, line 8576](agent.py#L8576); [attr_line_ok, line 8591](agent.py#L8591); [prep_attr_combs, line 8640](agent.py#L8640); [__probe_price_edges__, line 9389](agent.py#L9389).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
