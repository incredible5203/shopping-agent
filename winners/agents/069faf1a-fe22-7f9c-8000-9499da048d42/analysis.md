# Kan — version 2

Version: `069faf1a-fe22-7f9c-8000-9499da048d42`. SHA-256: `1899c0c887133e89818fbb072c713dd62de9a2fb08b6d17e9589ae0343d2530c`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 2,480 lines, 141 function/method definitions and 3 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 2429](agent.py#L2429).

Class structure: [_ShimmedProxyWithAudit](agent.py#L117), [_ApiPacingController](agent.py#L189), [_SpecDepthRanker](agent.py#L1107).

Observed service route literals: `/search/find_product` (line 354), `/search/view_product_information` (line 415), `/inference/chat/completions` (line 320).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 246), `deepseek-ai/DeepSeek-V3.1-TEE` (line 247), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 248), `google/gemma-4-31B-turbo-TEE` (line 249).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [PROBE_SOFT_DEADLINE = 220.0, line 169](agent.py#L169); [FINALISE_SOFT_DEADLINE = 250.0, line 170](agent.py#L170); [VOUCHER_SOFT_DEADLINE = 280.0, line 171](agent.py#L171); [NARRATE_SOFT_DEADLINE = 260.0, line 172](agent.py#L172).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 246](agent.py#L246); [deepseek-ai/DeepSeek-V3.1-TEE, line 247](agent.py#L247); [deepseek-ai/DeepSeek-V3-0324-TEE, line 248](agent.py#L248); [google/gemma-4-31B-turbo-TEE, line 249](agent.py#L249).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [block_until_slot, line 216](agent.py#L216); [run_tool, line 223](agent.py#L223); [_llm_cycle_models_until, line 336](agent.py#L336); [run_tool, line 236](agent.py#L236).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_safe_heuristic_score, line 1456](agent.py#L1456); [_emit_weighing_step, line 1469](agent.py#L1469); [_enrich_picks_for_narration, line 1710](agent.py#L1710); [_verify_shop_cart_budget, line 2191](agent.py#L2191); [_emit_weighing_step_multi, line 1492](agent.py#L1492); [_handle_voucher_task, line 2258](agent.py#L2258).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 354](agent.py#L354); [/search/view_product_information, line 415](agent.py#L415).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_voucher_probe_sort_variants, line 1034](agent.py#L1034); [_attribute_coverage_ratio, line 1364](agent.py#L1364); [__getattr__, line 124](agent.py#L124).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
