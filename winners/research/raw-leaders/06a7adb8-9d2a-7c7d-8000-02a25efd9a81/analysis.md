# TTTTT — version 1

Version: `06a7adb8-9d2a-7c7d-8000-02a25efd9a81`. SHA-256: `320d797bd43b791cb2743402023f6a2b2531cfe3ae7c6ee96bc178a4152bfc00`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 14,145 lines, 786 function/method definitions and 126 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 13863](agent.py#L13863).

Class structure: [pa_ShoppingTaskType](agent.py#L289), [pa_Vocab](agent.py#L307), [pa_JsonModel](agent.py#L319), [pa_SubQuery](agent.py#L376), [pa_VoucherOption](agent.py#L397), [pa_QueryInfo](agent.py#L406), [pa_SearchOption](agent.py#L414), [pa_Product](agent.py#L463), [pa_Weight](agent.py#L528), [pa_TextCodec](agent.py#L569), [pa_MiscUtil](agent.py#L642), [pa_EngineUtil](agent.py#L672), [pa_ProxyUtil](agent.py#L1040), [pa_Debugger](agent.py#L1239), [pa_Prompt](agent.py#L1292), [pa_SearchSession](agent.py#L1459) (first 16 classes).

Observed service route literals: `/search/find_product` (line 276), `/search/view_product_information` (line 280), `/inference/chat/completions` (line 1129).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1042), `moonshotai/Kimi-K2.5-TEE` (line 1042), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1042), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1042), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1042), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1042), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1042), `google/gemma-4-31B-turbo-TEE` (line 1042), `Qwen/Qwen3-32B-TEE` (line 1042), `google/gemma-4-31b-it` (line 1043), `deepseek/deepseek-v3.2` (line 1043), `deepseek/deepseek-chat-v3.1` (line 1043), `deepseek/deepseek-chat-v3-0324` (line 1043), `openai/gpt-oss-120b` (line 1043), `moonshotai/kimi-k2.5` (line 1043), `qwen/qwen3-32b` (line 1043).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1042](agent.py#L1042); [moonshotai/Kimi-K2.5-TEE, line 1042](agent.py#L1042); [Qwen/Qwen3.5-397B-A17B-TEE, line 1042](agent.py#L1042); [deepseek-ai/DeepSeek-V3.2-TEE, line 1042](agent.py#L1042); [deepseek-ai/DeepSeek-V3.1-TEE, line 1042](agent.py#L1042); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1042](agent.py#L1042); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1042](agent.py#L1042); [google/gemma-4-31B-turbo-TEE, line 1042](agent.py#L1042).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [view_products, line 1195](agent.py#L1195); [find_products, line 1235](agent.py#L1235); [find_products, line 4406](agent.py#L4406); [view_products, line 4442](agent.py#L4442); [find_products, line 10872](agent.py#L10872); [view_products, line 10901](agent.py#L10901); [search, line 9491](agent.py#L9491); [view, line 9508](agent.py#L9508).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 934](agent.py#L934); [promptfy_price, line 4168](agent.py#L4168); [promptfy_price, line 10350](agent.py#L10350); [__arm_stopwatch__, line 2272](agent.py#L2272); [__consult_watch__, line 2280](agent.py#L2280); [__consult_watch__, line 2285](agent.py#L2285); [__enact_filter__, line 2300](agent.py#L2300); [__enact_filter__, line 2305](agent.py#L2305).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 276](agent.py#L276); [/search/view_product_information, line 280](agent.py#L280).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 2104](agent.py#L2104); [attr_line_ok, line 2119](agent.py#L2119); [prep_attr_combs, line 2168](agent.py#L2168); [__probe_filtered_combo__, line 2900](agent.py#L2900); [_probe_price_edges, line 8195](agent.py#L8195); [__probe_price_edges__, line 12559](agent.py#L12559).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
