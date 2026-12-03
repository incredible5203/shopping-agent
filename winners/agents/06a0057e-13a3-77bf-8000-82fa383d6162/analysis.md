# sandwitch — version 3

Version: `06a0057e-13a3-77bf-8000-82fa383d6162`. SHA-256: `1932a9339f47d1b20170eddb4d909aee01eba3c6a76105eb634f50e051d40181`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,884 lines, 166 function/method definitions and 14 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4780](agent.py#L4780).

Class structure: [_LoggingProxyClient](agent.py#L161), [_StreamIngressEnvelope](agent.py#L320), [_ParseLaneAudit](agent.py#L331), [SessionPulse](agent.py#L339), [NarrativeBudgetProbe](agent.py#L368), [BenchRuntimeGauge](agent.py#L386), [_TaskLaneBook](agent.py#L407), [ApiThrottle](agent.py#L2018), [ToolCallDispatcher](agent.py#L2063), [CatalogIngressGateway](agent.py#L2115), [RegexHintAssembler](agent.py#L3660), [ParserPayloadFabric](agent.py#L3760), [VoucherEconomicsFrozen](agent.py#L3975), [DialogueInk](agent.py#L4742).

Observed service route literals: `/inference/chat/completions` (line 506), `/search/find_product` (line 2169), `/inference/` (line 55), `/search/view_product_information` (line 2250).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 420), `google/gemma-4-31B-turbo-TEE` (line 423).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [PROBE_SOFT_DEADLINE = 220.0, line 273](agent.py#L273); [FINALISE_SOFT_DEADLINE = 250.0, line 274](agent.py#L274); [VOUCHER_SOFT_DEADLINE = 280.0, line 275](agent.py#L275); [NARRATE_SOFT_DEADLINE = 260.0, line 276](agent.py#L276).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 420](agent.py#L420); [google/gemma-4-31B-turbo-TEE, line 423](agent.py#L423).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [wait, line 2060](agent.py#L2060); [dispatch, line 2076](agent.py#L2076); [dispatch, line 2098](agent.py#L2098).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_enrich_picks_for_narration, line 4047](agent.py#L4047); [_safe_heuristic_round, line 4182](agent.py#L4182); [_emit_weighing_step_product, line 4211](agent.py#L4211); [_verify_shop_cart_budget, line 4573](agent.py#L4573); [_emit_weighing_step_multi, line 4281](agent.py#L4281); [_handle_voucher_task, line 4658](agent.py#L4658).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 2169](agent.py#L2169); [/search/view_product_information, line 2250](agent.py#L2250).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_product_probe_step, line 906](agent.py#L906); [_attribute_coverage_ratio, line 3569](agent.py#L3569); [__getattr__, line 167](agent.py#L167).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
