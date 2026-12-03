# peacock — version 1

Version: `06a37e54-47ca-78fa-8000-001a2c853334`. SHA-256: `afd929cccb7d37dbc876138f2194b2885f448dba4c309667fac9cb3929a980f7`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 18,991 lines, 685 function/method definitions and 43 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 18972](agent.py#L18972).

Class structure: [p_Config](agent.py#L141), [p_Prompts](agent.py#L202), [p__TokenBucketRpmCallGate](agent.py#L491), [p__HttpJournalingProxyDelegate](agent.py#L612), [p__ShopBundleResolutionRecord](agent.py#L5258), [p__DialogueOrchestrationContext](agent.py#L5268), [s_BibiModelCatalog](agent.py#L8717), [s_PrismModelLattice](agent.py#L8752), [s_PrismInferenceProfileSnapshot](agent.py#L8782), [s_PrismChatRelay](agent.py#L8795), [s_LotusIngressProbe](agent.py#L8826), [s_LotusTelemetryLattice](agent.py#L8831), [s_HelixLexiconRegistry](agent.py#L8875), [s_HelixRuntimeManifest](agent.py#L8892), [s_HelixConstantBridge](agent.py#L8944), [s_PrismAuditTape](agent.py#L9017) (first 16 classes).

Observed service route literals: `/search/find_product` (line 11713), `/search/view_product_information` (line 12894), `/inference/chat/completions` (line 14254).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 36), `deepseek-ai/deepseek-v3.2-TEE` (line 38), `google/gemma-4-31B-turbo-TEE` (line 39), `deepseek/deepseek-v3.2` (line 47), `google/gemma-4-31b-it` (line 49), `deepseek/deepseek-chat-v3.1` (line 51), `openai/gpt-oss-120b` (line 8729), `deepseek-ai/DeepSeek-V3.1-TEE` (line 8730), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 8731), `z-ai/glm-5.1` (line 11649).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 36](agent.py#L36); [deepseek-ai/deepseek-v3.2-TEE, line 38](agent.py#L38); [google/gemma-4-31B-turbo-TEE, line 39](agent.py#L39); [deepseek/deepseek-v3.2, line 47](agent.py#L47); [google/gemma-4-31b-it, line 49](agent.py#L49); [deepseek/deepseek-chat-v3.1, line 51](agent.py#L51); [openai/gpt-oss-120b, line 8729](agent.py#L8729); [deepseek-ai/DeepSeek-V3.1-TEE, line 8730](agent.py#L8730).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [invoke_sandbox_tool_with_gap_and_retry, line 12758](agent.py#L12758); [p__enforce_inter_tool_invocation_gap, line 821](agent.py#L821); [_throttle, line 8811](agent.py#L8811); [acquire, line 9129](agent.py#L9129); [_call_api, line 9527](agent.py#L9527); [acquire, line 12088](agent.py#L12088); [acquire, line 598](agent.py#L598); [invoke_sandbox_tool_with_gap_and_retry, line 12783](agent.py#L12783).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [p__resolve_active_inference_provider, line 66](agent.py#L66); [p__lookup_inference_model_identifier, line 76](agent.py#L76); [p__journal_buffer_reset_for_session, line 297](agent.py#L297); [p__journal_buffer_get_events, line 310](agent.py#L310); [p__journal_extract_token_usage_block, line 323](agent.py#L323); [p__journal_extract_result_product_ids, line 383](agent.py#L383); [p__journal_build_event_shell_record, line 408](agent.py#L408); [p__journal_attach_request_shape_metadata, line 423](agent.py#L423).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 11713](agent.py#L11713); [/search/view_product_information, line 12894](agent.py#L12894).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [p__flatten_attribute_blob_into_accumulator, line 1576](agent.py#L1576); [p__compute_attribute_overlap_score, line 1642](agent.py#L1642); [p__compute_case_sensitive_attribute_score, line 1660](agent.py#L1660); [p__construct_bounded_attribute_blob, line 2013](agent.py#L2013); [p__probe_price_edges_for_spec, line 3511](agent.py#L3511); [p__probe_price_edges_for_spec_base, line 3522](agent.py#L3522); [p__probe_price_edges_for_spec_within_shop, line 3554](agent.py#L3554); [p__compose_seller_vocabulary_hyde_probe_query, line 5072](agent.py#L5072).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
