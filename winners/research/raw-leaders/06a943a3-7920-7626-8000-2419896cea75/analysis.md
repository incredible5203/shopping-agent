# Tiki-taka — version 2

Version: `06a943a3-7920-7626-8000-2419896cea75`. SHA-256: `557b4da24629b8bd0f88a5f6176d4a14bcdcfdb3733bf0383f807105093090cf`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,571 lines, 686 function/method definitions and 75 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 83](agent.py#L83).

Class structure: [P_ShoppingTaskType](agent.py#L113), [P_Vocab](agent.py#L133), [P_JsonModel](agent.py#L146), [P_SubQuery](agent.py#L207), [P_VoucherOption](agent.py#L228), [P_QueryInfo](agent.py#L237), [P_SearchOption](agent.py#L246), [P_Product](agent.py#L295), [P_Weight](agent.py#L372), [P_TextCodec](agent.py#L413), [P_MiscUtil](agent.py#L486), [P_EngineUtil](agent.py#L516), [P_ProxyUtil](agent.py#L772), [P_Debugger](agent.py#L985), [P_Prompt](agent.py#L1038), [P_SearchSession](agent.py#L1257) (first 16 classes).

Observed service route literals: `/search/find_product` (line 99), `/search/view_product_information` (line 104), `/inference/chat/completions` (line 4394).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 774), `Qwen/Qwen3.5-397B-A17B-TEE` (line 774), `deepseek-ai/DeepSeek-V3.2-TEE` (line 774), `deepseek-ai/DeepSeek-V3.1-TEE` (line 774), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 774), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 774), `google/gemma-4-31B-turbo-TEE` (line 774), `Qwen/Qwen3-32B-TEE` (line 774), `google/gemma-4-31b-it` (line 775), `deepseek/deepseek-v3.2` (line 775), `deepseek/deepseek-chat-v3.1` (line 775), `deepseek/deepseek-chat-v3-0324` (line 775), `openai/gpt-oss-120b` (line 775), `qwen/qwen3-32b` (line 775), `Qwen/Qwen3.6-27B-TEE` (line 8751), `z-ai/glm-5.2` (line 8752), `moonshotai/kimi-k2.6` (line 8752), `z-ai/glm-5.1` (line 8752), `qwen/qwen3.5-397b-a17b` (line 8752), `qwen/qwen3.6-27b` (line 8752), `deepseek/deepseek-r1-0528` (line 8752).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 774](agent.py#L774); [Qwen/Qwen3.5-397B-A17B-TEE, line 774](agent.py#L774); [deepseek-ai/DeepSeek-V3.2-TEE, line 774](agent.py#L774); [deepseek-ai/DeepSeek-V3.1-TEE, line 774](agent.py#L774); [deepseek-ai/DeepSeek-V3-0324-TEE, line 774](agent.py#L774); [deepseek-ai/DeepSeek-R1-0528-TEE, line 774](agent.py#L774); [google/gemma-4-31B-turbo-TEE, line 774](agent.py#L774); [Qwen/Qwen3-32B-TEE, line 774](agent.py#L774).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 926](agent.py#L926); [view_products, line 954](agent.py#L954); [find_products, line 4423](agent.py#L4423); [view_products, line 4451](agent.py#L4451); [find_products, line 8927](agent.py#L8927); [view_products, line 8955](agent.py#L8955); [trigger_llm, line 883](agent.py#L883); [_trigger_llm, line 4321](agent.py#L4321).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [module configuration, line 7905](agent.py#L7905); [module configuration, line 11570](agent.py#L11570); [_bind_lane_tool, line 11396](agent.py#L11396); [_bind_lane_tool, line 11404](agent.py#L11404); [promptfy_price, line 755](agent.py#L755); [promptfy_price, line 4201](agent.py#L4201); [promptfy_price, line 8731](agent.py#L8731); [__salvage__, line 11296](agent.py#L11296).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 99](agent.py#L99); [/search/view_product_information, line 104](agent.py#L104).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 2073](agent.py#L2073); [attr_line_ok, line 2088](agent.py#L2088); [prep_attr_combs, line 2137](agent.py#L2137); [_cross_attribute_pool, line 7001](agent.py#L7001); [_probe_shop_slot, line 7117](agent.py#L7117); [attr_key_bonus, line 10008](agent.py#L10008); [attr_line_ok, line 10026](agent.py#L10026); [prep_attr_combs, line 10079](agent.py#L10079).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
