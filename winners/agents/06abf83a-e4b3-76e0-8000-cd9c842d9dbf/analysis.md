# K.YOUTUBE — version 2

Version: `06abf83a-e4b3-76e0-8000-cd9c842d9dbf`. SHA-256: `bd6430ff63d28e49e2829534068604144f1419549ede33ee58f5e38dae0e9029`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 1,958 lines, 163 function/method definitions and 22 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1944](agent.py#L1944).

Class structure: [Tool](agent.py#L33), [Seat](agent.py#L71), [Text](agent.py#L80), [Figure](agent.py#L136), [Naming](agent.py#L207), [Wire](agent.py#L229), [Key](agent.py#L350), [Page](agent.py#L354), [Must](agent.py#L382), [Assessment](agent.py#L403), [Session](agent.py#L414), [Clock](agent.py#L456), [Models](agent.py#L463), [Part](agent.py#L587), [Storefront](agent.py#L605), [Conditions](agent.py#L1014) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 495), `/environment/call` (line 438).

Observed model literals: `z-ai/glm-5.2` (line 17), `moonshotai/kimi-k2.6` (line 18), `moonshotai/Kimi-K2.6-TEE` (line 18), `openai/gpt-6-luna` (line 19).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Judge verification errors remain advisory after retry or near deadline (high)

Review method: manual_static_review.

Evidence: [Judge.verify, line 1635](agent.py#L1635); [Judge.decide, line 1662](agent.py#L1662); [Judge.decide, line 1668](agent.py#L1668); [Judge.decide, line 1669](agent.py#L1669).

verify returns a candidate key together with a contradiction message. decide can still return that key when too late to retry, when retry fails, or when the second answer repeats the contradiction, because the second problem value is discarded.

Development response: Make deterministic contradictions disqualify the candidate. A repair attempt may propose a new candidate but cannot bypass a failed constraint check.

Conditional counterexample: The requested capacity is 2L, selected SKU options say 1L, and verify detects the clash. A second model answer chooses the same SKU or the clock is near wrap-up; the key is still adopted and can be carted.

### 2. No-fit model decisions can become first-candidate purchases (high)

Review method: manual_static_review.

Evidence: [Reader.candidates, line 1529](agent.py#L1529); [Reader.candidates, line 1537](agent.py#L1537); [Judge.fallback_key, line 1682](agent.py#L1682); [Judge.choose, line 1696](agent.py#L1696); [Judge.choose, line 1710](agent.py#L1710).

Candidate construction enforces stock/budget/shortlist and sorts numeric evidence rather than filtering all hard requirements. After limited no-fit research, a missing judge winner falls back to the first on-shelf candidate, even if the answer says none_fit.

Development response: Keep discovery candidates separate from proven feasible choices. Preserve an explicit no-fit outcome and use the world's supported failure/decline procedure rather than converting it into a purchase.

Conditional counterexample: All available 2L-category listings are actually 1L variants. The judge reports none_fit and omits winner; no wider result appears, so fallback chooses the first 1L candidate and checkout proceeds.

### 3. Last-resort checkout retries unorderable cart items without required justification (high)

Review method: manual_static_review.

Evidence: [Checkout.bare_order, line 1805](agent.py#L1805); [Checkout.bare_order, line 1809](agent.py#L1809); [agent_main, line 1954](agent.py#L1954).

bare_order appends all cart entries after the orderable ones, then submits product_id and SKU only. On the exception path it can try known out-of-stock/over-budget items and omit a request-required explanation.

Development response: Use one verified terminal-action routine across normal and exception paths. Never weaken known constraints or procedural obligations when recovering from an internal error.

Conditional counterexample: An internal error occurs after the only cart item sells out. Normal close fails, bare_order retries that stale item with no claims and can consume the last available step.

### 4. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 17](agent.py#L17); [moonshotai/kimi-k2.6, line 18](agent.py#L18); [moonshotai/Kimi-K2.6-TEE, line 18](agent.py#L18); [openai/gpt-6-luna, line 19](agent.py#L19).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 5. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 1956](agent.py#L1956).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [question, line 1066](agent.py#L1066).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
