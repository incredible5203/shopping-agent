# tomp — version 15

Version: `06b08753-4cbd-714b-8000-d0c515628ac4`. SHA-256: `8cf9c46d426f32fdfea1d1badbb61000a042da16765a5c38aa344d33f3b42caf`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 17,900 lines, 958 function/method definitions and 13 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 17799](agent.py#L17799).

Class structure: [_Stamped](agent.py#L831), [Item](agent.py#L864), [Opening](agent.py#L918), [Cheapest](agent.py#L1719), [Fit](agent.py#L3638), [Chains](agent.py#L6641), [Notices](agent.py#L8792), [Endgame](agent.py#L9632), [Burst](agent.py#L11201), [Reach](agent.py#L11449), [Tomp](agent.py#L11570), [OroAsk](agent.py#L16838), [Gap](agent.py#L17815).

Observed service route literals: `/inference/chat/completions` (line 11856), `/environment/call` (line 11893).

Observed model literals: `anthropic/claude-haiku-5.5` (line 25), `anthropic/claude-sonnet-5.5` (line 26), `openai/gpt-6-luna` (line 27).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [SHOW_CHARS = 450, line 38](agent.py#L38); [PAGE_ATTR_CHARS = 700, line 51](agent.py#L51); [PAGE_REST_CHARS = 300, line 52](agent.py#L52); [HUNT_VALUE_CHARS = 30, line 76](agent.py#L76); [TITLE_CHARS = 200, line 85](agent.py#L85); [TEXT_CHARS = 3000, line 86](agent.py#L86); [SEED_QUERY_CHARS = 50, line 126](agent.py#L126); [G1_SHORT_CHARS = 120, line 914](agent.py#L914).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [SPEND_SOFT = 0.055, line 30](agent.py#L30); [SPEND_HARD = 0.078, line 31](agent.py#L31).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 25](agent.py#L25); [anthropic/claude-sonnet-5.5, line 26](agent.py#L26); [openai/gpt-6-luna, line 27](agent.py#L27).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [call_model, line 11854](agent.py#L11854); [act, line 11889](agent.py#L11889); [read_request, line 11982](agent.py#L11982); [think, line 11833](agent.py#L11833); [turns, line 16687](agent.py#L16687).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 5. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 17803](agent.py#L17803); [_gap_compare_room, line 17870](agent.py#L17870); [fit_car_open, line 4698](agent.py#L4698); [fit_car_picks, line 4779](agent.py#L4779); [_gap_offer_tool, line 17892](agent.py#L17892); [fit_car_open, line 4684](agent.py#L4684); [agent_main, line 17811](agent.py#L17811).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 6. Randomized exploration needs reproducible traces (medium)

Review method: automated_static_triage.

Evidence: [think, line 11830](agent.py#L11830).

Calls to Python's random module can change sampling, tie selection or retry behavior between identical tasks. These sites may be harmless jitter; if they choose products or questions, a weak sample can produce a different store interpretation and make failures difficult to reproduce.

Development response: Log decisions and seeds in local experiments, distinguish retry jitter from search randomness, and evaluate several seeds for genuinely stochastic exploration.

### 7. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [Tomp.compare_room, line 17876](agent.py#L17876); [Tomp.offer_tool, line 17898](agent.py#L17898).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 8. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_block, line 277](agent.py#L277); [probe_room, line 13642](agent.py#L13642); [probe_search_kind, line 13648](agent.py#L13648); [probe_word_cap, line 13706](agent.py#L13706); [__getattr__, line 16843](agent.py#L16843); [__setattr__, line 16846](agent.py#L16846); [interview, line 17117](agent.py#L17117); [late_question, line 17210](agent.py#L17210).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
