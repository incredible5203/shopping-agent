# K.MBAPPE — version 11

Version: `06ad65e2-9cd3-74bf-8000-48119890cc69`. SHA-256: `52562771289cc6ba75c937e2e43f198d0404f6b4873789d70659c25558b8a758`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,924 lines, 584 function/method definitions and 17 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7910](agent.py#L7910).

Class structure: [Engine](agent.py#L42), [Text](agent.py#L67), [Clock](agent.py#L323), [Schema](agent.py#L352), [ModelSeat](agent.py#L362), [Part](agent.py#L371), [ModelDesk](agent.py#L378), [StoreSession](agent.py#L655), [Catalog](agent.py#L733), [Order](agent.py#L845), [Reader](agent.py#L1090), [SearchPlanner](agent.py#L2014), [Interviewer](agent.py#L2785), [Matcher](agent.py#L3616), [Sieve](agent.py#L4575), [Judge](agent.py#L5606) (first 16 classes).

Observed service route literals: `/environment/call` (line 434), `/inference/chat/completions` (line 484).

Observed model literals: `z-ai/glm-5.2` (line 52), `openai/gpt-6-luna` (line 55), `z-ai/glm-5.3-flash` (line 56), `z-ai/glm-5.3` (line 57), `qwen/qwen3.8-27b` (line 59).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 52](agent.py#L52); [openai/gpt-6-luna, line 55](agent.py#L55); [z-ai/glm-5.3-flash, line 56](agent.py#L56); [z-ai/glm-5.3, line 57](agent.py#L57); [qwen/qwen3.8-27b, line 59](agent.py#L59).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [shopper_words, line 6011](agent.py#L6011).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 3. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [aim_question, line 2808](agent.py#L2808); [use_question, line 2921](agent.py#L2921); [book_question, line 2944](agent.py#L2944); [next_question, line 2950](agent.py#L2950); [question_now, line 3451](agent.py#L3451); [question_taken, line 3496](agent.py#L3496); [rank_question, line 5944](agent.py#L5944); [questions_settled, line 6371](agent.py#L6371).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
