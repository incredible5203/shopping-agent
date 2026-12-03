# Snotra — version 1

Version: `06aca810-654d-751b-8000-244c3a719a4c`. SHA-256: `c2c88551f424567abdd6aee0d760fd0ab2a8bb7c3c4a546384587025faaab438`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,168 lines, 227 function/method definitions and 10 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4148](agent.py#L4148).

Class structure: [ModelGateway](agent.py#L459), [ShopChannel](agent.py#L566), [EpisodeCore](agent.py#L718), [Searching](agent.py#L938), [Hearing](agent.py#L1271), [Questioning](agent.py#L1556), [Grading](agent.py#L2389), [Choosing](agent.py#L2865), [Closing](agent.py#L3466), [ShopperEpisode](agent.py#L3859).

Observed service route literals: `/environment/call` (line 613), `/inference/chat/completions` (line 488).

Observed model literals: `openai/gpt-6-luna` (line 14), `moonshotai/Kimi-K2.6-TEE` (line 11), `z-ai/glm-5.2` (line 11), `moonshotai/kimi-k2.6` (line 11).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [openai/gpt-6-luna, line 14](agent.py#L14); [moonshotai/Kimi-K2.6-TEE, line 11](agent.py#L11); [z-ai/glm-5.2, line 11](agent.py#L11); [moonshotai/kimi-k2.6, line 11](agent.py#L11).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [variant_probe_searches, line 1103](agent.py#L1103); [question_limit, line 1569](agent.py#L1569); [clean_attribute, line 1645](agent.py#L1645); [fact_attribute, line 1701](agent.py#L1701); [shelf_attribute_rank, line 1735](agent.py#L1735); [amount_attribute, line 1905](agent.py#L1905); [question_text, line 1987](agent.py#L1987); [purpose_question, line 2079](agent.py#L2079).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
