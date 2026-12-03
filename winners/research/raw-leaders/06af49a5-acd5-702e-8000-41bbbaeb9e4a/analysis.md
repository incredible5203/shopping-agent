# RANDOM — version 2

Version: `06af49a5-acd5-702e-8000-41bbbaeb9e4a`. SHA-256: `6f8d30e944bdec995b1d85b2d6dc59a89c2c3535361fe7dad2247170dfd9acd9`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 13,467 lines, 765 function/method definitions and 7 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 13455](agent.py#L13455).

Class structure: [ArgCheck](agent.py#L833), [SendFault](agent.py#L965), [Wire](agent.py#L1081), [Records](agent.py#L1316), [Needs](agent.py#L1543), [CartBook](agent.py#L1978), [Errand](agent.py#L2298).

Observed service route literals: `/inference/` (line 1111), `/environment/call` (line 1276), `/inference/chat/completions` (line 1179).

Observed model literals: `anthropic/claude-haiku-5.5` (line 7), `openai/gpt-6-luna` (line 7), `anthropic/claude-sonnet-5.5` (line 8).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [VIEW_CHARS = 20000, line 20](agent.py#L20).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [DEADLINE = 265.0, line 15](agent.py#L15); [SOFT_SPEND = 0.03, line 23](agent.py#L23); [SPEND_CAP = 0.045, line 24](agent.py#L24); [HARD_SPEND = 0.1, line 25](agent.py#L25).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 7](agent.py#L7); [openai/gpt-6-luna, line 7](agent.py#L7); [anthropic/claude-sonnet-5.5, line 8](agent.py#L8).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [learn_id_keys, line 283](agent.py#L283); [lead_value, line 599](agent.py#L599); [ref_negation, line 729](agent.py#L729); [ref_parse, line 753](agent.py#L753); [ref_span, line 772](agent.py#L772); [drop_named, line 1748](agent.py#L1748); [pinned, line 1797](agent.py#L1797); [hear, line 1840](agent.py#L1840).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [product_question, line 3935](agent.py#L3935); [list_question, line 5331](agent.py#L5331); [value_probe, line 7444](agent.py#L7444); [world_gaps, line 13119](agent.py#L13119); [world_check, line 13135](agent.py#L13135); [read_world, line 13176](agent.py#L13176).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
