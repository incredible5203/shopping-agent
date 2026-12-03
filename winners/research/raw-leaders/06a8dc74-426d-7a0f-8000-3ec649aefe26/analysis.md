# 008 — version 2

Version: `06a8dc74-426d-7a0f-8000-3ec649aefe26`. SHA-256: `cb5bb8bdb0253d898a27cbf7be6a7627715a7ba6ed6a4892df2c243684ea7f2f`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,232 lines, 3233 function/method definitions and 29 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 23](agent.py#L23).

Class structure: [ShoppingTaskType](agent.py#L104), [Vocab](agent.py#L128), [JsonModel](agent.py#L168), [SubQuery](agent.py#L218), [VoucherOption](agent.py#L232), [QueryInfo](agent.py#L240), [SearchOption](agent.py#L248), [Product](agent.py#L283), [Weight](agent.py#L348), [TextCodec](agent.py#L395), [MiscUtil](agent.py#L422), [EngineUtil](agent.py#L438), [ProxyUtil](agent.py#L683), [SegTree](agent.py#L881), [Debugger](agent.py#L925), [Prompt](agent.py#L969) (first 16 classes).

Observed service route literals: `/search/find_product` (line 47), `/search/view_product_information` (line 51), `/inference/chat/completions` (line 778).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 686), `moonshotai/Kimi-K2.5-TEE` (line 686), `Qwen/Qwen3.5-397B-A17B-TEE` (line 688), `deepseek-ai/DeepSeek-V3.2-TEE` (line 690), `deepseek-ai/DeepSeek-V3.1-TEE` (line 690), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 690), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 690), `google/gemma-4-31B-turbo-TEE` (line 691), `Qwen/Qwen3-32B-TEE` (line 691), `google/gemma-4-31b-it` (line 694), `deepseek/deepseek-v3.2` (line 694), `deepseek/deepseek-chat-v3.1` (line 694), `deepseek/deepseek-chat-v3-0324` (line 694), `openai/gpt-oss-120b` (line 695), `moonshotai/kimi-k2.5` (line 695), `qwen/qwen3-32b` (line 695).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 686](agent.py#L686); [moonshotai/Kimi-K2.5-TEE, line 686](agent.py#L686); [Qwen/Qwen3.5-397B-A17B-TEE, line 688](agent.py#L688); [deepseek-ai/DeepSeek-V3.2-TEE, line 690](agent.py#L690); [deepseek-ai/DeepSeek-V3.1-TEE, line 690](agent.py#L690); [deepseek-ai/DeepSeek-V3-0324-TEE, line 690](agent.py#L690); [deepseek-ai/DeepSeek-R1-0528-TEE, line 690](agent.py#L690); [google/gemma-4-31B-turbo-TEE, line 691](agent.py#L691).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 814](agent.py#L814); [view_products, line 837](agent.py#L837); [trigger_llm, line 780](agent.py#L780).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 671](agent.py#L671); [_vsf_filter, line 3462](agent.py#L3462); [_pick_with_judge, line 3503](agent.py#L3503).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 47](agent.py#L47); [/search/view_product_information, line 51](agent.py#L51).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 2653](agent.py#L2653); [attr_line_ok, line 2665](agent.py#L2665); [prep_attr_combs, line 2695](agent.py#L2695); [__probe_price_edges__, line 3833](agent.py#L3833).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
