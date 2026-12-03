# Destroyer — version 1

Version: `06abd4ae-ccb0-7c12-8000-e2827802cc51`. SHA-256: `0b6acea9898912da9d7a3b71123085ea799dde789c10e779a7bc3dce0fec68ca`.

Competition scope: suite 144: ORO Bench 2/3: six named task families (TF4 absent in public roster).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 1,631 lines, 108 function/method definitions and 4 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1618](agent.py#L1618).

Class structure: [Clock](agent.py#L288), [Brain](agent.py#L299), [Store](agent.py#L380), [Episode](agent.py#L506).

Observed service route literals: `/inference/chat/completions` (line 341), `/environment/call` (line 411).

Observed model literals: `z-ai/glm-5.2` (line 34), `moonshotai/kimi-k2.6` (line 34), `moonshotai/Kimi-K2.6-TEE` (line 35).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [HARD_DOLLARS = 0.06, line 41](agent.py#L41).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 34](agent.py#L34); [moonshotai/kimi-k2.6, line 34](agent.py#L34); [moonshotai/Kimi-K2.6-TEE, line 35](agent.py#L35).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
