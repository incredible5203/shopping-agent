# Acceptme — version 1

Version: `06a226d8-8942-78a8-8000-27471948df57`. SHA-256: `92791abff72ecf950a11bbb5ab95d0153d024e3b9b6ec02b40be29d78f72dc29`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,523 lines, 262 function/method definitions and 18 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 5516](agent.py#L5516).

Class structure: [MeridianBenchConfig](agent.py#L261), [MeridianJsonSurface](agent.py#L270), [MeridianModelGateway](agent.py#L324), [MeridianToolGateway](agent.py#L345), [MeridianLaneRouter](agent.py#L357), [MeridianAgentKernel](agent.py#L383), [MeridianSessionState](agent.py#L441), [MeridianDeadlineGuard](agent.py#L458), [MeridianInferGateway](agent.py#L492), [MeridianPromptRegistry](agent.py#L539), [MeridianPipelineEngine](agent.py#L561), [MeridianVacantShopRecovery](agent.py#L640), [MeridianApiThrottle](agent.py#L719), [MeridianTracedHttp](agent.py#L763), [MeridianShopOutcome](agent.py#L870), [MeridianRunContext](agent.py#L878) (first 16 classes).

Observed service route literals: `/search/find_product` (line 661), `/inference/chat/completions` (line 818), `/search/view_product_information` (line 1539).

Observed model literals: `deepseek/deepseek-v3.2` (line 653), `google/gemma-4-31b-it` (line 653), `z-ai/glm-5.1` (line 653).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 653](agent.py#L653); [google/gemma-4-31b-it, line 653](agent.py#L653); [z-ai/glm-5.1, line 653](agent.py#L653).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 755](agent.py#L755); [bx_enforce_tool_call_spacing, line 1247](agent.py#L1247); [bx_invoke_tool_with_retry, line 1284](agent.py#L1284).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [bx_safe_heuristic_score, line 2379](agent.py#L2379); [bx_top_alternatives_for_narration, line 2491](agent.py#L2491); [bx_emit_single_comparison_step, line 4151](agent.py#L4151); [bx_emit_single_comparison_step, line 4155](agent.py#L4155); [bx_emit_multi_comparison_step, line 4196](agent.py#L4196); [bx_emit_multi_comparison_step, line 4184](agent.py#L4184).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 661](agent.py#L661); [/search/view_product_information, line 1539](agent.py#L1539).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [probe_window_open, line 473](agent.py#L473); [__getattr__, line 775](agent.py#L775); [bx_iter_detail_attribute_values, line 1711](agent.py#L1711); [bx_score_detail_attribute_overlap, line 1748](agent.py#L1748); [bx_score_case_insensitive_attributes, line 1768](agent.py#L1768); [bx_clip_candidate_attributes, line 1960](agent.py#L1960); [bx_probe_voucher_price_edges, line 2944](agent.py#L2944); [bx_probe_voucher_price_edges_base, line 2954](agent.py#L2954).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
