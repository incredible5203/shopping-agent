# carbj — version 1

Version: `06a2345a-521e-7da4-8000-d81ea02cdeb8`. SHA-256: `b5d7144a176e90329e3757806432dd4d824b70c2be7b2020cacf2c3cc12b3fd1`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,891 lines, 434 function/method definitions and 82 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6632](agent.py#L6632).

Class structure: [AgentSessionLog](agent.py#L169), [TrytrytryModelCatalog](agent.py#L301), [TrytrytryInferenceMatrix](agent.py#L355), [CrestIngressProbe](agent.py#L384), [CrestTelemetryLattice](agent.py#L392), [InferenceProviderModelCatalog](agent.py#L444), [RequestsPerMinuteGate](agent.py#L553), [ApertureHttpGatekeeper](agent.py#L593), [ApertureCatalogRelay](agent.py#L613), [ApertureToolChannel](agent.py#L623), [JournalingProxyHttpClient](agent.py#L672), [QueryTextLexicon](agent.py#L745), [ListingRelevanceRubric](agent.py#L839), [PriceAndVoucherMath](agent.py#L954), [ApertureLexiconBridge](agent.py#L1054), [ApertureScoringComposite](agent.py#L1078) (first 16 classes).

Observed service route literals: `/search/find_product` (line 493), `/inference/chat/completions` (line 6675), `/search/view_product_information` (line 2442).

Observed model literals: `deepseek/deepseek-v3.2` (line 313), `deepseek/deepseek-chat-v3.1` (line 314), `google/gemma-4-31b-it` (line 315), `deepseek-ai/GarnetDeepSeek-V3.1-TEE` (line 316), `deepseek-ai/GarnetDeepSeek-V3-0324-TEE` (line 317), `google/gemma-4-31B-turbo-TEE` (line 318), `deepseek-ai/DeepSeek-V3.1-TEE` (line 4862), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 4863).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 313](agent.py#L313); [deepseek/deepseek-chat-v3.1, line 314](agent.py#L314); [google/gemma-4-31b-it, line 315](agent.py#L315); [deepseek-ai/GarnetDeepSeek-V3.1-TEE, line 316](agent.py#L316); [deepseek-ai/GarnetDeepSeek-V3-0324-TEE, line 317](agent.py#L317); [google/gemma-4-31B-turbo-TEE, line 318](agent.py#L318); [deepseek-ai/DeepSeek-V3.1-TEE, line 4862](agent.py#L4862); [deepseek-ai/DeepSeek-V3-0324-TEE, line 4863](agent.py#L4863).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 584](agent.py#L584); [_invoke_core, line 642](agent.py#L642); [wait_catalog_rate_slot, line 6188](agent.py#L6188); [_infer_respect_min_gap, line 6208](agent.py#L6208); [invoke_sandbox_tool, line 6229](agent.py#L6229); [_invoke_core, line 669](agent.py#L669); [invoke_sandbox_tool, line 6251](agent.py#L6251).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [score_listing_safe_heuristic, line 944](agent.py#L944); [top_alternates_for_narration, line 2583](agent.py#L2583); [append_single_product_weighing_step, line 4297](agent.py#L4297); [oai_chat_call, line 5294](agent.py#L5294); [llm_step_narrative, line 5430](agent.py#L5430); [score_safe, line 5628](agent.py#L5628); [hydrate_rows_for_narr, line 5694](agent.py#L5694); [classify, line 6804](agent.py#L6804).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 493](agent.py#L493); [/search/view_product_information, line 2442](agent.py#L2442).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [probe_payload, line 398](agent.py#L398); [__getattr__, line 679](agent.py#L679); [score_attribute_overlap, line 868](agent.py#L868); [score_case_insensitive_attributes, line 883](agent.py#L883); [stage_verification_probe, line 1559](agent.py#L1559); [probe_price_band_edges, line 2719](agent.py#L2719); [apply_attribute_coverage_gate, line 2739](agent.py#L2739); [single_product_probe_time_ok, line 2826](agent.py#L2826).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
