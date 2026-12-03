# promising — version 1

Version: `069eba98-cacb-7936-8000-481b5437b2b8`. SHA-256: `b09fcd6269212fe92a64f3b85def2c4a182d45fab18ec93dff1ccb6ced7f2730`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,822 lines, 229 function/method definitions and 6 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 9815](agent.py#L9815).

Class structure: [_LoggingProxyClient](agent.py#L143), [_S_HttpThrottle](agent.py#L3631), [_S_ProductScorer](agent.py#L4012), [_S_JudgeAdapter](agent.py#L4342), [_S_TrajectoryBuilder](agent.py#L5546), [_S_BudgetSolver](agent.py#L6179).

Observed service route literals: `/search/find_product` (line 534), `/inference/chat/completions` (line 1891), `/search/view_product_information` (line 3771), `/inference/` (line 58).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 237), `openai/gpt-oss-120b-TEE` (line 240), `deepseek-ai/DeepSeek-V3.1-TEE` (line 241), `Qwen/Qwen3-235B-A22B-Instruct-2507-TEE` (line 3276).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 237](agent.py#L237); [openai/gpt-oss-120b-TEE, line 240](agent.py#L240); [deepseek-ai/DeepSeek-V3.1-TEE, line 241](agent.py#L241); [Qwen/Qwen3-235B-A22B-Instruct-2507-TEE, line 3276](agent.py#L3276).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_P__wait_for_oro_request_slot, line 473](agent.py#L473); [_P_safe_tool_call, line 487](agent.py#L487); [_S_safe_tool_call, line 3703](agent.py#L3703); [_V__wait_for_oro_request_slot, line 7248](agent.py#L7248); [_V_safe_tool_call, line 7260](agent.py#L7260); [acquire, line 3673](agent.py#L3673); [_P_safe_tool_call, line 505](agent.py#L505); [_S_safe_tool_call, line 3723](agent.py#L3723).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_P__safe_score, line 2180](agent.py#L2180); [_P__emit_weighing_step, line 2197](agent.py#L2197); [_S__safe_score, line 5606](agent.py#L5606); [_S__emit_weighing_step, line 5624](agent.py#L5624); [_V__safe_score, line 8917](agent.py#L8917); [_V__emit_weighing_step, line 8934](agent.py#L8934); [_P__emit_weighing_step_multi, line 2251](agent.py#L2251); [_S__emit_weighing_step_multi, line 5679](agent.py#L5679).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 534](agent.py#L534); [/search/view_product_information, line 3771](agent.py#L3771).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__getattr__, line 149](agent.py#L149); [probe_max_prices, line 6194](agent.py#L6194).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
