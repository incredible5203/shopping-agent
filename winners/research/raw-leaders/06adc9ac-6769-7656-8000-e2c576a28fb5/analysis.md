# active_v2 — version 1

Version: `06adc9ac-6769-7656-8000-e2c576a28fb5`. SHA-256: `edfaf519a745b0a6709a55916d3d6c648343ddd91b0b00a8ab369d57d375c898`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 1,861 lines, 134 function/method definitions and 23 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1847](agent.py#L1847).

Class structure: [Models](agent.py#L11), [Limits](agent.py#L19), [Patterns](agent.py#L32), [Prompts](agent.py#L52), [Notes](agent.py#L155), [Text](agent.py#L201), [Rows](agent.py#L271), [SchemaValidator](agent.py#L328), [Clock](agent.py#L478), [Session](agent.py#L492), [Journal](agent.py#L507), [Gateway](agent.py#L517), [Toolbox](agent.py#L609), [Records](agent.py#L741), [SearchBook](agent.py#L844), [CartTracker](agent.py#L982) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 560), `/environment/call` (line 580).

Observed model literals: `anthropic/claude-haiku-5.5` (line 12), `openai/gpt-6-luna` (line 13), `anthropic/claude-sonnet-5.5` (line 14).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 12](agent.py#L12); [openai/gpt-6-luna, line 13](agent.py#L13); [anthropic/claude-sonnet-5.5, line 14](agent.py#L14).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [plan_questions, line 1121](agent.py#L1121).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
