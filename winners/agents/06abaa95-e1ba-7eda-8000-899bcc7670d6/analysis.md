# J.BELLINGHAM — version 1

Version: `06abaa95-e1ba-7eda-8000-899bcc7670d6`. SHA-256: `1a1c381a9f9d09b76eacefa0bdc910f2137043e3e13e28b9e90292bb9e6a1353`.

Competition scope: suite 144: ORO Bench 2/3: six named task families (TF4 absent in public roster); suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 2 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 2,561 lines, 145 function/method definitions and 4 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 2550](agent.py#L2550).

Class structure: [Session](agent.py#L688), [Clock](agent.py#L728), [Models](agent.py#L736), [Episode](agent.py#L866).

Observed service route literals: `/inference/chat/completions` (line 768), `/environment/call` (line 710).

Observed model literals: `z-ai/glm-5.2` (line 18), `moonshotai/kimi-k2.6` (line 19), `moonshotai/Kimi-K2.6-TEE` (line 19).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [TIME_LIMIT_SECONDS = 270, line 29](agent.py#L29).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 18](agent.py#L18); [moonshotai/kimi-k2.6, line 19](agent.py#L19); [moonshotai/Kimi-K2.6-TEE, line 19](agent.py#L19).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 2559](agent.py#L2559).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
