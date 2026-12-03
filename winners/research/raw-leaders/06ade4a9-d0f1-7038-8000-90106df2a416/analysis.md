# LORA — version 1

Version: `06ade4a9-d0f1-7038-8000-90106df2a416`. SHA-256: `99ff26b0eee2e63e333ea2633c9cb29e0b1078138dab040d431c060b3a88e81d`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,377 lines, 415 function/method definitions and 18 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6366](agent.py#L6366).

Class structure: [_ArgCheck](agent.py#L340), [Pace](agent.py#L1059), [Shelf](agent.py#L1127), [Basket](agent.py#L1477), [Checkout](agent.py#L1705), [Pointers](agent.py#L1920), [Walk](agent.py#L2500), [Ledger](agent.py#L2927), [Talk](agent.py#L3584), [Wire](agent.py#L3856), [Desk](agent.py#L4112), [Lens](agent.py#L4752), [Rules](agent.py#L4996), [Voice](agent.py#L5449), [Close](agent.py#L5606), [_Batch](agent.py#L5860) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 3973), `/environment/call` (line 4055).

Observed model literals: `anthropic/claude-haiku-5.5` (line 49), `openai/gpt-6-luna` (line 50), `anthropic/claude-sonnet-5.5` (line 51).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [OBS_CHARS = 16000, line 58](agent.py#L58).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [SPEND_CAP = 0.03, line 89](agent.py#L89); [SPEND_PER_ITEM = 0.35, line 90](agent.py#L90).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 49](agent.py#L49); [openai/gpt-6-luna, line 50](agent.py#L50); [anthropic/claude-sonnet-5.5, line 51](agent.py#L51).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [open_question, line 3622](agent.py#L3622); [next_question, line 3637](agent.py#L3637); [core_question, line 3717](agent.py#L3717); [plan_questions, line 3752](agent.py#L3752); [send_question, line 3814](agent.py#L3814); [world_fault, line 4075](agent.py#L4075); [count_probe, line 4383](agent.py#L4383).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
