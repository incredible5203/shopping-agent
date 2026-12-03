# Makn1 — version 1

Version: `06a15259-8816-7e59-8000-f274f3b98857`. SHA-256: `bb8490b9e78370bd0c501b73f78174e9facc7843da8123beb088ca378ecfba99`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,812 lines, 288 function/method definitions and 25 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7811](agent.py#L7811).

Class structure: [MAKNTrajectoryProbeSnapshot](agent.py#L29), [MAKNSessionTelemetryLattice](agent.py#L37), [MAKNWorkbenchConfig](agent.py#L148), [MAKNLlmCallKind](agent.py#L314), [MAKNModelVarianceOrchestrator](agent.py#L321), [MAKNLlmChatInvoker](agent.py#L469), [MAKNParsedSpecStabiliser](agent.py#L569), [MAKNReciprocalRankFusion](agent.py#L626), [MAKNVariantQueryEngine](agent.py#L649), [MAKNConstraintSynonymMatcher](agent.py#L735), [MAKNLlmRouting](agent.py#L787), [MAKNRateLimiter](agent.py#L926), [MAKNTracedProxy](agent.py#L963), [MAKNCatalogSanitizerGateway](agent.py#L1124), [MAKNCatalogAccessCoordinator](agent.py#L1150), [MAKNShopResult](agent.py#L4493) (first 16 classes).

Observed service route literals: `/search/find_product` (line 152), `/inference/chat/completions` (line 493), `/search/view_product_information` (line 1302).

Observed model literals: `deepseek/deepseek-v3.2` (line 85), `google/gemma-4-31b-it` (line 87), `deepseek/deepseek-chat-v3.1` (line 89).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 85](agent.py#L85); [google/gemma-4-31b-it, line 87](agent.py#L87); [deepseek/deepseek-chat-v3.1, line 89](agent.py#L89).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [makn_enforce_inter_tool_gap, line 1022](agent.py#L1022); [makn_acquire, line 957](agent.py#L957); [makn_execute_tool_with_exponential_backoff, line 1042](agent.py#L1042).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [makn_safe_score, line 2461](agent.py#L2461); [makn_m_top_alternatives_for_narration, line 2623](agent.py#L2623); [makn_pipe_weigh_single, line 4754](agent.py#L4754); [makn_pipe_weigh_multi, line 4824](agent.py#L4824).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 152](agent.py#L152); [/search/view_product_information, line 1302](agent.py#L1302).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [makn_flatten_attribute_blob_into, line 1437](agent.py#L1437); [makn_attr_score, line 1462](agent.py#L1462); [makn_case_attr_score, line 1477](agent.py#L1477); [makn_bounded_attribute_blob, line 1681](agent.py#L1681); [makn_product_verification_probe, line 2077](agent.py#L2077); [makn_probe_edges, line 2986](agent.py#L2986); [makn_probe_edges_base, line 2993](agent.py#L2993); [makn_probe_edges_shop, line 3021](agent.py#L3021).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
