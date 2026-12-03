# K.MBAPPE — version 10

Version: `06ad1127-7195-71b7-8000-835c551d0282`. SHA-256: `38fc63f459e3ce8a6a770e6b778fcc576e6e12fc6a5ecbec1627bce60b36c2b4`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,948 lines, 371 function/method definitions and 17 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 5934](agent.py#L5934).

Class structure: [Engine](agent.py#L54), [Text](agent.py#L77), [Clock](agent.py#L289), [Schema](agent.py#L314), [ModelSeat](agent.py#L323), [Part](agent.py#L331), [ModelDesk](agent.py#L338), [StoreSession](agent.py#L556), [Catalog](agent.py#L637), [Order](agent.py#L734), [Reader](agent.py#L962), [SearchPlanner](agent.py#L1610), [Interviewer](agent.py#L2277), [Matcher](agent.py#L2770), [Sieve](agent.py#L3431), [Judge](agent.py#L4276) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 376), `/environment/call` (line 626).

Observed model literals: `z-ai/glm-5.2` (line 63), `openai/gpt-6-luna` (line 66), `z-ai/glm-5.3-flash` (line 67), `google/gemini-3.8-flash` (line 68), `qwen/qwen3.8-27b` (line 69).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 63](agent.py#L63); [openai/gpt-6-luna, line 66](agent.py#L66); [z-ai/glm-5.3-flash, line 67](agent.py#L67); [google/gemini-3.8-flash, line 68](agent.py#L68); [qwen/qwen3.8-27b, line 69](agent.py#L69).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [shopper_words, line 4551](agent.py#L4551); [sweep, line 4882](agent.py#L4882); [cart_due, line 5126](agent.py#L5126); [run, line 5683](agent.py#L5683); [run, line 5689](agent.py#L5689); [run, line 5693](agent.py#L5693); [run, line 5697](agent.py#L5697); [run, line 5701](agent.py#L5701).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 3. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [next_question, line 2373](agent.py#L2373).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
