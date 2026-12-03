# Hawthorn — version 1

Version: `06ae2427-3663-7993-8000-20526c6d7cf8`. SHA-256: `fa9b6c4c03bf1715f79e3d879c976f65a3973a732ec7a6da553fe0ac7942cd64`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 14,270 lines, 937 function/method definitions and 25 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 14256](agent.py#L14256).

Class structure: [ArgCheck](agent.py#L1039), [Wire](agent.py#L1223), [Records](agent.py#L1501), [Needs](agent.py#L1779), [CartBook](agent.py#L2278), [Judge](agent.py#L2532), [Catalogue](agent.py#L3460), [Dialogue](agent.py#L5067), [CodeCloser](agent.py#L5991), [Observer](agent.py#L7186), [CheapWalk](agent.py#L7932), [ShopperReplyStep](agent.py#L8821), [QueuedReadsStep](agent.py#L8830), [ShelfSweepStep](agent.py#L8835), [ValuePagesStep](agent.py#L8842), [PlannedQuestionStep](agent.py#L8847) (first 16 classes).

Observed service route literals: `/inference/` (line 1257), `/inference/chat/completions` (line 1377), `/environment/call` (line 1477).

Observed model literals: `anthropic/claude-haiku-5.5` (line 11), `openai/gpt-6-luna` (line 11), `anthropic/claude-sonnet-5.5` (line 12), `google/gemini-3.8-flash` (line 18).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [ASK_CHARS = 70, line 24](agent.py#L24); [VIEW_CHARS = 16000, line 33](agent.py#L33).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [DEADLINE = 265.0, line 27](agent.py#L27); [SOFT_SPEND = 0.03, line 37](agent.py#L37); [SPEND_CAP = 0.045, line 38](agent.py#L38).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 11](agent.py#L11); [openai/gpt-6-luna, line 11](agent.py#L11); [anthropic/claude-sonnet-5.5, line 12](agent.py#L12); [google/gemini-3.8-flash, line 18](agent.py#L18).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [lead_value, line 804](agent.py#L804); [ref_parse, line 962](agent.py#L962); [ref_span, line 999](agent.py#L999); [drop_named, line 1949](agent.py#L1949); [pinned, line 2059](agent.py#L2059); [only_meta, line 2100](agent.py#L2100); [note_pointed, line 2132](agent.py#L2132); [store_fields, line 2707](agent.py#L2707).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [product_question, line 3591](agent.py#L3591); [_menu_question, line 5262](agent.py#L5262); [_named_product_question, line 5642](agent.py#L5642); [our_question, line 5786](agent.py#L5786); [_send_question, line 5810](agent.py#L5810); [probe_near, line 7893](agent.py#L7893); [value_probe, line 7900](agent.py#L7900); [question_words, line 10056](agent.py#L10056).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
