# Golden — version 6

Version: `06a29092-cca1-7151-8000-1bcfa2bbc760`. SHA-256: `1b22fbc4cd342fbdcb83b822393ab41b917bdd1abceeeea10e3b53b4f6003333`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,555 lines, 810 function/method definitions and 51 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11548](agent.py#L11548).

Class structure: [P__ModelRegistry](agent.py#L28), [P__AclTrace](agent.py#L110), [P__RateLimiter](agent.py#L203), [P__TracedProxy](agent.py#L251), [P__LlmPayloadBuilder](agent.py#L291), [P__ToolApiGateway](agent.py#L320), [P__DataNormalizer](agent.py#L361), [P__ShopResult](agent.py#L2311), [P__PipeCtx](agent.py#L2320), [S_BibiModelCatalog](agent.py#L3589), [S_PrismModelLattice](agent.py#L3624), [S_PrismInferenceProfileSnapshot](agent.py#L3656), [S_PrismChatRelay](agent.py#L3669), [S_LotusIngressProbe](agent.py#L3699), [S_LotusTelemetryLattice](agent.py#L3704), [S_HelixLexiconRegistry](agent.py#L3748) (first 16 classes).

Observed service route literals: `/search/find_product` (line 54), `/inference/chat/completions` (line 287), `/search/view_product_information` (line 570).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 24), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 24), `google/gemma-4-31B-turbo-TEE` (line 24), `deepseek/deepseek-v3.2` (line 25), `google/gemma-4-31b-it` (line 25), `deepseek/deepseek-chat-v3.1` (line 25), `openai/gpt-oss-120b` (line 3601), `deepseek-ai/DeepSeek-V3.2-TEE` (line 7901).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 24](agent.py#L24); [deepseek-ai/DeepSeek-V3-0324-TEE, line 24](agent.py#L24); [google/gemma-4-31B-turbo-TEE, line 24](agent.py#L24); [deepseek/deepseek-v3.2, line 25](agent.py#L25); [google/gemma-4-31b-it, line 25](agent.py#L25); [deepseek/deepseek-chat-v3.1, line 25](agent.py#L25); [openai/gpt-oss-120b, line 3601](agent.py#L3601); [deepseek-ai/DeepSeek-V3.2-TEE, line 7901](agent.py#L7901).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [V_execute_registered_tool_call, line 8323](agent.py#L8323); [acquire, line 248](agent.py#L248); [_enforce_spacing, line 328](agent.py#L328); [_throttle, line 3685](agent.py#L3685); [acquire, line 4022](agent.py#L4022); [_call_api, line 4544](agent.py#L4544); [acquire, line 8013](agent.py#L8013); [V_execute_registered_tool_call, line 8336](agent.py#L8336).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [P__safe_score, line 1110](agent.py#L1110); [P__m_top_alternatives_for_narration, line 1222](agent.py#L1222); [P__pipe_weigh_single, line 2427](agent.py#L2427); [V__safe_inference_post, line 8898](agent.py#L8898); [V_safe_heuristic_score, line 9037](agent.py#L9037); [V_top_alternatives_for_narration, line 9114](agent.py#L9114); [V_pipeline_weigh_single_product, line 10372](agent.py#L10372); [P__pipe_weigh_multi, line 2449](agent.py#L2449).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 54](agent.py#L54); [/search/view_product_information, line 570](agent.py#L570).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [P__attr_score, line 701](agent.py#L701); [P__case_attr_score, line 715](agent.py#L715); [P__candidate_clip_attributes, line 850](agent.py#L850); [P__probe_edges, line 1514](agent.py#L1514); [P__probe_edges_base, line 1517](agent.py#L1517); [P__probe_edges_shop, line 1535](agent.py#L1535); [P__attr_coverage, line 2250](agent.py#L2250); [P__product_probe_time_ok, line 2279](agent.py#L2279).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
