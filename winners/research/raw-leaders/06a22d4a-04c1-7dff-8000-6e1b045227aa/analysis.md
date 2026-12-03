# Mutual — version 1

Version: `06a22d4a-04c1-7dff-8000-6e1b045227aa`. SHA-256: `3b4dd4284086b297c013cdd0715e0eb7a37d983c708d484ce866daff0fc6d542`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,072 lines, 254 function/method definitions and 43 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6057](agent.py#L6057).

Class structure: [BenchRuntimeSettings](agent.py#L106), [LooseJsonDecoder](agent.py#L115), [ChatMessageBuilder](agent.py#L175), [SandboxToolInvoker](agent.py#L196), [TaskLaneRouter](agent.py#L208), [ShoppingAgentKernel](agent.py#L234), [RuntimeSessionState](agent.py#L305), [SessionDeadlineGuard](agent.py#L322), [InferenceHttpGateway](agent.py#L362), [ParsePromptCatalog](agent.py#L423), [ShoppingAgentPipeline](agent.py#L448), [VacantShopAnchorRecovery](agent.py#L564), [CatalogRateLimiter](agent.py#L644), [TracedProxyHttpClient](agent.py#L688), [SameShopResolutionOutcome](agent.py#L775), [AgentDialogueSession](agent.py#L783) (first 16 classes).

Observed service route literals: `/search/find_product` (line 586), `/inference/chat/completions` (line 743), `/search/view_product_information` (line 1749).

Observed model literals: `deepseek/deepseek-v3.2` (line 578), `google/gemma-4-31b-it` (line 578), `z-ai/glm-5.1` (line 578).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 578](agent.py#L578); [google/gemma-4-31b-it, line 578](agent.py#L578); [z-ai/glm-5.1, line 578](agent.py#L578).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire_rate_limit_slot, line 680](agent.py#L680); [enforce_tool_call_spacing, line 1196](agent.py#L1196); [invoke_sandbox_tool_with_retry, line 1250](agent.py#L1250).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [safe_heuristic_score, line 2146](agent.py#L2146); [top_alternatives_for_narration, line 2765](agent.py#L2765); [emit_single_listing_comparison_step, line 5012](agent.py#L5012); [emit_multi_listing_comparison_step, line 5042](agent.py#L5042).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 586](agent.py#L586); [/search/view_product_information, line 1749](agent.py#L1749).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [product_probe_window_is_open, line 343](agent.py#L343); [__getattr__, line 700](agent.py#L700); [iter_detail_attribute_values, line 1993](agent.py#L1993); [score_detail_attribute_overlap, line 2032](agent.py#L2032); [score_case_insensitive_attributes, line 2053](agent.py#L2053); [clip_candidate_attributes, line 2196](agent.py#L2196); [probe_voucher_price_edges_per_spec, line 3419](agent.py#L3419); [probe_voucher_price_edges_base, line 3430](agent.py#L3430).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
