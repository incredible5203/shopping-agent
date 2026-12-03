# favourite — version 1

Version: `069e6519-bc0f-70e2-8000-1f164f5c1954`. SHA-256: `c667fc3ba8089bdd2d54177a1a3645ea51237dad7362e88327d7f69b207e102d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 3,197 lines, 74 function/method definitions and 0 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 3130](agent.py#L3130).

Observed service route literals: `/search/find_product` (line 420), `/inference/chat/completions` (line 1171), `/search/view_product_information` (line 766).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 72), `openai/gpt-oss-120b-TEE` (line 75), `deepseek-ai/DeepSeek-V3.1-TEE` (line 76).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 72](agent.py#L72); [openai/gpt-oss-120b-TEE, line 75](agent.py#L75); [deepseek-ai/DeepSeek-V3.1-TEE, line 76](agent.py#L76).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_wait_for_oro_request_slot, line 317](agent.py#L317); [safe_tool_call, line 374](agent.py#L374); [_inference_post, line 326](agent.py#L326); [safe_tool_call, line 392](agent.py#L392).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 420](agent.py#L420); [/search/view_product_information, line 766](agent.py#L766).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
