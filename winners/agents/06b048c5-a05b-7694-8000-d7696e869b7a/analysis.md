# Sarabande — version 1

Version: `06b048c5-a05b-7694-8000-d7696e869b7a`. SHA-256: `72fb71e1444c08acef9a29554cb508a61f1fab46355b26c3a2627c4a7f0757b0`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 16,412 lines, 903 function/method definitions and 13 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 16312](agent.py#L16312).

Class structure: [_Stamped](agent.py#L735), [Item](agent.py#L768), [_G1Opening](agent.py#L822), [_G2Cheapest](agent.py#L1623), [_G3Fit](agent.py#L3521), [_G4Chains](agent.py#L6517), [_G5Notices](agent.py#L8668), [_G6Endgame](agent.py#L9508), [_G8Burst](agent.py#L11077), [_G10Reach](agent.py#L11325), [Cairn](agent.py#L11446), [OroAsk](agent.py#L15510), [_G9Gap](agent.py#L16327).

Observed service route literals: `/inference/chat/completions` (line 11714), `/environment/call` (line 11751).

Observed model literals: `anthropic/claude-haiku-5.5` (line 8), `anthropic/claude-sonnet-5.5` (line 9), `openai/gpt-6-luna` (line 10).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Pagination cache aliases every integer filter with the same textual query (high)

Review method: manual_static_review.

Evidence: [_G9Gap.g9_mark, line 16330](agent.py#L16330); [_G9Gap.g9_note, line 16334](agent.py#L16334); [_G9Gap.g9_gap, line 16346](agent.py#L16346); [Cairn.act, line 11764](agent.py#L11764); [Cairn.run_calls, line 14893](agent.py#L14893).

The late attached g9_mark removes all non-boolean integer arguments rather than only the pagination field. Consequently searches with different integer price ceilings, limits or numeric filters share one (tool,mark) next-page state. g9_gap can rewrite a requested integer page using the prior filtered search next value. The source invokes the attached methods from result handling and dispatch, so this is not an unused helper.

Development response: Key pagination state by all normalized arguments except the exact learned page/cursor field; invalidate on any filter change and preserve token type/scope.

### 2. Failed first shape inference is permanently cached for the tool (high)

Review method: manual_static_review.

Evidence: [Cairn.read_shape, line 12213](agent.py#L12213).

The concrete Cairn method writes shapes[name]=None before requesting row labels and returns the cached None on every future response if the first parse is invalid. It requires >=2 rows and assigns global first-wins price/stock fields.

Development response: Retry bounded failed guesses on new evidence, support sparse one-row results and scope schema roles by tool/mode/response signature.

### 3. Category selection can identify a constant metadata field as product category (high)

Review method: manual_static_review.

Evidence: [Cairn.category_key, line 12115](agent.py#L12115).

The concrete method permits every short string column, requires 80% row coverage and <=40 values, ranks all-tool enum overlap then fewer distinct values, and does not require positive semantic evidence. Homogeneous early pages can therefore select currency, availability or seller.

Development response: Infer category separately from metadata and record uncertainty; sample diverse few products, retain unknown/mixed families and avoid hard category pruning when evidence is weak.

### 4. Cart reviewer caches before validation and has no strict true requirement (high)

Review method: manual_static_review.

Evidence: [Cairn.check_cart, line 13977](agent.py#L13977).

The concrete method marks the ID/version key checked before a model call and returns no blocking message if the reply is absent or does not carry ok:false. Missing ok is not an affirmative review. This does not establish that other deterministic checks allow an invalid order.

Development response: Use typed review results and key validated caches by full quantities, requirement and offer evidence revision.

### 5. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [SHOW_CHARS = 450, line 21](agent.py#L21); [PAGE_ATTR_CHARS = 700, line 34](agent.py#L34); [PAGE_REST_CHARS = 300, line 35](agent.py#L35); [HUNT_VALUE_CHARS = 30, line 52](agent.py#L52); [TITLE_CHARS = 200, line 61](agent.py#L61); [TEXT_CHARS = 3000, line 62](agent.py#L62); [G1_SHORT_CHARS = 120, line 818](agent.py#L818); [G2_SHORT_CHARS = 2, line 1595](agent.py#L1595).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 6. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [SPEND_SOFT = 0.055, line 13](agent.py#L13); [SPEND_HARD = 0.078, line 14](agent.py#L14).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 7. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 8](agent.py#L8); [anthropic/claude-sonnet-5.5, line 9](agent.py#L9); [openai/gpt-6-luna, line 10](agent.py#L10).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 8. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [call_model, line 11712](agent.py#L11712); [act, line 11747](agent.py#L11747); [read_request, line 11840](agent.py#L11840); [think, line 11691](agent.py#L11691); [turns, line 15360](agent.py#L15360).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 9. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 16315](agent.py#L16315); [_g9_compare_room, line 16382](agent.py#L16382); [g3_car_open, line 4581](agent.py#L4581); [g3_car_picks, line 4662](agent.py#L4662); [_g9_offer_tool, line 16404](agent.py#L16404); [g3_car_open, line 4567](agent.py#L4567); [agent_main, line 16323](agent.py#L16323).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 10. Randomized exploration needs reproducible traces (medium)

Review method: automated_static_triage.

Evidence: [think, line 11688](agent.py#L11688).

Calls to Python's random module can change sampling, tie selection or retry behavior between identical tasks. These sites may be harmless jitter; if they choose products or questions, a weak sample can produce a different store interpretation and make failures difficult to reproduce.

Development response: Log decisions and seeds in local experiments, distinguish retry jitter from search randomness, and evaluate several seeds for genuinely stochastic exploration.

### 11. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [Cairn.compare_room, line 16388](agent.py#L16388); [Cairn.offer_tool, line 16410](agent.py#L16410).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 12. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_block, line 226](agent.py#L226); [__getattr__, line 15515](agent.py#L15515); [__setattr__, line 15518](agent.py#L15518); [interview, line 15785](agent.py#L15785); [question, line 15968](agent.py#L15968); [list_question, line 15972](agent.py#L15972).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
