# pug — version 2

Version: `06a0b3f5-1436-7c10-8000-20533b0a0c9a`. SHA-256: `f23d9f6336a8f585b287bf0ce843a6d1bde3c11b59b074eacc88bd034dd88409`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,301 lines, 201 function/method definitions and 4 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 2924](agent.py#L2924).

Class structure: [ShoppingRuntimeProfile](agent.py#L193), [ShoppingPipelineClock](agent.py#L354), [SandboxHttpTransportBundle](agent.py#L1185), [DialogueSessionState](agent.py#L1547).

Observed service route literals: `/search/find_product` (line 1315), `/search/view_product_information` (line 2276), `/inference/chat/completions` (line 1241).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 231), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 232), `google/gemma-4-31B-turbo-TEE` (line 233).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 231](agent.py#L231); [deepseek-ai/DeepSeek-V3-0324-TEE, line 232](agent.py#L232); [google/gemma-4-31B-turbo-TEE, line 233](agent.py#L233).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_orion_infer_respect_min_gap, line 1311](agent.py#L1311); [_orion_wait_catalog_rate_slot, line 1411](agent.py#L1411); [execute_throttled_sandbox_tool, line 1360](agent.py#L1360); [execute_throttled_sandbox_tool, line 1387](agent.py#L1387).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_orion_chat_completion, line 1242](agent.py#L1242); [_orion_narrate, line 1748](agent.py#L1748); [_orion_emit_single_comparison_step, line 2544](agent.py#L2544); [_orion_safe_score, line 3314](agent.py#L3314); [_orion_try_voucher_knapsack_rrf, line 3712](agent.py#L3712); [_orion_enrich_rows_for_narration, line 3910](agent.py#L3910); [_orion_emit_multi_comparison_step, line 4712](agent.py#L4712).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1315](agent.py#L1315); [/search/view_product_information, line 2276](agent.py#L2276).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_orion_ingest_attr_values, line 887](agent.py#L887); [_orion_voucher_probe_sort_variants, line 3366](agent.py#L3366).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
