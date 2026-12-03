# Saturn — version 5

Version: `069ff634-0daf-7b15-8000-3aa6174af635`. SHA-256: `090938ebb594e6e84b3f564273d9f4eb8ae81f410680b2b50635fe003b0b4e0d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 2,566 lines, 122 function/method definitions and 9 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 2564](agent.py#L2564).

Class structure: [_MirrorHttpClient](agent.py#L95), [Capsule](agent.py#L129), [IOHub](agent.py#L188), [QueryLane](agent.py#L267), [ScoreLane](agent.py#L336), [TextLane](agent.py#L544), [LedgerLane](agent.py#L988), [ConjointLane](agent.py#L1311), [Maestro](agent.py#L1606).

Observed service route literals: `/search/find_product` (line 71), `/search/view_product_information` (line 324), `/inference/chat/completions` (line 592).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 161), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 162), `google/gemma-4-31B-turbo-TEE` (line 163).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 161](agent.py#L161); [deepseek-ai/DeepSeek-V3-0324-TEE, line 162](agent.py#L162); [google/gemma-4-31B-turbo-TEE, line 163](agent.py#L163).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_spin_until_rpm_ok, line 228](agent.py#L228); [call_tool_throttled, line 242](agent.py#L242); [call_tool_throttled, line 255](agent.py#L255); [_chat_completion_with_rotation, line 615](agent.py#L615).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [enrich_picks_for_narration, line 1225](agent.py#L1225); [verify_shop_cart_budget, line 1603](agent.py#L1603); [_safe_heuristic_score, line 1744](agent.py#L1744); [_emit_weighing_step, line 1755](agent.py#L1755); [_build_weighing_per_spec, line 1734](agent.py#L1734); [_emit_weighing_step_multi, line 1777](agent.py#L1777).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 71](agent.py#L71); [/search/view_product_information, line 324](agent.py#L324).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__getattr__, line 105](agent.py#L105); [attribute_coverage_ratio, line 481](agent.py#L481).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
