# shot-iron4 — version 1

Version: `06aac237-ef91-7efb-8000-ab29549ab77f`. SHA-256: `1b94b87a451a6d8c6f3d68ad67008acfbb1e3063725a8b8e4171f9002ea0c0c9`.

Competition scope: suite 142: ORO Bench 2/3: six named task families (TF4 absent in public roster).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 862 lines, 50 function/method definitions and 6 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 846](agent.py#L846).

Class structure: [AttemptSchedule](agent.py#L80), [ToolInventory](agent.py#L273), [_Inference](agent.py#L359), [ContextMetrics](agent.py#L437), [Episode](agent.py#L493), [SessionJournal](agent.py#L790).

Observed service route literals: `/environment/call` (line 581), `/inference/chat/completions` (line 415).

Observed model literals: `Qwen/Qwen3.5-397B-A17B-TEE` (line 40), `deepseek-ai/DeepSeek-V3.2-TEE` (line 41).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [_TITLE_CHARS = 160, line 54](agent.py#L54); [_OBSERVATION_CHARS = 7000, line 55](agent.py#L55); [_TRANSCRIPT_CHARS = 45000, line 63](agent.py#L63).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [Qwen/Qwen3.5-397B-A17B-TEE, line 40](agent.py#L40); [deepseek-ai/DeepSeek-V3.2-TEE, line 41](agent.py#L41).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 851](agent.py#L851).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
