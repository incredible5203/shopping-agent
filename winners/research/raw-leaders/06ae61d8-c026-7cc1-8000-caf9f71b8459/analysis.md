# Saturday — version 1

Version: `06ae61d8-c026-7cc1-8000-caf9f71b8459`. SHA-256: `2fc83e47e6db74e74ebe109eeaef2b705b9afbb4564c5e659c276ca2d706be00`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 15,237 lines, 1006 function/method definitions and 26 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 15223](agent.py#L15223).

Class structure: [ArgCheck](agent.py#L1239), [Wire](agent.py#L1423), [Records](agent.py#L1701), [Needs](agent.py#L1979), [CartBook](agent.py#L2478), [Judge](agent.py#L2732), [Catalogue](agent.py#L3665), [Dialogue](agent.py#L5455), [CodeCloser](agent.py#L6396), [Observer](agent.py#L7593), [CheapWalk](agent.py#L8339), [ShopperReplyStep](agent.py#L9228), [QueuedReadsStep](agent.py#L9237), [ShelfSweepStep](agent.py#L9242), [ValuePagesStep](agent.py#L9249), [PlannedQuestionStep](agent.py#L9254) (first 16 classes).

Observed service route literals: `/inference/` (line 1457), `/inference/chat/completions` (line 1577), `/environment/call` (line 1677).

Observed model literals: `anthropic/claude-haiku-5.5` (line 11), `openai/gpt-6-luna` (line 11), `anthropic/claude-sonnet-5.5` (line 12), `google/gemini-3.8-flash` (line 18).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [ASK_CHARS = 70, line 25](agent.py#L25); [VIEW_CHARS = 16000, line 34](agent.py#L34).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [DEADLINE = 265.0, line 28](agent.py#L28); [SOFT_SPEND = 0.03, line 38](agent.py#L38); [SPEND_CAP = 0.045, line 39](agent.py#L39).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 11](agent.py#L11); [openai/gpt-6-luna, line 11](agent.py#L11); [anthropic/claude-sonnet-5.5, line 12](agent.py#L12); [google/gemini-3.8-flash, line 18](agent.py#L18).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [lead_value, line 885](agent.py#L885); [ref_parse, line 1088](agent.py#L1088); [ref_span, line 1199](agent.py#L1199); [drop_named, line 2149](agent.py#L2149); [pinned, line 2259](agent.py#L2259); [only_meta, line 2300](agent.py#L2300); [note_pointed, line 2332](agent.py#L2332); [store_fields, line 2912](agent.py#L2912).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [product_question, line 3796](agent.py#L3796); [_menu_question, line 5651](agent.py#L5651); [_named_product_question, line 6006](agent.py#L6006); [our_question, line 6179](agent.py#L6179); [_send_question, line 6219](agent.py#L6219); [probe_near, line 8300](agent.py#L8300); [value_probe, line 8307](agent.py#L8307); [question_words, line 10584](agent.py#L10584).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
