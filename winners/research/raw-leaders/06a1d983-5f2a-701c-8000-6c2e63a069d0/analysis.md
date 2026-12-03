# omg-v5 — version 1

Version: `06a1d983-5f2a-701c-8000-6c2e63a069d0`. SHA-256: `de477e94d8122542df02b7a7f7133d41ff57091826e2f4ec7726fc04b6d87a8d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,683 lines, 289 function/method definitions and 22 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Class structure: [RequestRateLimiter](agent.py#L430), [TracedProxyClient](agent.py#L484), [_CatalogTransformSuite](agent.py#L603), [_catalog_lane_dispatch_table](agent.py#L3589), [ShopMatchResult](agent.py#L4172), [AgentSessionContext](agent.py#L4182), [_sky_session_lane_bootstrap](agent.py#L4250), [SingleProductOrchestrator](agent.py#L5458), [_SeedBundle](agent.py#L59), [_Resolver](agent.py#L82), [_Engine](agent.py#L348), [_Numeric](agent.py#L604), [_Service](agent.py#L612), [_Price](agent.py#L622), [_Keywords](agent.py#L647), [_Voucher](agent.py#L678) (first 16 classes).

Observed service route literals: `/search/find_product` (line 170), `/search/view_product_information` (line 879), `/inference/chat/completions` (line 3611).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 25), `google/gemma-4-31b-it` (line 28), `deepseek/deepseek-chat-v3.1` (line 29), `deepseek-ai/DeepSeek-V3.2-TEE` (line 36), `google/gemma-4-31B-turbo-TEE` (line 39).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 25](agent.py#L25); [google/gemma-4-31b-it, line 28](agent.py#L28); [deepseek/deepseek-chat-v3.1, line 29](agent.py#L29); [deepseek-ai/DeepSeek-V3.2-TEE, line 36](agent.py#L36); [google/gemma-4-31B-turbo-TEE, line 39](agent.py#L39).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_sleep_backoff, line 579](agent.py#L579); [_try_acquire_once, line 469](agent.py#L469); [_respect_gap, line 571](agent.py#L571).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_safe_composite_match_score, line 1869](agent.py#L1869); [_top_alternative_products_for_narration, line 2020](agent.py#L2020); [_session_score_single_spec_shop, line 4353](agent.py#L4353); [_session_score_multi_spec_shop, line 4423](agent.py#L4423).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 170](agent.py#L170); [/search/view_product_information, line 879](agent.py#L879).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attribute_token_match_score, line 1237](agent.py#L1237); [_case_insensitive_attribute_score, line 1241](agent.py#L1241); [_probe_price_band_edges, line 2345](agent.py#L2345); [_probe_price_edges_for_spec, line 2352](agent.py#L2352); [_probe_price_edges_in_shop, line 2380](agent.py#L2380); [_catalog_kind_orphan_probe, line 3455](agent.py#L3455); [_attr_coverage, line 3781](agent.py#L3781); [_product_search_probe_queries, line 3875](agent.py#L3875).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
