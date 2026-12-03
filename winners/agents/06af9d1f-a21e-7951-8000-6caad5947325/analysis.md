# Gannet — version 1

Version: `06af9d1f-a21e-7951-8000-6caad5947325`. SHA-256: `6f0b396620b2d9f8e6dddef531691ad2a1c198f286d2eab699bb6c6bf9767caa`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,052 lines, 402 function/method definitions and 33 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 9035](agent.py#L9035).

Class structure: [Trace](agent.py#L1157), [Item](agent.py#L1307), [E1](agent.py#L1331), [E2](agent.py#L2202), [E3](agent.py#L2370), [E4](agent.py#L2777), [E5](agent.py#L2994), [E6](agent.py#L3040), [E7](agent.py#L3089), [E8](agent.py#L3757), [E9](agent.py#L4214), [G3A](agent.py#L4384), [G3B](agent.py#L4810), [G4A](agent.py#L5170), [G4B](agent.py#L5301), [G5A](agent.py#L5887) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 1662), `/environment/call` (line 1719).

Observed model literals: `anthropic/claude-haiku-5.5` (line 9), `anthropic/claude-sonnet-5.5` (line 10), `openai/gpt-6-luna` (line 11).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [ROW_CLIP = 450, line 38](agent.py#L38); [TEXT_CLIP = 3000, line 39](agent.py#L39); [OBS_CAP = 15000, line 40](agent.py#L40); [HISTORY_CAP = 150000, line 41](agent.py#L41); [PAGE_ATTR_CLIP = 700, line 42](agent.py#L42); [PAGE_REST_CLIP = 300, line 43](agent.py#L43).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [SOFT = 0.05, line 15](agent.py#L15); [HARD = 0.072, line 16](agent.py#L16); [BRIEF_DEADLINE = 120, line 18](agent.py#L18); [EPISODE_LEN = 300, line 24](agent.py#L24); [INTERVIEW_DEADLINE = 165, line 27](agent.py#L27); [LATE_Q_DEADLINE = 190, line 28](agent.py#L28); [HUNT_DEADLINE = 200, line 30](agent.py#L30); [QUESTION_DEADLINE = 210, line 32](agent.py#L32).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 9](agent.py#L9); [anthropic/claude-sonnet-5.5, line 10](agent.py#L10); [openai/gpt-6-luna, line 11](agent.py#L11).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [env, line 1715](agent.py#L1715); [read_brief, line 1843](agent.py#L1843); [think, line 1639](agent.py#L1639); [turn_loop, line 4303](agent.py#L4303).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 5. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 9038](agent.py#L9038); [interview, line 7925](agent.py#L7925); [rl_plain, line 8269](agent.py#L8269); [ch_lead, line 9022](agent.py#L9022).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_list, line 624](agent.py#L624); [attr_block, line 1131](agent.py#L1131); [interview, line 7916](agent.py#L7916); [late_question, line 7962](agent.py#L7962).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
