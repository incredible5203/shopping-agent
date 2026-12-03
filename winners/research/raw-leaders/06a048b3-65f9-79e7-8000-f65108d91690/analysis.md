# Adrien — version 2

Version: `06a048b3-65f9-79e7-8000-f65108d91690`. SHA-256: `c77be7de1226886e4302ef49498050dfb4457fc0658517833da9164875fee0d1`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,618 lines, 329 function/method definitions and 17 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4593](agent.py#L4593).

Class structure: [_Debuger](agent.py#L194), [RunningConfig](agent.py#L229), [TycheKnobs](agent.py#L587), [TycheRuntime](agent.py#L970), [TycheCatalog](agent.py#L1055), [TycheJudge](agent.py#L1140), [TycheLLM](agent.py#L1408), [TycheVoucher](agent.py#L2158), [TycheShop](agent.py#L2725), [TomsunShop](agent.py#L3196), [CommercePipeline](agent.py#L5038), [_PoolNarrower](agent.py#L5407), [_CoverageIndexer](agent.py#L5803), [_QueueBuilder](agent.py#L6041), [_SpecMetrics](agent.py#L6096), [_SpecBucketFetcher](agent.py#L6565) (first 16 classes).

Observed service route literals: `/search/find_product` (line 4773), `/inference/chat/completions` (line 4966), `/search/view_product_information` (line 5057).

Observed model literals: `deepseek/deepseek-v3.2` (line 618), `deepseek/deepseek-chat-v3.1` (line 619), `deepseek/deepseek-chat-v3-0324` (line 620), `google/gemma-4-31b-it` (line 621).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 618](agent.py#L618); [deepseek/deepseek-chat-v3.1, line 619](agent.py#L619); [deepseek/deepseek-chat-v3-0324, line 620](agent.py#L620); [google/gemma-4-31b-it, line 621](agent.py#L621).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [wait_catalog_rate_slot, line 4766](agent.py#L4766); [infer_respect_min_gap, line 4780](agent.py#L4780); [wait_for_api_window, line 1018](agent.py#L1018); [dispatch_tool_with_backoff, line 1027](agent.py#L1027); [invoke_sandbox_tool, line 4892](agent.py#L4892); [invoke_sandbox_tool, line 4922](agent.py#L4922); [dispatch_tool_with_backoff, line 1042](agent.py#L1042); [_chat_completion_with_rotation, line 1524](agent.py#L1524).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [chat_completion, line 4967](agent.py#L4967); [narrate, line 5470](agent.py#L5470); [enrich_rows_for_narration, line 5534](agent.py#L5534); [safe_score, line 5579](agent.py#L5579); [verify_shop_cart_budget, line 3190](agent.py#L3190); [_safe_heuristic_score, line 3402](agent.py#L3402); [_emit_weighing_step, line 3425](agent.py#L3425); [emit_multi_comparison_step, line 5591](agent.py#L5591).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 4773](agent.py#L4773); [/search/view_product_information, line 5057](agent.py#L5057).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [ingest_attr_values, line 453](agent.py#L453); [__getattr__, line 198](agent.py#L198); [attribute_coverage_ratio, line 1308](agent.py#L1308); [_run_adaptive_probe, line 3699](agent.py#L3699).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
