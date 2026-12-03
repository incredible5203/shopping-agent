# Sco — version 6

Version: `06a0ff68-10f6-7631-8000-a67f7901d3fb`. SHA-256: `a2ad8093eeb477b801a7841319543dd16a3f858dff9709aca32bc4198e4b9b33`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,306 lines, 236 function/method definitions and 22 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7302](agent.py#L7302).

Class structure: [RequestsPerMinuteGate](agent.py#L318), [JournalingProxyHttpClient](agent.py#L366), [DialogueRunState](agent.py#L421), [SameShopMultiSpecBundle](agent.py#L457), [DialogueRunContext](agent.py#L466), [OutboundHttpJournal](agent.py#L478), [DialogueSessionClock](agent.py#L612), [SearchParameterNormalizer](agent.py#L708), [CatalogProductIdHelpers](agent.py#L808), [InferenceModelRouter](agent.py#L847), [CatalogSearchService](agent.py#L875), [ListingRelevanceHeuristics](agent.py#L1379), [LlmJsonResponseParser](agent.py#L1701), [LlmBatchListingScorer](agent.py#L1775), [LlmBestListingElector](agent.py#L2000), [RecommendationNarrationBuilder](agent.py#L2281) (first 16 classes).

Observed service route literals: `/search/find_product` (line 187), `/search/view_product_information` (line 898), `/inference/chat/completions` (line 3710).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 92), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 94), `google/gemma-4-31B-turbo-TEE` (line 95), `deepseek/deepseek-v3.2` (line 103), `google/gemma-4-31b-it` (line 105), `deepseek/deepseek-chat-v3.1` (line 107).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 92](agent.py#L92); [deepseek-ai/DeepSeek-V3-0324-TEE, line 94](agent.py#L94); [google/gemma-4-31B-turbo-TEE, line 95](agent.py#L95); [deepseek/deepseek-v3.2, line 103](agent.py#L103); [google/gemma-4-31b-it, line 105](agent.py#L105); [deepseek/deepseek-chat-v3.1, line 107](agent.py#L107).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 355](agent.py#L355); [sleep_until_sandbox_tool_gap_elapsed, line 644](agent.py#L644); [invoke_sandbox_tool_with_exponential_backoff, line 676](agent.py#L676).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [safe_rounded_heuristic_score_or_none, line 1567](agent.py#L1567); [top_alternate_listings_for_narration, line 2517](agent.py#L2517); [append_single_product_alternatives_weighing_step, line 4142](agent.py#L4142); [append_multi_product_alternatives_weighing_step, line 4214](agent.py#L4214).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 187](agent.py#L187); [/search/view_product_information, line 898](agent.py#L898).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__getattr__, line 373](agent.py#L373); [iterate_flat_attribute_pairs_from_detail, line 1422](agent.py#L1422); [accumulate_attribute_tokens_from_blob, line 1431](agent.py#L1431); [score_attribute_text_overlap, line 1459](agent.py#L1459); [score_case_sensitive_attribute_overlap, line 1475](agent.py#L1475); [truncate_attributes_for_batch_score_payload, line 1828](agent.py#L1828); [probe_sorted_price_edges_for_specs, line 3295](agent.py#L3295); [probe_price_edges_without_shop_filter, line 3303](agent.py#L3303).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
