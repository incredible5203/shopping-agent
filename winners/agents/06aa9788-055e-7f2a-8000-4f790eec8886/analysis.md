# cartwright — version 1

Version: `06aa9788-055e-7f2a-8000-4f790eec8886`. SHA-256: `09d96bce70c00c70c9f96ff97ab14c1eb08a67363c09c074db3b7ac3f197e4dd`.

Competition scope: suite 142: ORO Bench 2/3: six named task families (TF4 absent in public roster).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 603 lines, 27 function/method definitions and 1 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 596](agent.py#L596).

Class structure: [Agent](agent.py#L236).

Observed service route literals: `/inference/chat/completions` (line 312), `/environment/call` (line 357).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 26), `deepseek-ai/DeepSeek-V3.2-TEE` (line 27), `z-ai/glm-5.2` (line 30), `moonshotai/kimi-k2.6` (line 31), `deepseek/deepseek-v3.2` (line 32).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Constructor discards the original shopper budget before fallback uses it (high)

Review method: manual_static_review.

Evidence: [Agent.__init__, line 250](agent.py#L250); [Agent.__init__, line 266](agent.py#L266); [Agent._fallback_candidates, line 515](agent.py#L515).

The constructor parses budget_cap from the initial query and then assigns None to the same field. Unless a later shopper message repairs it, timeout fallback treats any cart price as budget-eligible.

Development response: Initialize each constraint once, preserve the parsed initial cap, and use a validated typed constraint ledger for every normal and fallback order.

Conditional counterexample: Initial budget 100, cart price 120, no later shopper budget message, and the time/step threshold triggers fallback. The 120 item is admitted because budget_cap is None.

### 2. Optional justification is removed even when the shopper requested it (high)

Review method: manual_static_review.

Evidence: [Agent._order_args, line 463](agent.py#L463); [Agent._order_args, line 467](agent.py#L467); [Agent._act, line 391](agent.py#L391).

The wrapper removes justification whenever the JSON schema does not list it as required. A task may state a procedural requirement in the shopper's request while leaving the tool argument optional, so this transformation can erase a correct model-provided explanation.

Development response: Derive explanation obligations from both the request and tool contract. Preserve valid requested claims even when the schema makes the argument optional.

Conditional counterexample: The order schema accepts optional justification and the shopper asks for a trustworthy reason. The model supplies claims, but _act calls _order_args and drops the whole explanation before sending the order.

### 3. Timeout ordering bypasses the normal event-triggered recheck path (high)

Review method: manual_static_review.

Evidence: [Agent._fallback_order, line 519](agent.py#L519); [Agent._needs_recheck, line 548](agent.py#L548); [Agent.run, line 575](agent.py#L575); [Agent.run, line 584](agent.py#L584).

Normal model orders pass through _needs_recheck, but fallback directly calls _act. A market event after the latest inspection can therefore leave fallback ordering based on stale evidence; _fallback_candidates also permits absent stock and price observations.

Development response: Route every finish through one validation gate, including fallback. Reserve enough steps for a current inspection and decline or report failure when verification cannot be completed.

Conditional counterexample: The final carted variant was inspected before a price/stock event. At the next turn the fallback deadline is reached; it sends the order before the event-aware inspection path can run.

### 4. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [_OBS_CHARS = 7000, line 37](agent.py#L37); [_CONTEXT_CHARS = 220000, line 38](agent.py#L38).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 5. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 26](agent.py#L26); [deepseek-ai/DeepSeek-V3.2-TEE, line 27](agent.py#L27); [z-ai/glm-5.2, line 30](agent.py#L30); [moonshotai/kimi-k2.6, line 31](agent.py#L31); [deepseek/deepseek-v3.2, line 32](agent.py#L32).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 6. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_send, line 362](agent.py#L362).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 7. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_conform, line 100](agent.py#L100); [agent_main, line 599](agent.py#L599); [_stated_budget, line 227](agent.py#L227); [_infer, line 317](agent.py#L317).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
