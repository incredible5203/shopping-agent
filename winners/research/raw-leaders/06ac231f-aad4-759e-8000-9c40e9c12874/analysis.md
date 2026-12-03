# Capstone — version 1

Version: `06ac231f-aad4-759e-8000-9c40e9c12874`. SHA-256: `3121a80e0147da4fa67f57f79b429d44360e36630e15c416c0dce2213df5755e`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 2,061 lines, 114 function/method definitions and 3 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 2048](agent.py#L2048).

Class structure: [Reader](agent.py#L258), [Counter](agent.py#L352), [Errand](agent.py#L455).

Observed service route literals: `/environment/call` (line 390), `/inference/chat/completions` (line 284).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 25), `z-ai/glm-5.2` (line 26), `moonshotai/kimi-k2.6` (line 26).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [SPEND_CAP_USD = 0.05, line 28](agent.py#L28).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 25](agent.py#L25); [z-ai/glm-5.2, line 26](agent.py#L26); [moonshotai/kimi-k2.6, line 26](agent.py#L26).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
