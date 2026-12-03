# oh-ye — version 7

Version: `06aaebeb-e9f8-7cc2-8000-ae1a31740d1a`. SHA-256: `85f584b7f96cb033dd50891a18f64ca950444681c9b796471f14c6a31ec9fa62`.

Competition scope: suite 142: ORO Bench 2/3: six named task families (TF4 absent in public roster).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 987 lines, 48 function/method definitions and 5 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 978](agent.py#L978).

Class structure: [Pending](agent.py#L328), [_ReasonRecord](agent.py#L361), [_ReasonSchema](agent.py#L378), [_ReasonBridge](agent.py#L389), [Shopper](agent.py#L463).

Observed service route literals: `/inference/chat/completions` (line 339), `/environment/call` (line 609).

Observed model literals: `z-ai/glm-5.2` (line 38), `openai/gpt-oss-120b` (line 38), `moonshotai/kimi-k2.6` (line 38), `openai/gpt-oss-120b-TEE` (line 39), `moonshotai/Kimi-K2.6-TEE` (line 39).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 38](agent.py#L38); [openai/gpt-oss-120b, line 38](agent.py#L38); [moonshotai/kimi-k2.6, line 38](agent.py#L38); [openai/gpt-oss-120b-TEE, line 39](agent.py#L39); [moonshotai/Kimi-K2.6-TEE, line 39](agent.py#L39).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [send, line 612](agent.py#L612).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [last_resort, line 974](agent.py#L974).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
