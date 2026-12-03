# Oradon — version 3

Version: `06ac3b9b-8352-7d8c-8000-b2b5672c67e4`. SHA-256: `b0c95bb763eb9202c3656bcbee29b64b83b8ea77b950362fd6ab607032192338`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,649 lines, 236 function/method definitions and 10 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4638](agent.py#L4638).

Class structure: [StoreLink](agent.py#L467), [Stopwatch](agent.py#L509), [ModelPool](agent.py#L517), [_State](agent.py#L1104), [_Record](agent.py#L1434), [_Scout](agent.py#L1975), [_Evidence](agent.py#L2655), [_Decide](agent.py#L2930), [_Settle](agent.py#L3717), [Shopper](agent.py#L4203).

Observed service route literals: `/inference/chat/completions` (line 555), `/environment/call` (line 491).

Observed model literals: `z-ai/glm-5.2` (line 45), `moonshotai/kimi-k2.6` (line 46), `moonshotai/Kimi-K2.6-TEE` (line 46).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [EPISODE_SPEND_CAP = 0.12, line 68](agent.py#L68).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 45](agent.py#L45); [moonshotai/kimi-k2.6, line 46](agent.py#L46); [moonshotai/Kimi-K2.6-TEE, line 46](agent.py#L46).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [settle, line 4121](agent.py#L4121); [work, line 1706](agent.py#L1706); [agent_main, line 4647](agent.py#L4647).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [priority_question, line 1746](agent.py#L1746); [next_question, line 1802](agent.py#L1802).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
