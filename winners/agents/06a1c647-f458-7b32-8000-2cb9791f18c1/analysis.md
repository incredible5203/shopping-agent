# WWAR — version 3

Version: `06a1c647-f458-7b32-8000-2cb9791f18c1`. SHA-256: `dc3edcdef5392e342d3c70579d7af3dcd802566101545f555c9e9449786f89f5`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,011 lines, 239 function/method definitions and 6 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 2422](agent.py#L2422).

Class structure: [CobaltConfig](agent.py#L112), [CobaltDifficultyPolicy](agent.py#L186), [CobaltClock](agent.py#L225), [CobaltTransport](agent.py#L1080), [CobaltDialog](agent.py#L1319), [_CobaltProductOrchestrator](agent.py#L3443).

Observed service route literals: `/search/find_product` (line 1137), `/search/view_product_information` (line 1862), `/inference/chat/completions` (line 1102).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 114), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 114), `google/gemma-4-31B-turbo-TEE` (line 114).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 114](agent.py#L114); [deepseek-ai/DeepSeek-V3-0324-TEE, line 114](agent.py#L114); [google/gemma-4-31B-turbo-TEE, line 114](agent.py#L114).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_cobalt_net_infer_respect_min_gap, line 1134](agent.py#L1134); [_cobalt_net_wait_catalog_rate_slot, line 1197](agent.py#L1197); [execute_throttled_sandbox_tool, line 1166](agent.py#L1166); [execute_throttled_sandbox_tool, line 1177](agent.py#L1177).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_cobalt_llm_chat_completion, line 1103](agent.py#L1103); [_cobalt_pipe_narrate, line 1521](agent.py#L1521); [_cobalt_pipe_emit_single_comparison_step, line 1986](agent.py#L1986); [_cobalt_score_safe_score, line 2643](agent.py#L2643); [_cobalt_voucher_try_voucher_knapsack_rrf, line 2865](agent.py#L2865); [_cobalt_pipe_enrich_rows_for_narration, line 2956](agent.py#L2956); [_cobalt_pipe_emit_multi_comparison_step, line 3680](agent.py#L3680).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1137](agent.py#L1137); [/search/view_product_information, line 1862](agent.py#L1862).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cobalt_score_detail_attr_values, line 590](agent.py#L590); [_cobalt_score_query_attr_tokens, line 627](agent.py#L627); [_cobalt_score_attribute_coverage_ratio, line 637](agent.py#L637); [_cobalt_score_borderline_attr_verify, line 705](agent.py#L705); [_cobalt_util_ingest_attr_values, line 842](agent.py#L842); [_cobalt_pipe_promote_attribute_tokens, line 1245](agent.py#L1245); [_cobalt_recall_run_paraphrase_probe, line 2217](agent.py#L2217); [_cobalt_recall_run_brand_model_probe, line 2245](agent.py#L2245).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
