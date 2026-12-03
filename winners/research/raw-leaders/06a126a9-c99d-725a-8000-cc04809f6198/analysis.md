# Til — version 2

Version: `06a126a9-c99d-725a-8000-cc04809f6198`. SHA-256: `3b65f6b53fee957000ef0236fd2b1c902cde5a470930d7176e8d7f7eb8d61ebc`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,304 lines, 200 function/method definitions and 29 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7287](agent.py#L7287).

Class structure: [_InferenceModelRegistry](agent.py#L84), [_CompiledQueryRegexes](agent.py#L170), [_AgentTuningConfig](agent.py#L239), [_LlmSystemPrompts](agent.py#L350), [_RateLimiter](agent.py#L432), [_TracedProxyClient](agent.py#L475), [_SameShopMatchResult](agent.py#L890), [_AgentRunContext](agent.py#L900), [_ProxyCallTraceRecorder](agent.py#L926), [_AgentToolSession](agent.py#L1026), [_ListingNormalizer](agent.py#L1079), [_ProductDetailCache](agent.py#L1187), [_LlmModelSelector](agent.py#L1273), [_HeuristicRelevanceScorer](agent.py#L1297), [_LlmJsonExtractor](agent.py#L1443), [_LlmCandidateJudge](agent.py#L1559) (first 16 classes).

Observed service route literals: `/search/find_product` (line 249), `/search/view_product_information` (line 1201), `/inference/chat/completions` (line 4056).

Observed model literals: `google/gemma-4-31B-turbo-TEE` (line 106), `deepseek-ai/DeepSeek-V3.1-TEE` (line 107), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 108), `google/gemma-4-31b-it` (line 124), `deepseek/deepseek-v3.2` (line 125), `deepseek/deepseek-chat-v3.1` (line 126).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [google/gemma-4-31B-turbo-TEE, line 106](agent.py#L106); [deepseek-ai/DeepSeek-V3.1-TEE, line 107](agent.py#L107); [deepseek-ai/DeepSeek-V3-0324-TEE, line 108](agent.py#L108); [google/gemma-4-31b-it, line 124](agent.py#L124); [deepseek/deepseek-v3.2, line 125](agent.py#L125); [deepseek/deepseek-chat-v3.1, line 126](agent.py#L126).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 464](agent.py#L464); [invoke_tool_with_backoff, line 1046](agent.py#L1046); [invoke_tool_with_backoff, line 1071](agent.py#L1071).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [safe_heuristic_score, line 2060](agent.py#L2060); [top_alternate_listings_for_narration, line 2222](agent.py#L2222); [append_single_pick_weighing_step, line 4366](agent.py#L4366); [append_multi_pick_weighing_step, line 4435](agent.py#L4435).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 249](agent.py#L249); [/search/view_product_information, line 1201](agent.py#L1201).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__getattr__, line 484](agent.py#L484); [iter_attribute_and_sku_pairs, line 1336](agent.py#L1336); [attribute_overlap_score, line 1361](agent.py#L1361); [product_case_attribute_score, line 1376](agent.py#L1376); [probe_min_max_prices_global, line 2678](agent.py#L2678); [probe_min_max_prices_for_specs, line 2685](agent.py#L2685); [probe_min_max_prices_in_shop, line 2713](agent.py#L2713).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
