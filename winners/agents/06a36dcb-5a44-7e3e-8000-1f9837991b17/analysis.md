# shrike — version 1

Version: `06a36dcb-5a44-7e3e-8000-1f9837991b17`. SHA-256: `3e2945eacb0f31f20340f3e995d49db278ab7abb754dd7825f66c8d41d274b0c`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 15,195 lines, 838 function/method definitions and 60 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12742](agent.py#L12742).

Class structure: [PipelinePhaseTimer](agent.py#L90), [ShoppingBenchSettings](agent.py#L143), [SandboxToolRateGate](agent.py#L190), [PipelineSessionClock](agent.py#L250), [CatalogSearchRateLimiter](agent.py#L282), [LlmChatCompletionRequest](agent.py#L309), [CatalogSearchRateLimiterState](agent.py#L685), [HttpProxyCallJournal](agent.py#L716), [ListingFieldNormalizer](agent.py#L822), [ProductIdDeduplicator](agent.py#L887), [LlmModelFallbackRegistry](agent.py#L914), [ListingSelectionAuditKit](agent.py#L936), [SameShopHttpCallJournal](agent.py#L984), [SameShopTracedHttpClient](agent.py#L1004), [SameShopQueryTokenLexer](agent.py#L1094), [SameShopMultiProductBundle](agent.py#L1145) (first 16 classes).

Observed service route literals: `/search/find_product` (line 5079), `/inference/chat/completions` (line 319), `/search/view_product_information` (line 7894).

Observed model literals: `deepseek/deepseek-v3.2` (line 626), `google/gemma-4-31b-it` (line 626), `deepseek/deepseek-chat-v3.1` (line 626), `deepseek-ai/DeepSeek-V3.1-TEE` (line 4988), `google/gemma-4-31B-turbo-TEE` (line 4988), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 4988), `z-ai/glm-5.1` (line 5061), `deepseek-ai/DeepSeek-V3.2-TEE` (line 13143), `deepseek/deepseek-chat-v3-0324` (line 13143).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 626](agent.py#L626); [google/gemma-4-31b-it, line 626](agent.py#L626); [deepseek/deepseek-chat-v3.1, line 626](agent.py#L626); [deepseek-ai/DeepSeek-V3.1-TEE, line 4988](agent.py#L4988); [google/gemma-4-31B-turbo-TEE, line 4988](agent.py#L4988); [deepseek-ai/DeepSeek-V3-0324-TEE, line 4988](agent.py#L4988); [z-ai/glm-5.1, line 5061](agent.py#L5061); [deepseek-ai/DeepSeek-V3.2-TEE, line 13143](agent.py#L13143).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 304](agent.py#L304); [wait, line 205](agent.py#L205); [call_sandbox_tool, line 244](agent.py#L244); [acquire, line 5221](agent.py#L5221); [block_until_slot, line 13103](agent.py#L13103); [_sleep_for_tool_gap, line 13112](agent.py#L13112); [P__pl2_llm_cycle_models_until, line 13229](agent.py#L13229); [_run_tool_with_retries, line 13128](agent.py#L13128).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [module configuration, line 15042](agent.py#L15042); [pipeline_verbose_logging_enabled, line 59](agent.py#L59); [voucher_safe_score, line 8646](agent.py#L8646); [_jet_try_voucher_knapsack_rrf, line 12588](agent.py#L12588); [P__pl2_preview, line 12882](agent.py#L12882); [P__pl2_log_kv, line 12899](agent.py#L12899); [P__pl2_thread_proxy_audit_log, line 12969](agent.py#L12969); [P__pl2_append_proxy_audit_record, line 12976](agent.py#L12976).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 5079](agent.py#L5079); [/search/view_product_information, line 7894](agent.py#L7894).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [single_product_iterate_flat_attribute_pairs_from_detail, line 6104](agent.py#L6104); [single_product_score_attribute_text_overlap, line 6143](agent.py#L6143); [single_product_case_sensitive_attribute_score, line 6164](agent.py#L6164); [single_product_build_seller_vocabulary_hyde_probe_query, line 6962](agent.py#L6962); [single_product_single_product_may_run_probe_by_time, line 7021](agent.py#L7021); [single_product_run_fast_accept_verification_probes, line 7108](agent.py#L7108); [single_product_apply_structured_attribute_coverage_gate, line 7145](agent.py#L7145); [voucher_flatten_attribute_blob_into, line 8087](agent.py#L8087).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
