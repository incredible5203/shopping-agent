# fusion-v2 — version 1

Version: `06ab5430-0750-75de-8000-ebbccdef52c2`. SHA-256: `eaf34924ffdfd174f16eb355fadbbb03bd8df76e119bdd5ef0bda7538aefa0fb`.

Competition scope: suite 144: ORO Bench 2/3: six named task families (TF4 absent in public roster).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 1,856 lines, 111 function/method definitions and 2 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1843](agent.py#L1843).

Class structure: [_Call](agent.py#L470), [Episode](agent.py#L523).

Observed service route literals: `/inference/chat/completions` (line 480), `/environment/call` (line 597).

Observed model literals: `z-ai/glm-5.2` (line 13), `moonshotai/kimi-k2.6` (line 13), `openai/gpt-oss-120b` (line 13), `moonshotai/Kimi-K2.6-TEE` (line 14), `openai/gpt-oss-120b-TEE` (line 14).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [OBSERVATION_CHARS = 5200, line 25](agent.py#L25); [STALE_OBSERVATION_CHARS = 420, line 26](agent.py#L26); [TRIM_ABOVE_CHARS = 40000, line 28](agent.py#L28); [TRIM_AGAIN_CHARS = 24000, line 29](agent.py#L29).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 13](agent.py#L13); [moonshotai/kimi-k2.6, line 13](agent.py#L13); [openai/gpt-oss-120b, line 13](agent.py#L13); [moonshotai/Kimi-K2.6-TEE, line 14](agent.py#L14); [openai/gpt-oss-120b-TEE, line 14](agent.py#L14).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [think, line 519](agent.py#L519).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 4. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 1850](agent.py#L1850).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
