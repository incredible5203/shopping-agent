# Bevin — version 10

Version: `06a4e5f8-d136-7102-8000-203d6667a846`. SHA-256: `cfe14312d6958bd24f264f7ba3f7155d67454cc9906af332c54175e001185ba3`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 10,871 lines, 1026 function/method definitions and 81 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 10854](agent.py#L10854).

Class structure: [_Race80SearchBudget](agent.py#L47), [Prompt](agent.py#L217), [Challenge](agent.py#L459), [Vocab](agent.py#L480), [RegexHintsBuilder](agent.py#L492), [JsonModel](agent.py#L518), [SubQuery](agent.py#L584), [VoucherOption](agent.py#L610), [QueryInfo](agent.py#L619), [SearchOption](agent.py#L627), [Product](agent.py#L694), [Weight](agent.py#L773), [MiscUtil](agent.py#L823), [ProxyUtil](agent.py#L930), [EngineUtil](agent.py#L1098), [SegTree](agent.py#L1507) (first 16 classes).

Observed service route literals: `/search/find_product` (line 106), `/search/view_product_information` (line 179), `/inference/chat/completions` (line 985).

Observed model literals: `deepseek/deepseek-v3.2` (line 17), `deepseek/deepseek-chat-v3.1` (line 18), `google/gemma-4-31b-it` (line 19), `deepseek-ai/DeepSeek-V3.2-TEE` (line 114), `deepseek-ai/DeepSeek-V3.1-TEE` (line 114), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 114), `google/gemma-4-31B-turbo-TEE` (line 115), `Qwen/Qwen3.5-397B-A17B-TEE` (line 933), `moonshotai/Kimi-K2.6-TEE` (line 933), `moonshotai/Kimi-K2.5-TEE` (line 933), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 933), `Qwen/Qwen3-32B-TEE` (line 933), `deepseek/deepseek-chat-v3-0324` (line 934), `openai/gpt-oss-120b` (line 934), `moonshotai/kimi-k2.5` (line 934), `qwen/qwen3-32b` (line 934).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 17](agent.py#L17); [deepseek/deepseek-chat-v3.1, line 18](agent.py#L18); [google/gemma-4-31b-it, line 19](agent.py#L19); [deepseek-ai/DeepSeek-V3.2-TEE, line 114](agent.py#L114); [deepseek-ai/DeepSeek-V3.1-TEE, line 114](agent.py#L114); [deepseek-ai/DeepSeek-V3-0324-TEE, line 114](agent.py#L114); [google/gemma-4-31B-turbo-TEE, line 115](agent.py#L115); [Qwen/Qwen3.5-397B-A17B-TEE, line 933](agent.py#L933).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1025](agent.py#L1025); [find_products, line 5539](agent.py#L5539); [iv84__body_49, line 1048](agent.py#L1048); [iv84__body_237, line 5562](agent.py#L5562); [iv84__body_356, line 8332](agent.py#L8332); [iv84__body_357, line 8359](agent.py#L8359); [iv84__body_48, line 992](agent.py#L992); [iv84__body_236, line 5506](agent.py#L5506).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [iv84__body_168, line 4079](agent.py#L4079); [add_tool_result, line 6064](agent.py#L6064); [iv84__body_315, line 7507](agent.py#L7507); [iv84__body_68, line 1486](agent.py#L1486); [iv84__body_126, line 2930](agent.py#L2930); [iv84__body_130, line 2997](agent.py#L2997); [iv84__body_200, line 4761](agent.py#L4761); [iv84__body_253, line 5936](agent.py#L5936).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 106](agent.py#L106); [/search/view_product_information, line 179](agent.py#L179).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_race80_max_price_probe_bands, line 86](agent.py#L86); [__alt_probe_deep__, line 2365](agent.py#L2365); [__probe_time_ok__, line 2471](agent.py#L2471); [__upgrade_by_probe__, line 3039](agent.py#L3039); [__verify_probe__, line 3217](agent.py#L3217); [__probe_price_edges__, line 3483](agent.py#L3483); [probe_price_edges, line 4822](agent.py#L4822); [__deep_probe_rows__, line 6939](agent.py#L6939).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
