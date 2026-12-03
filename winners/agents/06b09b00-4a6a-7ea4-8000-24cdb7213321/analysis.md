# Ken — version 8

Version: `06b09b00-4a6a-7ea4-8000-24cdb7213321`. SHA-256: `e4bb720f55c10c164c911ca8100e69f5e409c9e22b4e863c5cb3be9993137994`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 3 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 10,583 lines, 549 function/method definitions and 4 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 10568](agent.py#L10568).

Class structure: [Item](agent.py#L847), [Cairn](agent.py#L858), [KM_Item](agent.py#L7654), [KmAsk](agent.py#L7666).

Observed service route literals: `/inference/chat/completions` (line 1149), `/environment/call` (line 1196).

Observed model literals: `anthropic/claude-haiku-5.5` (line 9), `anthropic/claude-sonnet-5.5` (line 10), `openai/gpt-6-luna` (line 11).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Shared result-shape cache lets the main parser bypass the interviewer retry policy (high)

Review method: manual_static_review.

Evidence: [Cairn.read_shape, line 1728](agent.py#L1728); [Cairn.km_engine, line 3279](agent.py#L3279); [KmAsk.read_shape, line 8367](agent.py#L8367).

Cairn.read_shape writes shapes[name]=None before model parsing and returns it forever after a failed first guess. km_engine assigns both engines the exact same __dict__. KmAsk.read_shape has a two-miss retry policy but immediately returns a pre-existing cache value, so a failed main-engine shape guess disables that recovery. Both paths are active: main agent constructs Cairn and turns calls km_interview.

Development response: Use typed schema inference states with shared retry semantics, or separate parser caches; treat failure as unresolved and retry when observation structure changes.

### 2. Category inference prefers low-cardinality metadata without a semantic threshold (high)

Review method: manual_static_review.

Evidence: [Cairn.category_key, line 1553](agent.py#L1553); [KmAsk.category_key, line 8195](agent.py#L8195).

Both actual engines score short string columns with >=80% coverage and <=40 distinct values by all-tool enum overlap, then fewer distinct values. Zero enum overlap is allowed. A constant currency/vendor/stock field can beat the real category and misdirect category ownership or question tables.

Development response: Use explicit semantic field roles, diverse sampled products and confidence; allow unknown categories and title-based ranking instead of hard exclusion.

### 3. Cart-review cache is populated before a typed affirmative verdict (high)

Review method: manual_static_review.

Evidence: [Cairn.check_key, line 4725](agent.py#L4725); [Cairn.check_cart, line 4728](agent.py#L4728).

check_key holds sorted IDs plus version, excluding quantities. check_cart adds the key before model validation and returns no blocking issue when the result is absent or ok is anything other than false. Missing/failed review is not an affirmative pass; other guards may mitigate the resulting risk.

Development response: Require pass/fail/unknown, cache only validated evidence-based results, and include quantities and evidence revisions in review keys.

### 4. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [SHOW_CHARS = 450, line 29](agent.py#L29); [LIST_CHARS = 200, line 30](agent.py#L30); [PAGE_ATTR_CHARS = 700, line 44](agent.py#L44); [PAGE_REST_CHARS = 300, line 45](agent.py#L45); [HUNT_VALUE_CHARS = 30, line 64](agent.py#L64); [TITLE_CHARS = 200, line 74](agent.py#L74); [TEXT_CHARS = 3000, line 76](agent.py#L76).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 5. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [SPEND_SOFT = 0.055, line 14](agent.py#L14); [SPEND_HARD = 0.078, line 15](agent.py#L15).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 6. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 9](agent.py#L9); [anthropic/claude-sonnet-5.5, line 10](agent.py#L10); [openai/gpt-6-luna, line 11](agent.py#L11).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 7. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [act, line 1192](agent.py#L1192); [read_request, line 1282](agent.py#L1282); [think, line 1126](agent.py#L1126); [think, line 7894](agent.py#L7894); [pace, line 7904](agent.py#L7904); [turns, line 6695](agent.py#L6695).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 8. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 10580](agent.py#L10580).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 9. Randomized exploration needs reproducible traces (medium)

Review method: automated_static_triage.

Evidence: [think, line 1123](agent.py#L1123).

Calls to Python's random module can change sampling, tie selection or retry behavior between identical tasks. These sites may be harmless jitter; if they choose products or questions, a weak sample can produce a different store interpretation and make failures difficult to reproduce.

Development response: Log decisions and seeds in local experiments, distinguish retry jitter from search randomness, and evaluate several seeds for genuinely stochastic exploration.

### 10. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_block, line 283](agent.py#L283); [_km_attr_block, line 7056](agent.py#L7056); [lone_probe, line 2895](agent.py#L2895); [km_interview, line 3292](agent.py#L3292); [km_late_question, line 3295](agent.py#L3295); [interview, line 3298](agent.py#L3298); [late_question, line 3341](agent.py#L3341); [question, line 3908](agent.py#L3908).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
