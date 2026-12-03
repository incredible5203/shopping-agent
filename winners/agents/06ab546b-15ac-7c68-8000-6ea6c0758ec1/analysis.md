# Yoshiko — version 1

Version: `06ab546b-15ac-7c68-8000-6ea6c0758ec1`. SHA-256: `efc12786f5352d97bac39fe5a9f0f06c00164fdcfcc9a6db10b141ab7608fdd4`.

Competition scope: suite 144: ORO Bench 2/3: six named task families (TF4 absent in public roster).

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 2,558 lines, 193 function/method definitions and 22 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 2547](agent.py#L2547).

Class structure: [Session](agent.py#L516), [Conditions](agent.py#L555), [Shopper](agent.py#L726), [Store](agent.py#L746), [Reads](agent.py#L802), [Basket](agent.py#L862), [Order](agent.py#L890), [Clock](agent.py#L934), [Contract](agent.py#L942), [Choice](agent.py#L989), [Models](agent.py#L997), [Storefront](agent.py#L1135), [EvidenceTable](agent.py#L1189), [Assessments](agent.py#L1284), [Holds](agent.py#L1566), [Conversation](agent.py#L1577) (first 16 classes).

Observed service route literals: `/environment/call` (line 539), `/inference/chat/completions` (line 1058).

Observed model literals: `z-ai/glm-5.2` (line 21), `moonshotai/kimi-k2.6` (line 22), `moonshotai/Kimi-K2.6-TEE` (line 22).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [HISTORY_CHARS = 18000, line 37](agent.py#L37); [SHORTENED_CHARS = 400, line 39](agent.py#L39).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Fixed spending and timing policies need live calibration (medium)

Review method: automated_static_triage.

Evidence: [TIME_LIMIT_SECONDS = 270, line 54](agent.py#L54).

Static numeric budget/deadline settings can become too restrictive when inference prices, latency, request length or store-call cost changes. Spending limits here are agent policy, not proof of the evaluator's current allowance. A cutoff can strand a mostly solved cart or leave too little time for a required approval and finishing call.

Development response: Separate observed remaining steps, time and inference balance. Reserve the actual finishing procedure first and allocate the rest from measured latency and the number of requested items; test slow inference and a multi-step checkout.

### 3. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 21](agent.py#L21); [moonshotai/kimi-k2.6, line 22](agent.py#L22); [moonshotai/Kimi-K2.6-TEE, line 22](agent.py#L22).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 2556](agent.py#L2556); [job, line 1018](agent.py#L1018).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [question_due, line 1945](agent.py#L1945).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
