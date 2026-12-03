# second-agent — version 1

Version: `06a16d22-c535-713b-8000-28843a8cb8ed`. SHA-256: `74408efba3078d5643b58b9067adbb3afd5bc621488ca05a48adb7ad54fa0da6`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,197 lines, 228 function/method definitions and 5 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 5280](agent.py#L5280).

Class structure: [CobaltConfig](agent.py#L193), [CobaltDifficultyPolicy](agent.py#L460), [CobaltClock](agent.py#L700), [CobaltTransport](agent.py#L2786), [CobaltDialog](agent.py#L3249).

Observed service route literals: `/search/find_product` (line 2914), `/search/view_product_information` (line 4137), `/inference/chat/completions` (line 2840).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 296), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 297), `google/gemma-4-31B-turbo-TEE` (line 298).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 296](agent.py#L296); [deepseek-ai/DeepSeek-V3-0324-TEE, line 297](agent.py#L297); [google/gemma-4-31B-turbo-TEE, line 298](agent.py#L298).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_cobalt_net_infer_respect_min_gap, line 2910](agent.py#L2910); [_cobalt_net_wait_catalog_rate_slot, line 3010](agent.py#L3010); [execute_throttled_sandbox_tool, line 2959](agent.py#L2959); [execute_throttled_sandbox_tool, line 2986](agent.py#L2986).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_cobalt_llm_chat_completion, line 2841](agent.py#L2841); [_cobalt_pipe_narrate, line 3575](agent.py#L3575); [_cobalt_pipe_emit_single_comparison_step, line 4391](agent.py#L4391); [_cobalt_score_safe_score, line 5690](agent.py#L5690); [_cobalt_voucher_try_voucher_knapsack_rrf, line 6101](agent.py#L6101); [_cobalt_pipe_enrich_rows_for_narration, line 6299](agent.py#L6299); [_cobalt_pipe_emit_multi_comparison_step, line 7541](agent.py#L7541).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 2914](agent.py#L2914); [/search/view_product_information, line 4137](agent.py#L4137).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cobalt_score_detail_attr_values, line 1804](agent.py#L1804); [_cobalt_score_query_attr_tokens, line 1861](agent.py#L1861); [_cobalt_score_attribute_coverage_ratio, line 1877](agent.py#L1877); [_cobalt_score_borderline_attr_verify, line 2016](agent.py#L2016); [_cobalt_util_ingest_attr_values, line 2354](agent.py#L2354); [_cobalt_pipe_promote_attribute_tokens, line 3124](agent.py#L3124); [_cobalt_recall_run_paraphrase_probe, line 4812](agent.py#L4812); [_cobalt_recall_run_brand_model_probe, line 4859](agent.py#L4859).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
