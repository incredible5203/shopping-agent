# pesto — version 1

Version: `06a335c3-c412-72c8-8000-7c0570f08c1f`. SHA-256: `195853d68715fcf18a2e047b40f840d2d6563e7406ec619ca514740d89629768`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,967 lines, 537 function/method definitions and 56 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1900](agent.py#L1900).

Class structure: [IngressQueryProbe](agent.py#L22), [SessionTelemetry](agent.py#L27), [ModelProviderRegistry](agent.py#L64), [AgentWorkbenchConfig](agent.py#L111), [HttpTraceLedger](agent.py#L212), [SearchApiRateLimiter](agent.py#L275), [TracedHttpProxyClient](agent.py#L308), [RunSessionState](agent.py#L338), [AgentToolInvocationGateway](agent.py#L356), [NumericCoercion](agent.py#L380), [CatalogPayloadSanitizer](agent.py#L419), [CatalogSearchCoordinator](agent.py#L463), [ProductIdRegistry](agent.py#L499), [ProductDetailCache](agent.py#L605), [LexicalTokenMatcher](agent.py#L680), [ListingRelevanceScorer](agent.py#L798) (first 16 classes).

Observed service route literals: `/search/find_product` (line 4190), `/inference/chat/completions` (line 7921), `/search/view_product_information` (line 618).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 60), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 60), `google/gemma-4-31B-turbo-TEE` (line 60), `deepseek/deepseek-v3.2` (line 61), `google/gemma-4-31b-it` (line 61), `deepseek/deepseek-chat-v3.1` (line 61), `z-ai/glm-5.1` (line 4181).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 60](agent.py#L60); [deepseek-ai/DeepSeek-V3-0324-TEE, line 60](agent.py#L60); [google/gemma-4-31B-turbo-TEE, line 60](agent.py#L60); [deepseek/deepseek-v3.2, line 61](agent.py#L61); [google/gemma-4-31b-it, line 61](agent.py#L61); [deepseek/deepseek-chat-v3.1, line 61](agent.py#L61); [z-ai/glm-5.1, line 4181](agent.py#L4181).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 305](agent.py#L305); [invoke, line 364](agent.py#L364); [acquire, line 4298](agent.py#L4298); [invoke_sandbox_tool_with_gap_and_retry, line 4616](agent.py#L4616); [invoke, line 378](agent.py#L378); [invoke_sandbox_tool_with_gap_and_retry, line 4628](agent.py#L4628).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_choose_alternate_via_model, line 7928](agent.py#L7928); [_elect_outside_alternate, line 7942](agent.py#L7942); [enrich_listings, line 653](agent.py#L653); [top_alternatives, line 1197](agent.py#L1197); [_safe_composite_score_rounded, line 2160](agent.py#L2160); [_narrate_single_product_weighing, line 3463](agent.py#L3463); [attach_cached_details_to_listing_summaries, line 4777](agent.py#L4777); [safe_rounded_heuristic_score_or_none, line 5460](agent.py#L5460).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 4190](agent.py#L4190); [/search/view_product_information, line 618](agent.py#L618).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_alt_probe_recording_muted, line 7893](agent.py#L7893); [_alt_probe_reset, line 7896](agent.py#L7896); [probe_payload, line 31](agent.py#L31); [__getattr__, line 314](agent.py#L314); [iter_detail_attribute_values, line 730](agent.py#L730); [score_attribute_overlap, line 755](agent.py#L755); [score_case_insensitive_attributes, line 769](agent.py#L769); [attribute_overlap_score, line 794](agent.py#L794).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
