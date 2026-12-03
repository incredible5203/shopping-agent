# Good — version 2

Version: `06a1174a-7018-7487-8000-4735b9aef874`. SHA-256: `5b949a277232a1304242cb534c032fe7db81ba123b427fc9f70b5fd0a77df058`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,812 lines, 210 function/method definitions and 16 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6805](agent.py#L6805).

Class structure: [TrajectoryProbeSnapshot](agent.py#L32), [SessionTelemetryLattice](agent.py#L40), [TraceEventLedger](agent.py#L284), [_RateLimiter](agent.py#L380), [_TracedProxy](agent.py#L425), [StructuredJsonExtractor](agent.py#L976), [_ShopResult](agent.py#L3289), [_PipeCtx](agent.py#L3299), [ParsedRunEnvelope](agent.py#L3308), [PipelineRouteRegistry](agent.py#L3318), [TrajectorySessionDirector](agent.py#L3350), [WeighingLeaderView](agent.py#L3476), [CandidateWeighingFacade](agent.py#L3528), [ProductStageLedger](agent.py#L4669), [_SingleProductOrchestrator](agent.py#L4684), [_AbortPipeline](agent.py#L4687).

Observed service route literals: `/search/find_product` (line 187), `/search/view_product_information` (line 726), `/inference/chat/completions` (line 3138).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 93), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 95), `google/gemma-4-31B-turbo-TEE` (line 96), `deepseek/deepseek-v3.2` (line 104), `google/gemma-4-31b-it` (line 106), `deepseek/deepseek-chat-v3.1` (line 108).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 93](agent.py#L93); [deepseek-ai/DeepSeek-V3-0324-TEE, line 95](agent.py#L95); [google/gemma-4-31B-turbo-TEE, line 96](agent.py#L96); [deepseek/deepseek-v3.2, line 104](agent.py#L104); [google/gemma-4-31b-it, line 106](agent.py#L106); [deepseek/deepseek-chat-v3.1, line 108](agent.py#L108).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_call_api, line 493](agent.py#L493); [acquire, line 413](agent.py#L413); [_call_api, line 509](agent.py#L509).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_safe_score, line 1489](agent.py#L1489); [_m_top_alternatives_for_narration, line 1610](agent.py#L1610); [_rank_alternatives, line 3546](agent.py#L3546).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 187](agent.py#L187); [/search/view_product_information, line 726](agent.py#L726).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_score, line 937](agent.py#L937); [_case_attr_score, line 952](agent.py#L952); [_probe_edges_base, line 1933](agent.py#L1933); [_probe_edges, line 1960](agent.py#L1960); [_probe_edges_shop, line 1967](agent.py#L1967); [_attr_coverage, line 3184](agent.py#L3184); [_product_probe_time_ok, line 3217](agent.py#L3217); [_product_verification_probe, line 4543](agent.py#L4543).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
