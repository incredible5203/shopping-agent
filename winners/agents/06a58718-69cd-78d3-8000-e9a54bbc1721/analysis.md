# awesome3-1 — version 1

Version: `06a58718-69cd-78d3-8000-e9a54bbc1721`. SHA-256: `a5320d08ef6b8b56338d8e3d7328515000e3095230a588afe25f58eeebe477e1`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,293 lines, 558 function/method definitions and 31 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 36](agent.py#L36).

Class structure: [TemperatureController](agent.py#L136), [SegTree](agent.py#L188), [JsonModel](agent.py#L251), [Prompt](agent.py#L404), [ShoppingTaskType](agent.py#L1293), [MiscUtil](agent.py#L1308), [Product](agent.py#L1479), [Vocab](agent.py#L1561), [MultiModelVotingSystem](agent.py#L1604), [SubQuery](agent.py#L1787), [EnhancementBenchSettings](agent.py#L1996), [EdgeCaseProcessor](agent.py#L2010), [PatchConfig](agent.py#L2249), [FuzzyBoundaryLogic](agent.py#L2288), [Weight](agent.py#L2536), [SearchOption](agent.py#L2598) (first 16 classes).

Observed service route literals: `/search/find_product` (line 65), `/search/view_product_information` (line 70), `/inference/chat/completions` (line 3195).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 2819), `moonshotai/Kimi-K2.5-TEE` (line 2819), `Qwen/Qwen3.5-397B-A17B-TEE` (line 2821), `deepseek-ai/DeepSeek-V3.2-TEE` (line 2823), `deepseek-ai/DeepSeek-V3.1-TEE` (line 2823), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 2823), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 2823), `google/gemma-4-31B-turbo-TEE` (line 2824), `Qwen/Qwen3-32B-TEE` (line 2824), `google/gemma-4-31b-it` (line 2827), `deepseek/deepseek-v3.2` (line 2827), `deepseek/deepseek-chat-v3.1` (line 2827), `deepseek/deepseek-chat-v3-0324` (line 2827), `openai/gpt-oss-120b` (line 2828), `moonshotai/kimi-k2.5` (line 2828), `qwen/qwen3-32b` (line 2828).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 2819](agent.py#L2819); [moonshotai/Kimi-K2.5-TEE, line 2819](agent.py#L2819); [Qwen/Qwen3.5-397B-A17B-TEE, line 2821](agent.py#L2821); [deepseek-ai/DeepSeek-V3.2-TEE, line 2823](agent.py#L2823); [deepseek-ai/DeepSeek-V3.1-TEE, line 2823](agent.py#L2823); [deepseek-ai/DeepSeek-V3-0324-TEE, line 2823](agent.py#L2823); [deepseek-ai/DeepSeek-R1-0528-TEE, line 2823](agent.py#L2823); [google/gemma-4-31B-turbo-TEE, line 2824](agent.py#L2824).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 3293](agent.py#L3293); [view_products, line 3321](agent.py#L3321); [trigger_llm, line 3203](agent.py#L3203).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [module configuration, line 255](agent.py#L255); [module configuration, line 260](agent.py#L260); [module configuration, line 265](agent.py#L265); [module configuration, line 2294](agent.py#L2294); [module configuration, line 2299](agent.py#L2299); [module configuration, line 2304](agent.py#L2304); [module configuration, line 2309](agent.py#L2309); [module configuration, line 2314](agent.py#L2314).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 65](agent.py#L65); [/search/view_product_information, line 70](agent.py#L70).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 7021](agent.py#L7021); [crimson_merge_attributes, line 323](agent.py#L323); [crimson_merge_attributes, line 2372](agent.py#L2372); [crimson_merge_attributes, line 3543](agent.py#L3543); [crimson_merge_attributes, line 6717](agent.py#L6717); [crimson_merge_attributes, line 8321](agent.py#L8321); [crimson_merge_attributes, line 8847](agent.py#L8847); [crimson_merge_attributes, line 1397](agent.py#L1397).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
