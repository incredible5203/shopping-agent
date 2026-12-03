# giyu — version 1

Version: `06aaad47-43f6-7bc0-8000-f1d3c5659719`. SHA-256: `25466f68fae780134df06327f0dd697964e36ad2bcb5519f1e2ebc746fe6920b`.

Competition scope: suite 142: ORO Bench 2/3: six named task families (TF4 absent in public roster).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 751 lines, 24 function/method definitions and 1 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 740](agent.py#L740).

Class structure: [_Episode](agent.py#L359).

Observed service route literals: `/inference/chat/completions` (line 284), `/environment/call` (line 422).

Observed model literals: `moonshotai/kimi-k2.6` (line 30), `deepseek/deepseek-v3.2` (line 30), `moonshotai/Kimi-K2.6-TEE` (line 31), `deepseek-ai/DeepSeek-V3.2-TEE` (line 31).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Known out-of-stock orders are blocked only once per variant (high)

Review method: manual_static_review.

Evidence: [_Episode.run, line 667](agent.py#L667); [_Episode.run, line 669](agent.py#L669); [_Episode.run, line 670](agent.py#L670).

The guard adds a variant to stock_holds after its first rejected order. A repeated order for the same still-out-of-stock variant no longer satisfies the guard and can reach the environment.

Development response: Make stock eligibility an invariant checked on every order. Clear a rejection only after a newer verified observation establishes stock and all other requirements.

Conditional counterexample: A cart event reports stock=false. The model repeats the identical order after the first warning, and the wrapper permits it without any intervening stock recovery.

### 2. Justification evidence validates substrings without binding fields or variants (high)

Review method: manual_static_review.

Evidence: [_Episode._unsupported_claims, line 533](agent.py#L533); [_Episode._unsupported_claims, line 540](agent.py#L540); [_Episode._unsupported_claims, line 556](agent.py#L556).

Claim values are searched as substrings in accumulated product evidence. A value from the wrong field, an earlier stock state, or another SKU can pass; the check does not establish a current field/value fact for the chosen variant.

Development response: Index evidence by product, SKU, semantic field and observation sequence. Require exact typed matches and invalidate superseded price/stock evidence.

Conditional counterexample: An earlier observation contains in_stock=true or a number 60 in an unrelated measurement. A later false-stock claim or requested refresh_rate=60 can pass the string-presence check using that unrelated evidence.

### 3. First clarification after discovery is suppressed even when essential (medium)

Review method: manual_static_review.

Evidence: [_Episode.run, line 650](agent.py#L650); [_Episode.run, line 659](agent.py#L659); [_Episode.run, line 662](agent.py#L662).

Once a search/view has appeared, the wrapper suppresses the first outgoing message unless the shopper has an open question. This also catches a valid question that the agent itself needs to ask; the model must repeat it to proceed.

Development response: Distinguish clarification questions from progress reports using the message content and unresolved constraint state. Enforce the actual question budget while allowing useful questions immediately.

Conditional counterexample: Inspection reveals that a needed compatibility value is missing. The first question to the shopper is withheld as a possible progress message, delaying discovery and risking a rushed choice under a short budget.

### 4. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [_MAX_OBSERVATION_CHARS = 7000, line 37](agent.py#L37); [_OLD_OBSERVATION_CHARS = 1200, line 330](agent.py#L330).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 5. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/kimi-k2.6, line 30](agent.py#L30); [deepseek/deepseek-v3.2, line 30](agent.py#L30); [moonshotai/Kimi-K2.6-TEE, line 31](agent.py#L31); [deepseek-ai/DeepSeek-V3.2-TEE, line 31](agent.py#L31).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
