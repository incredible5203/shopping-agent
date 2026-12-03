# hiro — version 19

Version: `06b09cc3-a033-70aa-8000-d57213684441`. SHA-256: `30b1167ba6833a3222a3553deffb3a09706ad8baaa23529570cd2ed23ec33ed4`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,252 lines, 573 function/method definitions and 22 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12231](agent.py#L12231).

Class structure: [QuillTrace](agent.py#L1328), [PebbleItem](agent.py#L1487), [BIRCH_E1](agent.py#L1511), [WILLOW_E2](agent.py#L2413), [UMBER_E3](agent.py#L3056), [YARROW_E4](agent.py#L3738), [ONYX_E5](agent.py#L4068), [WILLOW_E6](agent.py#L4879), [SABLE_E7](agent.py#L5322), [RAVEN_E8](agent.py#L6843), [KESTREL_E9](agent.py#L7737), [JUNIPER_G3A](agent.py#L8360), [SABLE_G3B](agent.py#L8804), [JUNIPER_G4A](agent.py#L9160), [KESTREL_G4B](agent.py#L9295), [ZEPHYR_G5A](agent.py#L9930) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 1874), `/environment/call` (line 1931).

Observed model literals: `anthropic/claude-haiku-5.5` (line 9), `anthropic/claude-sonnet-5.5` (line 10), `openai/gpt-6-luna` (line 11).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [YARROW_CLIP_ROW = 450, line 38](agent.py#L38); [SABLE_CLIP_TEXT = 3000, line 39](agent.py#L39); [JUNIPER_CLIP_ATTR_PAGE = 700, line 42](agent.py#L42); [HERON_CLIP_REST_PAGE = 300, line 43](agent.py#L43); [DELTA_LIMIT_TITLE = 200, line 44](agent.py#L44); [ZEPHYR_LIMIT_TAG = 20000, line 140](agent.py#L140).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [AMBER_SOFT = 0.055, line 15](agent.py#L15); [RAVEN_HARD = 0.078, line 16](agent.py#L16); [KESTREL_DEADLINE_BRIEF = 120, line 18](agent.py#L18); [AMBER_LEN_EPISODE = 300, line 24](agent.py#L24); [YARROW_DEADLINE_INTERVIEW = 165, line 27](agent.py#L27); [BIRCH_DEADLINE_Q_LATE = 190, line 28](agent.py#L28); [THORN_DEADLINE_HUNT = 200, line 30](agent.py#L30); [KESTREL_DEADLINE_QUESTION = 210, line 32](agent.py#L32).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 9](agent.py#L9); [anthropic/claude-sonnet-5.5, line 10](agent.py#L10); [openai/gpt-6-luna, line 11](agent.py#L11).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [pebble_env, line 1927](agent.py#L1927); [ember_brief_read, line 2059](agent.py#L2059); [lumen_once_think, line 1851](agent.py#L1851); [raven_loop_turn, line 7828](agent.py#L7828).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 5. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 12234](agent.py#L12234); [agent_main, line 12247](agent.py#L12247); [h3_cart_confirms, line 5452](agent.py#L5452); [h2_cap_declared, line 5702](agent.py#L5702); [cedar_label_narrower, line 6642](agent.py#L6642).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [birch_key_cat, line 2505](agent.py#L2505); [umber_shape_read, line 2790](agent.py#L2790); [lumen_interview, line 4157](agent.py#L4157); [cedar_question_late, line 4202](agent.py#L4202); [umber_shape_read, line 8454](agent.py#L8454).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
