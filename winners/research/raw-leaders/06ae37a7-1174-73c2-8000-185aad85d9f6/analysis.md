# Lord-Voldemort — version 1

Version: `06ae37a7-1174-73c2-8000-185aad85d9f6`. SHA-256: `c41c695f6a2d3b8df04c9ab8d38da76757b9fe1d89ebc6c066d04c774179c421`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,926 lines, 312 function/method definitions and 6 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7900](agent.py#L7900).

Class structure: [Clock](agent.py#L33), [Brain](agent.py#L57), [Reader](agent.py#L1228), [Item](agent.py#L1423), [Shop](agent.py#L1504), [Loop](agent.py#L7760).

Observed service route literals: `/inference/chat/completions` (line 79), `/environment/call` (line 1636).

Observed model literals: `anthropic/claude-haiku-5.5` (line 9), `anthropic/claude-sonnet-5.5` (line 11), `deepseek/deepseek-v4-flash` (line 8), `qwen/qwen3.8-flash` (line 8), `deepseek/deepseek-v4.1-flash` (line 8), `google/gemini-3.5-flash-lite` (line 12).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [STRONG_SPEND = 0.03, line 13](agent.py#L13); [TASK_HARD = 0.048, line 15](agent.py#L15).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 9](agent.py#L9); [anthropic/claude-sonnet-5.5, line 11](agent.py#L11); [deepseek/deepseek-v4-flash, line 8](agent.py#L8); [qwen/qwen3.8-flash, line 8](agent.py#L8); [deepseek/deepseek-v4.1-flash, line 8](agent.py#L8); [google/gemini-3.5-flash-lite, line 12](agent.py#L12).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 7903](agent.py#L7903); [tell, line 5783](agent.py#L5783); [run, line 6446](agent.py#L6446); [safe_finish, line 7718](agent.py#L7718); [safe_finish, line 7757](agent.py#L7757); [agent_main, line 7916](agent.py#L7916); [agent_main, line 7921](agent.py#L7921); [run_multi, line 6919](agent.py#L6919).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. A missing status field can be interpreted optimistically (high)

Review method: automated_static_triage.

Evidence: [in_stock default=True in money_line, line 3036](agent.py#L3036); [in_stock default=True in affordable, line 3044](agent.py#L3044).

Status reads at the cited sites default to true when a key is absent. A renamed schema field or incomplete result can therefore be interpreted as availability, validation or approval. This is a syntactic observation: confirm which status actually gates a final action.

Development response: Require an explicit positive result for stock, approval and final validation; otherwise keep the state unknown and recover through a schema-valid evidence call.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [samples, line 4286](agent.py#L4286); [ask_questions, line 4435](agent.py#L4435).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
