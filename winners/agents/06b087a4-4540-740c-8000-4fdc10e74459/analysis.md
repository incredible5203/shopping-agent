# Cahokia — version 1

Version: `06b087a4-4540-740c-8000-4fdc10e74459`. SHA-256: `e6194ebe2f44a93a8aa699577cfe40cf329af726e0f48a68416c06ed1f2a26d6`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 15,836 lines, 1000 function/method definitions and 13 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 15745](agent.py#L15745).

Class structure: [_Stamped](agent.py#L732), [Item](agent.py#L770), [_G1Opening](agent.py#L824), [_G2Cheapest](agent.py#L1578), [_G3Fit](agent.py#L3367), [_G4Chains](agent.py#L6253), [_G5Notices](agent.py#L8370), [_G6Endgame](agent.py#L9211), [_G8Burst](agent.py#L10683), [_G10Reach](agent.py#L10928), [Cairn](agent.py#L11053), [OroAsk](agent.py#L14981), [_G9Gap](agent.py#L15761).

Observed service route literals: `/inference/chat/completions` (line 11235), `/environment/call` (line 11265).

Observed model literals: `anthropic/claude-haiku-5.5` (line 8), `anthropic/claude-sonnet-5.5` (line 9), `openai/gpt-6-luna` (line 10).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [SHOW_CHARS = 450, line 21](agent.py#L21); [PAGE_ATTR_CHARS = 700, line 34](agent.py#L34); [PAGE_REST_CHARS = 300, line 35](agent.py#L35); [HUNT_VALUE_CHARS = 30, line 52](agent.py#L52); [TITLE_CHARS = 200, line 61](agent.py#L61); [TEXT_CHARS = 3000, line 62](agent.py#L62); [G1_SHORT_CHARS = 120, line 820](agent.py#L820); [G2_SHORT_CHARS = 2, line 1550](agent.py#L1550).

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

Evidence: [call_model, line 11233](agent.py#L11233); [act, line 11261](agent.py#L11261); [read_request, line 11359](agent.py#L11359); [think, line 11214](agent.py#L11214); [turns, line 14846](agent.py#L14846).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 5. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 15748](agent.py#L15748); [agent_main, line 15752](agent.py#L15752); [agent_main, line 15757](agent.py#L15757); [_g9_compare_room, line 15808](agent.py#L15808); [g3_car_open, line 4395](agent.py#L4395); [g3_car_open, line 4412](agent.py#L4412); [g3_car_picks, line 4489](agent.py#L4489); [_g9_offer_tool, line 15828](agent.py#L15828).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 6. Randomized exploration needs reproducible traces (medium)

Review method: automated_static_triage.

Evidence: [think, line 11214](agent.py#L11214).

Calls to Python's random module can change sampling, tie selection or retry behavior between identical tasks. These sites may be harmless jitter; if they choose products or questions, a weak sample can produce a different store interpretation and make failures difficult to reproduce.

Development response: Log decisions and seeds in local experiments, distinguish retry jitter from search randomness, and evaluate several seeds for genuinely stochastic exploration.

### 7. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [Cairn.compare_room, line 15814](agent.py#L15814); [Cairn.offer_tool, line 15834](agent.py#L15834).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 8. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_block, line 232](agent.py#L232); [g1_probe, line 1062](agent.py#L1062); [__getattr__, line 14986](agent.py#L14986); [__setattr__, line 14989](agent.py#L14989); [interview, line 15287](agent.py#L15287); [question, line 15429](agent.py#L15429); [list_question, line 15433](agent.py#L15433).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
