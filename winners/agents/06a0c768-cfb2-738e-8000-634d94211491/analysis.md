# fancy — version 11

Version: `06a0c768-cfb2-738e-8000-634d94211491`. SHA-256: `29e0b38f00dd39875b3030884bfc49c589fea9f2d08a621338540336c6663e98`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,524 lines, 192 function/method definitions and 6 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6522](agent.py#L6522).

Class structure: [RateLimiter](agent.py#L400), [TracedHttpProxy](agent.py#L433), [ShopResolutionResult](agent.py#L467), [PipelineContext](agent.py#L476), [SingleProductOrchestrator](agent.py#L483), [AbortPipeline](agent.py#L486).

Observed service route literals: `/search/find_product` (line 101), `/search/view_product_information` (line 1133), `/inference/chat/completions` (line 3394).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 33), `google/gemma-4-31B-turbo-TEE` (line 36).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 33](agent.py#L33); [google/gemma-4-31B-turbo-TEE, line 36](agent.py#L36).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [execute_registered_tool_call, line 1008](agent.py#L1008); [acquire, line 431](agent.py#L431); [execute_registered_tool_call, line 1024](agent.py#L1024).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [safe_heuristic_score, line 1786](agent.py#L1786); [top_alternatives_for_narration, line 1902](agent.py#L1902); [pipeline_weigh_single_product, line 3691](agent.py#L3691); [pipeline_weigh_multi_product, line 3761](agent.py#L3761).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 101](agent.py#L101); [/search/view_product_information, line 1133](agent.py#L1133).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [iterate_detail_attribute_pairs, line 1250](agent.py#L1250); [attribute_relevance_score, line 1273](agent.py#L1273); [case_sensitive_attribute_score, line 1287](agent.py#L1287); [probe_price_edges, line 2203](agent.py#L2203); [probe_price_edges_base, line 2209](agent.py#L2209); [probe_price_edges_in_shop, line 2236](agent.py#L2236); [attribute_constraint_coverage, line 3432](agent.py#L3432); [product_probe_within_time_budget, line 3463](agent.py#L3463).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
