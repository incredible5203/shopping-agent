# teddy — version 4

Version: `06a474eb-d546-7e8f-8000-1f4e743b75ae`. SHA-256: `0913aea3dfaedbadae50d71293e3791b1d862f0ebcf3ebd382ad06ad35f72d6b`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,644 lines, 501 function/method definitions and 66 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 9635](agent.py#L9635).

Class structure: [P_Prompt](agent.py#L56), [P_Challenge](agent.py#L542), [P_Vocab](agent.py#L557), [P_JsonModel](agent.py#L635), [P_SubQuery](agent.py#L707), [P_VoucherOption](agent.py#L728), [P_QueryInfo](agent.py#L737), [P_SearchOption](agent.py#L747), [P_Product](agent.py#L795), [P_Weight](agent.py#L874), [P_MiscUtil](agent.py#L931), [P_ProxyUtil](agent.py#L1016), [P_EngineUtil](agent.py#L1244), [P_SegTree](agent.py#L1548), [P_Debugger](agent.py#L1585), [P_Session](agent.py#L1642) (first 16 classes).

Observed service route literals: `/search/find_product` (line 40), `/search/view_product_information` (line 45), `/inference/chat/completions` (line 1098).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1022), `moonshotai/Kimi-K2.5-TEE` (line 1022), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1024), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1026), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1026), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1026), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1026), `google/gemma-4-31B-turbo-TEE` (line 1027), `Qwen/Qwen3-32B-TEE` (line 1027), `deepseek/deepseek-v3.2` (line 1030), `deepseek/deepseek-chat-v3.1` (line 1030), `deepseek/deepseek-chat-v3-0324` (line 1030), `google/gemma-4-31b-it` (line 1031), `openai/gpt-oss-120b` (line 1031), `moonshotai/kimi-k2.5` (line 1031), `qwen/qwen3-32b` (line 1031), `moonshotai/kimi-k2.6` (line 6919), `z-ai/glm-5.1` (line 6921), `z-ai/glm-5` (line 6922), `qwen/qwen3.5-397b-a17b` (line 6923).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1022](agent.py#L1022); [moonshotai/Kimi-K2.5-TEE, line 1022](agent.py#L1022); [Qwen/Qwen3.5-397B-A17B-TEE, line 1024](agent.py#L1024); [deepseek-ai/DeepSeek-V3.2-TEE, line 1026](agent.py#L1026); [deepseek-ai/DeepSeek-V3.1-TEE, line 1026](agent.py#L1026); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1026](agent.py#L1026); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1026](agent.py#L1026); [google/gemma-4-31B-turbo-TEE, line 1027](agent.py#L1027).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [V_find_items, line 6980](agent.py#L6980); [V_view_items, line 7005](agent.py#L7005); [find_products, line 1194](agent.py#L1194); [view_products, line 1223](agent.py#L1223); [find_products, line 4251](agent.py#L4251); [view_products, line 4272](agent.py#L4272); [trigger_llm, line 1106](agent.py#L1106); [trigger_llm, line 4216](agent.py#L4216).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 1531](agent.py#L1531); [promptfy_price, line 4508](agent.py#L4508); [__verify_shortlist__, line 5168](agent.py#L5168); [__build_targeted_sos_llm__, line 5281](agent.py#L5281); [promptfy_price, line 6445](agent.py#L6445).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 40](agent.py#L40); [/search/view_product_information, line 45](agent.py#L45).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__weigh_attr_valid__, line 4971](agent.py#L4971); [p_iterate_flat_attribute_pairs_from_detail, line 6199](agent.py#L6199); [p_score_attribute_text_overlap, line 6209](agent.py#L6209); [p_case_sensitive_attribute_score, line 6330](agent.py#L6330); [__deprecate_sku_attr__, line 8668](agent.py#L8668); [_collect_attr_words, line 6331](agent.py#L6331).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
