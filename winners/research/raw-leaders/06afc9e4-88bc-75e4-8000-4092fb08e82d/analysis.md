# Kiyota — version 3

Version: `06afc9e4-88bc-75e4-8000-4092fb08e82d`. SHA-256: `5bfecaa676447f500cf3fcea3b3fb2039e1f282a8c2b574965fd823f04a8b13e`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,176 lines, 861 function/method definitions and 3 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 9167](agent.py#L9167).

Class structure: [_Stamped](agent.py#L1390), [Item](agent.py#L1448), [Cairn](agent.py#L1475).

Observed service route literals: `/inference/chat/completions` (line 1725), `/environment/call` (line 1761).

Observed model literals: `anthropic/claude-haiku-5.5` (line 8), `anthropic/claude-sonnet-5.5` (line 9), `openai/gpt-6-luna` (line 10).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [SHOW_CHARS = 450, line 22](agent.py#L22); [PAGE_ATTR_CHARS = 700, line 36](agent.py#L36); [PAGE_REST_CHARS = 300, line 37](agent.py#L37); [HUNT_VALUE_CHARS = 30, line 56](agent.py#L56); [TITLE_CHARS = 200, line 69](agent.py#L69); [TEXT_CHARS = 3000, line 70](agent.py#L70); [STALL_CHARS = 260, line 1062](agent.py#L1062).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [SPEND_SOFT = 0.055, line 13](agent.py#L13); [SPEND_HARD = 0.078, line 14](agent.py#L14).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 8](agent.py#L8); [anthropic/claude-sonnet-5.5, line 9](agent.py#L9); [openai/gpt-6-luna, line 10](agent.py#L10).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_k0607_missed, line 9039](agent.py#L9039); [_k0602_attempts, line 1682](agent.py#L1682); [_k0602_space_calls, line 1751](agent.py#L1751); [_k0602_retry_empty, line 1882](agent.py#L1882).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 5. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 9170](agent.py#L9170).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 6. Randomized exploration needs reproducible traces (medium)

Review method: automated_static_triage.

Evidence: [_k0602_backoff, line 1693](agent.py#L1693).

Calls to Python's random module can change sampling, tie selection or retry behavior between identical tasks. These sites may be harmless jitter; if they choose products or questions, a weak sample can produce a different store interpretation and make failures difficult to reproduce.

Development response: Log decisions and seeds in local experiments, distinguish retry jitter from search randomness, and evaluate several seeds for genuinely stochastic exploration.

### 7. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_block, line 630](agent.py#L630); [_k0604_page_probe, line 3719](agent.py#L3719); [_k0604_question_rounds, line 4101](agent.py#L4101); [_k0604_interview_text, line 4111](agent.py#L4111); [interview, line 4125](agent.py#L4125); [late_question, line 4155](agent.py#L4155); [_k0604_pick_question, line 4656](agent.py#L4656); [question, line 4976](agent.py#L4976).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
