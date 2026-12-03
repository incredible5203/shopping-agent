# SPACE — version 4

Version: `06ac5353-2c04-711e-8000-ea520df4eed9`. SHA-256: `b3aa327336acce4a9fcaaabdcf9b4e7880e267bfb0af36ec7b1ef8bf1fcb28c8`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 3,388 lines, 145 function/method definitions and 1 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 3378](agent.py#L3378).

Class structure: [EvidenceAgent](agent.py#L595).

Observed service route literals: `/environment/call` (line 678), `/inference/chat/completions` (line 768).

Observed model literals: `Qwen/Qwen3.5-397B-A17B-TEE` (line 89), `moonshotai/Kimi-K2.6-TEE` (line 91), `qwen/qwen3.5-397b-a17b` (line 92), `moonshotai/kimi-k2.6` (line 93).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [USE_QUESTION_CHARS = 200, line 116](agent.py#L116); [VALUE_CHARS = 48, line 125](agent.py#L125); [TITLE_CHARS = 110, line 126](agent.py#L126).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [Qwen/Qwen3.5-397B-A17B-TEE, line 89](agent.py#L89); [moonshotai/Kimi-K2.6-TEE, line 91](agent.py#L91); [qwen/qwen3.5-397b-a17b, line 92](agent.py#L92); [moonshotai/kimi-k2.6, line 93](agent.py#L93).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [use_question, line 1020](agent.py#L1020); [attribute_question, line 1056](agent.py#L1056); [plan_attributes, line 3272](agent.py#L3272).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
