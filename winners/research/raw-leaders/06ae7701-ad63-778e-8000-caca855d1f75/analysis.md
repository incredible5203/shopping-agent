# Cooler Man — version 7

Version: `06ae7701-ad63-778e-8000-caca855d1f75`. SHA-256: `7096e1814bff978bd6d6572fc0b1c697b0974a818c422b0938f469dc285cff9c`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 13,682 lines, 643 function/method definitions and 6 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 13668](agent.py#L13668).

Class structure: [ArgCheck](agent.py#L1223), [Wire](agent.py#L1375), [Records](agent.py#L1633), [Needs](agent.py#L1885), [CartBook](agent.py#L2357), [Errand](agent.py#L2574).

Observed service route literals: `/inference/` (line 1413), `/environment/call` (line 1593), `/inference/chat/completions` (line 1488).

Observed model literals: `anthropic/claude-haiku-5.5` (line 18), `openai/gpt-6-luna` (line 18), `anthropic/claude-sonnet-5.5` (line 19).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [VIEW_CHARS = 16000, line 32](agent.py#L32).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [DEADLINE = 265.0, line 26](agent.py#L26); [SOFT_SPEND = 0.03, line 35](agent.py#L35); [SPEND_CAP = 0.045, line 36](agent.py#L36).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 18](agent.py#L18); [openai/gpt-6-luna, line 18](agent.py#L18); [anthropic/claude-sonnet-5.5, line 19](agent.py#L19).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [lead_value, line 683](agent.py#L683); [rule_partners, line 776](agent.py#L776); [ref_parse, line 886](agent.py#L886); [ref_span, line 914](agent.py#L914); [drop_named, line 2102](agent.py#L2102); [pinned, line 2158](agent.py#L2158); [hear, line 2210](agent.py#L2210); [hear, line 2218](agent.py#L2218).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [msg_probe, line 2879](agent.py#L2879); [product_question, line 5358](agent.py#L5358); [value_probe, line 9381](agent.py#L9381); [samples, line 3845](agent.py#L3845).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
