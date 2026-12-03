# Meepo — version 2

Version: `06acfbe4-0675-7ed3-8000-8041a0ee2e0b`. SHA-256: `b99e81da51ab6b6bd0df7427db8ddf7edc53b80049c90c892c188d85c02edb88`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,489 lines, 390 function/method definitions and 16 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6476](agent.py#L6476).

Class structure: [ModelGateway](agent.py#L477), [StoreGateway](agent.py#L532), [Wants](agent.py#L1016), [Talk](agent.py#L1052), [HuntLog](agent.py#L1095), [Evidence](agent.py#L1113), [Picks](agent.py#L1132), [EpisodeState](agent.py#L1161), [Hearing](agent.py#L2517), [RequestReader](agent.py#L6407), [Clarifier](agent.py#L6414), [Searcher](agent.py#L6427), [Ranker](agent.py#L6434), [Carting](agent.py#L6441), [Checkout](agent.py#L6457), [Driver](agent.py#L6464).

Observed service route literals: `/inference/chat/completions` (line 360), `/environment/call` (line 362).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 358).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [SPEND_CAP = 0.05, line 67](agent.py#L67).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 358](agent.py#L358).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [extract_args, line 422](agent.py#L422); [guarded, line 6402](agent.py#L6402); [norm_list, line 409](agent.py#L409); [extract_args, line 446](agent.py#L446); [_charge, line 501](agent.py#L501); [_absorb, line 631](agent.py#L631).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [use_question, line 1740](agent.py#L1740); [reask_question, line 1752](agent.py#L1752); [property_question, line 1870](agent.py#L1870); [ordinary_question, line 1905](agent.py#L1905); [choose_question, line 1950](agent.py#L1950); [put_question, line 1971](agent.py#L1971); [probe_pick, line 5881](agent.py#L5881); [cart_probe, line 5887](agent.py#L5887).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
