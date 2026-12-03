# EarthShaker — version 1

Version: `06ad251c-f91b-7b25-8000-0b225108ddc7`. SHA-256: `fde25bf5ced7677ae27352ddabb2babd22ccbafbc9173948db55ba0fe5b573ad`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,451 lines, 297 function/method definitions and 4 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 5438](agent.py#L5438).

Class structure: [Glossary](agent.py#L202), [Reader](agent.py#L686), [Counter](agent.py#L818), [Errand](agent.py#L926).

Observed service route literals: `/environment/call` (line 860), `/inference/chat/completions` (line 718).

Observed model literals: `anthropic/claude-sonnet-5.5` (line 22), `openai/gpt-6-sol` (line 22), `anthropic/claude-haiku-5.5` (line 22), `google/gemini-3.8-flash` (line 23), `z-ai/glm-5.3` (line 23), `qwen/qwen3.8-flash` (line 23), `z-ai/glm-5.2` (line 23).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-sonnet-5.5, line 22](agent.py#L22); [openai/gpt-6-sol, line 22](agent.py#L22); [anthropic/claude-haiku-5.5, line 22](agent.py#L22); [google/gemini-3.8-flash, line 23](agent.py#L23); [z-ai/glm-5.3, line 23](agent.py#L23); [qwen/qwen3.8-flash, line 23](agent.py#L23); [z-ai/glm-5.2, line 23](agent.py#L23).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [explore_more, line 4612](agent.py#L4612).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 3. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [next_question, line 1471](agent.py#L1471); [closing_question, line 1900](agent.py#L1900).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
