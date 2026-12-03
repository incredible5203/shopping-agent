# creating — version 2

Version: `06a27fdc-7ec1-78bd-8000-750e05d065a9`. SHA-256: `602850cc8f2ef724f475321373728b4759be4cb97bd669c5a294c2119bda9aa7`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,953 lines, 749 function/method definitions and 57 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11946](agent.py#L11946).

Class structure: [P_InferenceProfileMatrix](agent.py#L40), [P_DialogueRunState](agent.py#L134), [P_RequestsPerMinuteGate](agent.py#L154), [P_JournalingProxyHttpClient](agent.py#L187), [P_SameShopMultiSpecBundle](agent.py#L215), [P_DialogueRunContext](agent.py#L224), [P_SingleProductRecommendationFlow](agent.py#L231), [S_FackerMinerSettings](agent.py#L3635), [S_FackerRequestRateGovernor](agent.py#L3789), [S_FackerInstrumentedHttpClient](agent.py#L3825), [S_FackerTextToolkit](agent.py#L3886), [S_FackerRelevanceMetrics](agent.py#L3982), [S_FackerPriceMath](agent.py#L4097), [S_FackerListingNormalizer](agent.py#L4196), [S_FackerRuntimeAccess](agent.py#L4282), [S_FackerQueryRouterFacade](agent.py#L4313) (first 16 classes).

Observed service route literals: `/search/find_product` (line 76), `/search/view_product_information` (line 4492), `/inference/chat/completions` (line 1274).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 36), `google/gemma-4-31B-turbo-TEE` (line 36), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 36), `deepseek/deepseek-v3.2` (line 37), `google/gemma-4-31b-it` (line 37), `qwen/qwen3.5-397b-a17b` (line 37).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 36](agent.py#L36); [google/gemma-4-31B-turbo-TEE, line 36](agent.py#L36); [deepseek-ai/DeepSeek-V3-0324-TEE, line 36](agent.py#L36); [deepseek/deepseek-v3.2, line 37](agent.py#L37); [google/gemma-4-31b-it, line 37](agent.py#L37); [qwen/qwen3.5-397b-a17b, line 37](agent.py#L37).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [P_invoke_sandbox_tool_with_gap_and_retry, line 490](agent.py#L490); [S__facker_invoke_tool, line 3871](agent.py#L3871); [V_waitCatalogRateSlot, line 7731](agent.py#L7731); [V_enforceInterToolGap, line 8524](agent.py#L8524); [acquire, line 185](agent.py#L185); [facker_acquire, line 3821](agent.py#L3821); [acquire, line 8475](agent.py#L8475); [P_invoke_sandbox_tool_with_gap_and_retry, line 506](agent.py#L506).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [P_safe_rounded_heuristic_score_or_none, line 1011](agent.py#L1011); [P_top_alternate_listings_for_narration, line 1419](agent.py#L1419); [P_append_single_product_alternatives_step, line 3492](agent.py#L3492); [S__facker_top_alternatives_for_narration, line 4930](agent.py#L4930); [S__facker_narrate_weigh_single, line 6112](agent.py#L6112); [V_voucherSafeScore, line 9241](agent.py#L9241); [V_mTopAlternativesForNarration, line 9368](agent.py#L9368); [V_pipeWeighSingle, line 10589](agent.py#L10589).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 76](agent.py#L76); [/search/view_product_information, line 4492](agent.py#L4492).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [P_iterate_flat_attribute_pairs_from_detail, line 853](agent.py#L853); [P_score_attribute_text_overlap, line 876](agent.py#L876); [P_score_case_sensitive_attribute_overlap, line 890](agent.py#L890); [P_case_sensitive_attribute_score, line 913](agent.py#L913); [P_probe_sorted_price_edges_for_specs, line 2019](agent.py#L2019); [P_probe_price_edges_without_shop_filter, line 2022](agent.py#L2022); [P_probe_price_edges_within_shop, line 2040](agent.py#L2040); [P_build_seller_vocabulary_hyde_probe_query, line 2268](agent.py#L2268).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
