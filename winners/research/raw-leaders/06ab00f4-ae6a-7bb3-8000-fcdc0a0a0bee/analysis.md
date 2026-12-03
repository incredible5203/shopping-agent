# love — version 11

Version: `06ab00f4-ae6a-7bb3-8000-fcdc0a0a0bee`. SHA-256: `54cf2d3e796e486dff9b9a49ab3851a4e03cdaf4b08ce37c2941414b78a081cd`.

Competition scope: suite 142: ORO Bench 2/3: six named task families (TF4 absent in public roster).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 1,526 lines, 89 function/method definitions and 2 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1513](agent.py#L1513).

Class structure: [Pending](agent.py#L407), [Shopper](agent.py#L441).

Observed service route literals: `/inference/chat/completions` (line 418), `/environment/call` (line 716).

Observed model literals: `z-ai/glm-5.2` (line 16), `openai/gpt-oss-120b` (line 16), `moonshotai/kimi-k2.6` (line 16), `openai/gpt-oss-120b-TEE` (line 17), `moonshotai/Kimi-K2.6-TEE` (line 17).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 16](agent.py#L16); [openai/gpt-oss-120b, line 16](agent.py#L16); [moonshotai/kimi-k2.6, line 16](agent.py#L16); [openai/gpt-oss-120b-TEE, line 17](agent.py#L17); [moonshotai/Kimi-K2.6-TEE, line 17](agent.py#L17).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [send, line 719](agent.py#L719).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [last_resort, line 1509](agent.py#L1509); [last_resort, line 1501](agent.py#L1501); [agent_main, line 1521](agent.py#L1521).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
