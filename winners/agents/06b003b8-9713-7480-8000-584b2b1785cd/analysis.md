# Markkefir — version 1

Version: `06b003b8-9713-7480-8000-584b2b1785cd`. SHA-256: `d89807e6e75bb4785a7056d044474768418081b058f8655e964ffe94f436e15c`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 3 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,685 lines, 474 function/method definitions and 21 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11668](agent.py#L11668).

Class structure: [QuillTrace](agent.py#L1198), [PebbleItem](agent.py#L1348), [BIRCH_E1](agent.py#L1391), [WILLOW_E2](agent.py#L2772), [UMBER_E3](agent.py#L3328), [YARROW_E4](agent.py#L3955), [ONYX_E5](agent.py#L4302), [WILLOW_E6](agent.py#L4969), [SABLE_E7](agent.py#L5435), [RAVEN_E8](agent.py#L6419), [KESTREL_E9](agent.py#L7332), [JUNIPER_G3A](agent.py#L7944), [SABLE_G3B](agent.py#L8371), [JUNIPER_G4A](agent.py#L8873), [KESTREL_G4B](agent.py#L9004), [ZEPHYR_G5A](agent.py#L9590) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 1772), `/environment/call` (line 1829).

Observed model literals: `anthropic/claude-haiku-5.5` (line 9), `anthropic/claude-sonnet-5.5` (line 10), `openai/gpt-6-luna` (line 11).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Category selection can mistake constant metadata for product type (high)

Review method: manual_static_review.

Evidence: [WILLOW_E2.birch_key_cat, line 2862](agent.py#L2862); [MapleEpisode, line 11664](agent.py#L11664).

The active inherited method ranks short string columns with 80% coverage and <=40 distinct values by all-schema enum overlap then low cardinality; zero enum overlap is accepted. A constant currency, stock label or seller can beat a real category. The final MapleEpisode base list has no overriding birch_key_cat.

Development response: Use scoped semantic roles, diverse few-product evidence and confidence, retaining unknown-category candidates.

### 2. Active shape parser caches first model failure permanently (high)

Review method: manual_static_review.

Evidence: [JUNIPER_G3A.umber_shape_read, line 8026](agent.py#L8026); [MapleEpisode, line 11664](agent.py#L11664).

The effective JUNIPER_G3A override, rather than older WILLOW_E2 method, writes cedar_shapes[tool]=None before inference and returns it on later attempts. Invalid row labeling therefore prevents recovery; fewer than two rows never qualify. Price/stock keys are global first-wins values.

Development response: Separate unresolved/retryable failures from learned schemas, retry on contradictory/new data and scope roles by mode and response signature.

### 3. Active cart-review override accepts missing ok and caches before inference (high)

Review method: manual_static_review.

Evidence: [ZEPHYR_G5A.onyx_check_cart, line 9945](agent.py#L9945); [MapleEpisode, line 11664](agent.py#L11664).

The effective ZEPHYR_G5A override adds the sorted-ID/version key to thorn_checked before inference; absent response or any parsed JSON without ok:false returns no blocking problem. The key omits quantities. This is a reviewer-level risk, not proof that all checkout guards fail.

Development response: Require typed pass/fail/unknown, cache only validated results, and include quantities and evidence revisions in the cache key.

### 4. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [YARROW_CLIP_ROW = 450, line 38](agent.py#L38); [SABLE_CLIP_TEXT = 3000, line 39](agent.py#L39); [JUNIPER_CLIP_ATTR_PAGE = 700, line 42](agent.py#L42); [HERON_CLIP_REST_PAGE = 300, line 43](agent.py#L43); [DELTA_LIMIT_TITLE = 200, line 44](agent.py#L44); [ZEPHYR_LIMIT_TAG = 20000, line 145](agent.py#L145).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 5. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [AMBER_SOFT = 0.05, line 15](agent.py#L15); [RAVEN_HARD = 0.072, line 16](agent.py#L16); [KESTREL_DEADLINE_BRIEF = 120, line 18](agent.py#L18); [AMBER_LEN_EPISODE = 300, line 24](agent.py#L24); [YARROW_DEADLINE_INTERVIEW = 165, line 27](agent.py#L27); [BIRCH_DEADLINE_Q_LATE = 190, line 28](agent.py#L28); [THORN_DEADLINE_HUNT = 200, line 30](agent.py#L30); [KESTREL_DEADLINE_QUESTION = 210, line 32](agent.py#L32).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 6. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 9](agent.py#L9); [anthropic/claude-sonnet-5.5, line 10](agent.py#L10); [openai/gpt-6-luna, line 11](agent.py#L11).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 7. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [pebble_env, line 1825](agent.py#L1825); [ember_brief_read, line 1953](agent.py#L1953); [lumen_once_think, line 1741](agent.py#L1741); [raven_loop_turn, line 7418](agent.py#L7418).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 8. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 11671](agent.py#L11671); [w30_one_path, line 2388](agent.py#L2388); [quill_drop_match, line 5290](agent.py#L5290); [quill_drops_fold, line 5305](agent.py#L5305); [cedar_label_narrower, line 6222](agent.py#L6222); [vale_cap_said, line 7266](agent.py#L7266); [vale_cmp_sized, line 7275](agent.py#L7275).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 9. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [w30_world, line 2307](agent.py#L2307); [birch_key_cat, line 2862](agent.py#L2862); [umber_shape_read, line 3126](agent.py#L3126); [lumen_interview, line 4380](agent.py#L4380); [cedar_question_late, line 4429](agent.py#L4429); [umber_shape_read, line 8026](agent.py#L8026).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
