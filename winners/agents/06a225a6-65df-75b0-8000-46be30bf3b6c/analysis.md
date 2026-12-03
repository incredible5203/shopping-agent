# DirtyHabibi — version 2

Version: `06a225a6-65df-75b0-8000-46be30bf3b6c`. SHA-256: `fe628edc186eeb0c25ebd43f34fd4d0296c810b855c9ddbe02bc911168338e61`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,732 lines, 315 function/method definitions and 45 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 5724](agent.py#L5724).

Class structure: [AtlasBenchProfile](agent.py#L35), [AtlasSearchEnvelope](agent.py#L48), [AtlasCatalogPool](agent.py#L73), [AtlasTraceJournal](agent.py#L100), [MeridianBenchConfig](agent.py#L118), [MeridianJsonSurface](agent.py#L127), [AtlasJsonCodec](agent.py#L182), [MeridianModelGateway](agent.py#L227), [MeridianToolGateway](agent.py#L248), [MeridianLaneRouter](agent.py#L260), [MeridianAgentKernel](agent.py#L286), [MeridianSessionState](agent.py#L340), [AtlasSessionVault](agent.py#L358), [AtlasClockSentinel](agent.py#L383), [MeridianDeadlineGuard](agent.py#L407), [MeridianInferGateway](agent.py#L441) (first 16 classes).

Observed service route literals: `/search/find_product` (line 777), `/inference/chat/completions` (line 989), `/search/view_product_information` (line 1799).

Observed model literals: `deepseek/deepseek-v3.2` (line 769), `google/gemma-4-31b-it` (line 769), `z-ai/glm-5.1` (line 769).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 769](agent.py#L769); [google/gemma-4-31b-it, line 769](agent.py#L769); [z-ai/glm-5.1, line 769](agent.py#L769).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 871](agent.py#L871); [bx_enforce_tool_call_spacing, line 1507](agent.py#L1507); [acquire_slot, line 965](agent.py#L965); [bx_invoke_tool_with_retry, line 1544](agent.py#L1544).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [bx_safe_heuristic_score, line 2642](agent.py#L2642); [bx_top_alternatives_for_narration, line 2754](agent.py#L2754); [bx_emit_single_comparison_step, line 4368](agent.py#L4368); [bx_emit_multi_comparison_step, line 4397](agent.py#L4397).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 777](agent.py#L777); [/search/view_product_information, line 1799](agent.py#L1799).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [probe_open, line 391](agent.py#L391); [probe_window_open, line 422](agent.py#L422); [__getattr__, line 894](agent.py#L894); [bx_iter_detail_attribute_values, line 1971](agent.py#L1971); [bx_score_detail_attribute_overlap, line 2008](agent.py#L2008); [bx_score_case_insensitive_attributes, line 2028](agent.py#L2028); [bx_clip_candidate_attributes, line 2223](agent.py#L2223); [bx_probe_voucher_price_edges, line 3192](agent.py#L3192).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
