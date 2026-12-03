# Rodri — version 1

Version: `06aca80e-f711-7a94-8000-35f1d3ab035e`. SHA-256: `f863341c5ff3360fb8d5ceac4829518d61d5378370e919e612bae2edb860ff10`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 3,565 lines, 201 function/method definitions and 4 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 3552](agent.py#L3552).

Class structure: [Reader](agent.py#L288), [Counter](agent.py#L372), [Inspector](agent.py#L498), [Errand](agent.py#L592).

Observed service route literals: `/environment/call` (line 410), `/inference/chat/completions` (line 306).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 16), `z-ai/glm-5.2` (line 17), `moonshotai/kimi-k2.6` (line 17).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [FACTS_CHARS = 900, line 476](agent.py#L476).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [SPEND_CAP_USD = 0.05, line 19](agent.py#L19); [INSPECT_SPEND_USD = 0.1, line 474](agent.py#L474).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 16](agent.py#L16); [z-ai/glm-5.2, line 17](agent.py#L17); [moonshotai/kimi-k2.6, line 17](agent.py#L17).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [next_question, line 928](agent.py#L928); [use_question_left, line 938](agent.py#L938); [use_question, line 942](agent.py#L942).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
