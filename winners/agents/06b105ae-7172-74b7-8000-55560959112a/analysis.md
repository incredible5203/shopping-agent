# REIGN — version 2

Version: `06b105ae-7172-74b7-8000-55560959112a`. SHA-256: `83e6908e9bf4b25032b8486d5f79ea58e90014dbf43e6f256b3a6c76d3319a30`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 13,390 lines, 605 function/method definitions and 39 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 13373](agent.py#L13373).

Class structure: [QuillTrace](agent.py#L1193), [PebbleItem](agent.py#L1343), [BIRCH_E1](agent.py#L1385), [WILLOW_E2](agent.py#L2824), [UMBER_E3](agent.py#L3380), [YARROW_E4](agent.py#L4007), [ONYX_E5](agent.py#L4352), [WILLOW_E6](agent.py#L4902), [SABLE_E7](agent.py#L5369), [RAVEN_E8](agent.py#L6351), [KESTREL_E9](agent.py#L7261), [JUNIPER_G3A](agent.py#L7873), [SABLE_G3B](agent.py#L8300), [JUNIPER_G4A](agent.py#L8796), [KESTREL_G4B](agent.py#L8927), [ZEPHYR_G5A](agent.py#L9513) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 1772), `/environment/call` (line 1830).

Observed model literals: `anthropic/claude-haiku-5.5` (line 9), `anthropic/claude-sonnet-5.5` (line 10), `openai/gpt-6-luna` (line 11).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Category inference can select constant metadata instead of product category (high)

Review method: manual_static_review.

Evidence: [WILLOW_E2.amber_labels_enum, line 2895](agent.py#L2895); [WILLOW_E2.birch_key_cat, line 2914](agent.py#L2914); [WILLOW_E6.grove_owner, line 5025](agent.py#L5025).

Observed algorithm considers all short string columns with 80% coverage and <=40 distinct values, scores overlap against every tool's string enums then lower cardinality, and allows zero enum overlap. A constant currency, stock or seller column can outrank category; true categories above 40 values are discarded. Downstream hard ownership filtering can suppress valid candidates. This is a static counterexample risk, not an attributed race failure.

Development response: Infer distinct semantic roles from scoped schema evidence and diverse few-product samples; retain competing category hypotheses with confidence and keep unknown-category candidates eligible.

### 2. Failed first result-shape inference is permanently cached (high)

Review method: manual_static_review.

Evidence: [JUNIPER_G3A.umber_shape_read, line 7955](agent.py#L7955).

The active method caches None before the model call, returns None on invalid labeling, and returns the cached value for every later observation of that tool. A transient first parse failure prevents recovery. Arrays with fewer than two rows never qualify. Tool-only shape scope and first-wins global price/stock keys also do not represent mode-specific schemas.

Development response: Use deterministic structural parsing first; retry failed guesses on new evidence with bounded attempts; support one-row responses; scope field roles to tool/mode/response signature and invalidate on contradiction.

### 3. Search planners give contradictory advice after ANY-word discovery (high)

Review method: manual_static_review.

Evidence: [PEBBLE_PROMPT_CHAIN, line 361](agent.py#L361); [BIRCH_E1.w30_world, line 2326](agent.py#L2326); [BIRCH_E1.w30_after_search, line 2643](agent.py#L2643); [ReadOn.readon_after, line 13302](agent.py#L13302).

The source learns ANY/ALL behavior, but the fixed reference-chain prompt asserts every word is required and the active ReadOn wide-result message advises adding words to reduce matches. Adding words can broaden ANY-word results. The exact runtime effect depends on whether the branch is reached and how the model responds.

Development response: Pass one confidence-bearing search profile to opening, ordinary search, chain lookup, cheapest search and page planners; generate advice conditional on known ANY/ALL/unknown semantics.

### 4. Integer price-floor caps skip cheaper fractional-price candidates (high)

Review method: manual_static_review.

Evidence: [FloorSweep.floor_sweep, line 13117](agent.py#L13117); [FloorSweep.floor_offer, line 13162](agent.py#L13162); [FloorSweep.floor_walk, line 13213](agent.py#L13213).

The active sweep uses int(price) for fractional prices and int(price)-1 for whole prices, and skips lines below 2. At 10.80 a cap of 10 excludes a feasible cheaper 10.50 product from this search. Other search paths may still discover it, so this is not proof of an incorrect final order.

Development response: Preserve decimal money precision; query a supported cap that covers every value below the current price and locally filter strict cheaper candidates. Record completeness separately from finding some cheaper rows.

### 5. Price ordering and price amount inference are stronger claims than the sample proves (medium)

Review method: manual_static_review.

Evidence: [WILLOW_E2.lumen_price, line 3099](agent.py#L3099); [WILLOW_E2.juniper_sorted_price, line 3231](agent.py#L3231); [JUNIPER_G3A.lumen_page_auto, line 7999](agent.py#L7999); [FJORD_G6B.umber_key_money, line 11374](agent.py#L11374).

A price object yields its first numeric field; monetary fallback requires three distinct values across >=3 rows. A single three-row nondecreasing page is treated as price sorted and can suppress auto-pagination for cheapest tasks. Object field order and one-page monotonicity do not establish money semantics or global result order.

Development response: Identify amount, currency and pack basis explicitly; carry price-field and ordering confidence; validate sorting across page boundaries and continue targeted coverage when global order is unknown.

### 6. LLM cart review accepts missing verdicts and caches before validation (high)

Review method: manual_static_review.

Evidence: [ZEPHYR_G5A.onyx_check_cart, line 9867](agent.py#L9867).

The active reviewer marks IDs+version checked before inference, returns no blocking issue for no parsed response, and treats every JSON object lacking ok:false as accepted, including {}. Its key omits quantities and direct evidence revisions. Other deterministic guards mitigate some cases; the reviewer itself is not a strict affirmative validation.

Development response: Require a typed true/false/unknown verdict; cache only validated results and key by quantities, requirement revision and evidence/price/availability revision; verify unknown cases with deterministic invariants.

### 7. Schema coercion can truncate fractional integer strings (medium)

Review method: manual_static_review.

Evidence: [amber_shape, line 997](agent.py#L997).

Numeric-string coercion uses int(float(value)) when the requested type is integer without proving the source string is integral. A fractional quantity or cap can silently change. The custom validator also omits composition, const, pattern, uniqueness and several numeric keywords; maxLength truncation can alter message/query meaning.

Development response: Perform lossless coercion only and use complete JSON Schema validation for tool arguments; return a typed validation error instead of silently changing a decision value.

### 8. Question selection overweights field prevalence in a potentially biased early sample (high)

Review method: manual_static_review.

Evidence: [WILLOW_PROMPT_PLAN, line 318](agent.py#L318); [WILLOW_E2.amber_table_key, line 2958](agent.py#L2958); [WILLOW_E6.willow_plan, line 5060](agent.py#L5060); [YARROW_E4.pebble_ask_to_ready, line 4336](agent.py#L4336).

The table filters long/free-text fields and the ranking promotes high-coverage keys, while fixed story mappings and five-word/multipart label filtering can miss rare decisive constraints. Automatic opening sampling is disabled for single-item jobs; adjacent early products may not represent the store. Hidden-preference discovery is therefore coupled to sampling bias.

Development response: Sample diverse few products, distinguish frequency from information gain, preserve full attribute paths and exact labels, and combine family signals, explicit hints, candidate partitioning and hard-constraint risk in question selection.

### 9. Nominal spend ceiling is not an all-path limit and missing cost is uncounted (medium)

Review method: manual_static_review.

Evidence: [BIRCH_E1.fjord_room, line 1581](agent.py#L1581); [BIRCH_E1.lumen_once_think, line 1712](agent.py#L1712); [BIRCH_E1.delta_call_one, line 1757](agent.py#L1757); [KESTREL_E9.nectar_run, line 7262](agent.py#L7262).

Episode time is hardcoded at 300 seconds with fixed branch cutoffs. Cost increments only when a successful response includes numeric usage.cost; retry attempts occur inside one outer-call counter increment. Finishing loops can use 0.072+0.01 and then +0.02 caps. These observations establish accounting/limit assumptions, not proof of excess billing in any recorded run.

Development response: Maintain authoritative runtime budgets, reserve estimated request cost and closeout steps/time, bound retries by remaining budget, and distinguish missing usage from zero cost.

### 10. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [YARROW_CLIP_ROW = 450, line 38](agent.py#L38); [SABLE_CLIP_TEXT = 3000, line 39](agent.py#L39); [JUNIPER_CLIP_ATTR_PAGE = 700, line 42](agent.py#L42); [HERON_CLIP_REST_PAGE = 300, line 43](agent.py#L43); [DELTA_LIMIT_TITLE = 200, line 44](agent.py#L44); [ZEPHYR_LIMIT_TAG = 20000, line 140](agent.py#L140).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 11. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [AMBER_SOFT = 0.05, line 15](agent.py#L15); [RAVEN_HARD = 0.072, line 16](agent.py#L16); [KESTREL_DEADLINE_BRIEF = 120, line 18](agent.py#L18); [AMBER_LEN_EPISODE = 300, line 24](agent.py#L24); [YARROW_DEADLINE_INTERVIEW = 165, line 27](agent.py#L27); [BIRCH_DEADLINE_Q_LATE = 190, line 28](agent.py#L28); [THORN_DEADLINE_HUNT = 200, line 30](agent.py#L30); [KESTREL_DEADLINE_QUESTION = 210, line 32](agent.py#L32).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 12. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 9](agent.py#L9); [anthropic/claude-sonnet-5.5, line 10](agent.py#L10); [openai/gpt-6-luna, line 11](agent.py#L11).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 13. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [pebble_env, line 1826](agent.py#L1826); [ember_brief_read, line 1954](agent.py#L1954); [lumen_once_think, line 1741](agent.py#L1741); [raven_loop_turn, line 7347](agent.py#L7347).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 14. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 13376](agent.py#L13376); [w30_one_path, line 2413](agent.py#L2413); [quill_drop_match, line 5226](agent.py#L5226); [quill_drops_fold, line 5241](agent.py#L5241); [cedar_label_narrower, line 6154](agent.py#L6154); [vale_cap_said, line 7197](agent.py#L7197); [vale_cmp_sized, line 7204](agent.py#L7204); [void_known, line 12031](agent.py#L12031).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 15. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [w30_world, line 2326](agent.py#L2326); [birch_key_cat, line 2914](agent.py#L2914); [umber_shape_read, line 3178](agent.py#L3178); [lumen_interview, line 4430](agent.py#L4430); [cedar_question_late, line 4473](agent.py#L4473); [umber_shape_read, line 7955](agent.py#L7955); [cedar_question_late, line 11833](agent.py#L11833).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Focused review

Read the [manual December 3 REIGN audit](../../notes/2026-12-03-REIGN.md) for effective-method reasoning and specific counterexamples.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
