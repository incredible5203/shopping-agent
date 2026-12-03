# Pooh — version 1

Version: `06af354f-5c57-794a-8000-8b0c8413c3ae`. SHA-256: `5db8703a6c394a9ff7c078a729fff7586a14229b978ca0f0a71f16e8966585ee`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,805 lines, 570 function/method definitions and 4 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11790](agent.py#L11790).

Class structure: [_Stamped](agent.py#L1366), [ChidoriAsk](agent.py#L1668), [Item](agent.py#L2349), [Cairn](agent.py#L2360).

Observed service route literals: `/inference/chat/completions` (line 2678), `/environment/call` (line 2735).

Observed model literals: `anthropic/claude-haiku-5.5` (line 22), `anthropic/claude-sonnet-5.5` (line 23), `openai/gpt-6-luna` (line 24).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [SHOW_CHARS = 450, line 35](agent.py#L35); [PAGE_ATTR_CHARS = 700, line 43](agent.py#L43); [PAGE_REST_CHARS = 300, line 44](agent.py#L44); [HUNT_VALUE_CHARS = 30, line 63](agent.py#L63); [TITLE_CHARS = 200, line 73](agent.py#L73); [TEXT_CHARS = 3000, line 75](agent.py#L75); [TRAIL_REQUEST_CHARS = 3000, line 345](agent.py#L345); [LINK_WORD_CHARS = 3, line 405](agent.py#L405).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [SPEND_SOFT = 0.055, line 27](agent.py#L27); [SPEND_HARD = 0.078, line 28](agent.py#L28); [MORE_ROUND_SPEND = 0.02, line 419](agent.py#L419).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 22](agent.py#L22); [anthropic/claude-sonnet-5.5, line 23](agent.py#L23); [openai/gpt-6-luna, line 24](agent.py#L24).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [act, line 2731](agent.py#L2731); [read_request, line 2826](agent.py#L2826); [think, line 2656](agent.py#L2656); [turns, line 11749](agent.py#L11749).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 5. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 11793](agent.py#L11793).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 6. Randomized exploration needs reproducible traces (medium)

Review method: automated_static_triage.

Evidence: [think, line 2653](agent.py#L2653).

Calls to Python's random module can change sampling, tie selection or retry behavior between identical tasks. These sites may be harmless jitter; if they choose products or questions, a weak sample can produce a different store interpretation and make failures difficult to reproduce.

Development response: Log decisions and seeds in local experiments, distinguish retry jitter from search randomness, and evaluate several seeds for genuinely stochastic exploration.

### 7. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_block, line 790](agent.py#L790); [ch_interview, line 2276](agent.py#L2276); [ch_late_question, line 2312](agent.py#L2312); [interview, line 5446](agent.py#L5446); [late_question, line 5491](agent.py#L5491); [question, line 6150](agent.py#L6150); [samples, line 6154](agent.py#L6154); [attr_name_words, line 7616](agent.py#L7616).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
