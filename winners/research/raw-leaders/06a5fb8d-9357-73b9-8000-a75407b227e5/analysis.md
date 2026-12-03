# LOL — version 1

Version: `06a5fb8d-9357-73b9-8000-a75407b227e5`. SHA-256: `f872968d55acafd8f93f2dbbed3a43ccccca7e1ff8754a9677ffff8eac4f4e8c`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,425 lines, 737 function/method definitions and 96 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11410](agent.py#L11410).

Class structure: [M0_ShoppingTaskType](agent.py#L88), [M0_Vocab](agent.py#L111), [M0_HOO19_HardTokens](agent.py#L122), [M0_HOO19_CoverageConsensus](agent.py#L220), [M0_HOO19_PrecisionGate](agent.py#L256), [M0_JsonModel](agent.py#L322), [M0_SubQuery](agent.py#L379), [M0_VoucherOption](agent.py#L400), [M0_QueryInfo](agent.py#L409), [M0_SearchOption](agent.py#L417), [M0_Product](agent.py#L466), [M0_Weight](agent.py#L531), [M0_MiscUtil](agent.py#L573), [M0_EngineUtil](agent.py#L651), [M0_ProxyUtil](agent.py#L899), [M0_SegTree](agent.py#L1087) (first 16 classes).

Observed service route literals: `/search/find_product` (line 41), `/search/view_product_information` (line 46), `/inference/chat/completions` (line 985).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 901), `moonshotai/Kimi-K2.5-TEE` (line 901), `Qwen/Qwen3.5-397B-A17B-TEE` (line 901), `deepseek-ai/DeepSeek-V3.2-TEE` (line 901), `deepseek-ai/DeepSeek-V3.1-TEE` (line 901), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 901), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 901), `google/gemma-4-31B-turbo-TEE` (line 901), `Qwen/Qwen3-32B-TEE` (line 901), `google/gemma-4-31b-it` (line 902), `deepseek/deepseek-v3.2` (line 902), `deepseek/deepseek-chat-v3.1` (line 902), `deepseek/deepseek-chat-v3-0324` (line 902), `openai/gpt-oss-120b` (line 902), `moonshotai/kimi-k2.5` (line 902), `qwen/qwen3-32b` (line 902).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 901](agent.py#L901); [moonshotai/Kimi-K2.5-TEE, line 901](agent.py#L901); [Qwen/Qwen3.5-397B-A17B-TEE, line 901](agent.py#L901); [deepseek-ai/DeepSeek-V3.2-TEE, line 901](agent.py#L901); [deepseek-ai/DeepSeek-V3.1-TEE, line 901](agent.py#L901); [deepseek-ai/DeepSeek-V3-0324-TEE, line 901](agent.py#L901); [deepseek-ai/DeepSeek-R1-0528-TEE, line 901](agent.py#L901); [google/gemma-4-31B-turbo-TEE, line 901](agent.py#L901).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1034](agent.py#L1034); [view_products, line 1058](agent.py#L1058); [find_products, line 4879](agent.py#L4879); [view_products, line 4903](agent.py#L4903); [find_products, line 8622](agent.py#L8622); [view_products, line 8646](agent.py#L8646); [trigger_llm, line 992](agent.py#L992); [trigger_llm, line 4826](agent.py#L4826).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 882](agent.py#L882); [_vsf_shortlist, line 2805](agent.py#L2805); [_pick_with_judge, line 2845](agent.py#L2845); [promptfy_price, line 4716](agent.py#L4716); [__so2_vsf__, line 6647](agent.py#L6647); [__so2_pick_with_judge__, line 6680](agent.py#L6680); [promptfy_price, line 8453](agent.py#L8453).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 41](agent.py#L41); [/search/view_product_information, line 46](agent.py#L46).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 3006](agent.py#L3006); [__probe_price_edges__, line 6849](agent.py#L6849); [attr_key_bonus, line 9614](agent.py#L9614); [attr_line_ok, line 9629](agent.py#L9629); [prep_attr_combs, line 9678](agent.py#L9678); [__probe_price_edges__, line 10435](agent.py#L10435).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
