# ten — version 2

Version: `069e236d-47a1-720c-8000-f5b7e4a604f2`. SHA-256: `edf4e12912e842863fac2c01ffbb6ec7c5b41b585c191110a833d54d6bb520bd`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 1,778 lines, 51 function/method definitions and 6 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1715](agent.py#L1715).

Class structure: [RateLimiter](agent.py#L355), [ToolInvoker](agent.py#L383), [DataClient](agent.py#L405), [LlmClient](agent.py#L415), [DetailCache](agent.py#L431), [Voucher](agent.py#L854).

Observed service route literals: `/search/find_product` (line 497), `/inference/chat/completions` (line 428), `/search/view_product_information` (line 450).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 42), `openai/gpt-oss-120b-TEE` (line 46), `deepseek-ai/DeepSeek-V3.1-TEE` (line 48).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 42](agent.py#L42); [openai/gpt-oss-120b-TEE, line 46](agent.py#L46); [deepseek-ai/DeepSeek-V3.1-TEE, line 48](agent.py#L48).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [await_slot, line 380](agent.py#L380); [call, line 390](agent.py#L390); [call, line 402](agent.py#L402).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 497](agent.py#L497); [/search/view_product_information, line 450](agent.py#L450).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
