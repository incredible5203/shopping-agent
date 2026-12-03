# Hello World — version 3

Version: `06ade49f-f2a9-7fb4-8000-f8ef46b3d0ac`. SHA-256: `84fc5c8f99ce34176a00d132aa7dad0b1e753ea25ef1efe4cde239069f019e83`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,692 lines, 563 function/method definitions and 6 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11678](agent.py#L11678).

Class structure: [ArgCheck](agent.py#L861), [Wire](agent.py#L1013), [Records](agent.py#L1271), [Needs](agent.py#L1523), [CartBook](agent.py#L1955), [Errand](agent.py#L2166).

Observed service route literals: `/inference/` (line 1051), `/environment/call` (line 1231), `/inference/chat/completions` (line 1126).

Observed model literals: `anthropic/claude-haiku-5.5` (line 11), `openai/gpt-6-luna` (line 11), `anthropic/claude-sonnet-5.5` (line 12).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [VIEW_CHARS = 16000, line 24](agent.py#L24).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [DEADLINE = 265.0, line 19](agent.py#L19); [SOFT_SPEND = 0.03, line 27](agent.py#L27); [SPEND_CAP = 0.045, line 28](agent.py#L28).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 11](agent.py#L11); [openai/gpt-6-luna, line 11](agent.py#L11); [anthropic/claude-sonnet-5.5, line 12](agent.py#L12).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [lead_value, line 647](agent.py#L647); [ref_parse, line 798](agent.py#L798); [ref_span, line 825](agent.py#L825); [drop_named, line 1704](agent.py#L1704); [pinned, line 1760](agent.py#L1760); [hear, line 1812](agent.py#L1812); [hear, line 1864](agent.py#L1864); [prop_line, line 2494](agent.py#L2494).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [product_question, line 3894](agent.py#L3894); [value_probe, line 7526](agent.py#L7526).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
