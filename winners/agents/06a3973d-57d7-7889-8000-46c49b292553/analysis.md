# tower — version 1

Version: `06a3973d-57d7-7889-8000-46c49b292553`. SHA-256: `802e6aac58b57e089527b5a3c885a69c8ae3bc63b06ba3f9b7090a57446b4783`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,074 lines, 939 function/method definitions and 93 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11062](agent.py#L11062).

Class structure: [p_DialogueRunState](agent.py#L147), [p_RequestsPerMinuteGate](agent.py#L165), [p_JournalingProxyHttpClient](agent.py#L215), [p_DialogueRunContext](agent.py#L260), [p_SingleProductRecommendationFlow](agent.py#L266), [_oroS_BestScaffoldVault](agent.py#L2160), [_oroS_BestLatticeProbe](agent.py#L2220), [_oroS_BestEchoRegistry](agent.py#L2253), [_oroS_BestPhaseStencil](agent.py#L2279), [_oroS_KokoOpenRouterModelResolver](agent.py#L2325), [_oroS__koko_AgentBenchSettings](agent.py#L2348), [_oroS_BestRateWindowKit](agent.py#L2458), [_oroS_BestProxyAuditLedger](agent.py#L2488), [_oroS_BestNormKit](agent.py#L2556), [_oroS_BestProductIdentityKit](agent.py#L2611), [_oroS_BestModelChainRegistry](agent.py#L2646) (first 16 classes).

Observed service route literals: `/search/find_product` (line 89), `/search/view_product_information` (line 728), `/inference/chat/completions` (line 1327).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 18), `google/gemma-4-31B-turbo-TEE` (line 18), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 18), `deepseek/deepseek-v3.2` (line 19), `google/gemma-4-31b-it` (line 19), `deepseek/deepseek-chat-v3.1` (line 19), `z-ai/glm-5.1` (line 80), `deepseek-ai/DeepSeek-V3.2-TEE` (line 7356), `Qwen/Qwen3.5-397B-A17B-TEE` (line 7356), `deepseek/deepseek-chat-v3-0324` (line 7357).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 18](agent.py#L18); [google/gemma-4-31B-turbo-TEE, line 18](agent.py#L18); [deepseek-ai/DeepSeek-V3-0324-TEE, line 18](agent.py#L18); [deepseek/deepseek-v3.2, line 19](agent.py#L19); [google/gemma-4-31b-it, line 19](agent.py#L19); [deepseek/deepseek-chat-v3.1, line 19](agent.py#L19); [z-ai/glm-5.1, line 80](agent.py#L80); [deepseek-ai/DeepSeek-V3.2-TEE, line 7356](agent.py#L7356).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [V_V_invoke_sandbox_tool_with_gap_and_retry, line 7795](agent.py#L7795); [_attempt_claim, line 201](agent.py#L201); [_enforce_inter_call_gap, line 554](agent.py#L554); [koko_acquire, line 2770](agent.py#L2770); [_koko_sleep_catalog_inter_call_gap, line 5330](agent.py#L5330); [acquire, line 7501](agent.py#L7501); [V_V_llm_score_listing_batch, line 8743](agent.py#L8743); [V_V_llm_elect_best_listing_from_pool, line 8791](agent.py#L8791).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [p_top_alternate_listings_for_narration, line 1467](agent.py#L1467); [p_pick_alt_via_model, line 1486](agent.py#L1486); [p_append_single_product_alternatives_step, line 2000](agent.py#L2000); [_select_contrast_via_model, line 6836](agent.py#L6836); [_select_contrast_via_model, line 6847](agent.py#L6847); [V_V_attach_cached_details_to_listing_summaries, line 7942](agent.py#L7942); [V_V_fetch_out_of_log_alternate, line 8019](agent.py#L8019); [V_V_fetch_out_of_log_alternate_single, line 8110](agent.py#L8110).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 89](agent.py#L89); [/search/view_product_information, line 728](agent.py#L728).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Randomized exploration needs reproducible traces (medium)

Review method: automated_static_triage.

Evidence: [_oroS__koko_gate4_outside_pool_alt, line 3142](agent.py#L3142).

Calls to Python's random module can change sampling, tie selection or retry behavior between identical tasks. These sites may be harmless jitter; if they choose products or questions, a weak sample can produce a different store interpretation and make failures difficult to reproduce.

Development response: Log decisions and seeds in local experiments, distinguish retry jitter from search randomness, and evaluate several seeds for genuinely stochastic exploration.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [p_build_inference_profile_matrix, line 22](agent.py#L22); [p_iterate_flat_attribute_pairs_from_detail, line 898](agent.py#L898); [p_score_attribute_text_overlap, line 938](agent.py#L938); [p_case_sensitive_attribute_score, line 952](agent.py#L952); [p_build_seller_vocabulary_hyde_probe_query, line 1689](agent.py#L1689); [p_single_product_may_run_probe_by_time, line 1731](agent.py#L1731); [p_run_fast_accept_verification_probes, line 1807](agent.py#L1807); [p_apply_structured_attribute_coverage_gate, line 1863](agent.py#L1863).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
