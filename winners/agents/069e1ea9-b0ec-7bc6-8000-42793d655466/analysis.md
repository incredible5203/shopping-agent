# twin — version 1

Version: `069e1ea9-b0ec-7bc6-8000-42793d655466`. SHA-256: `c931b9a4f61caf4f03982ebf3f45f93c4c112201fe7ff0185b63f44619e7c261`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 1,795 lines, 58 function/method definitions and 11 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1794](agent.py#L1794).

Class structure: [_RateLimiter](agent.py#L30), [_ToolCaller](agent.py#L72), [_OroSearchApi](agent.py#L110), [_ProductDetailsCache](agent.py#L120), [_Text](agent.py#L149), [_SearchParams](agent.py#L169), [_Scoring](agent.py#L302), [_QueryParser](agent.py#L447), [_LLMJudge](agent.py#L583), [_Reasoning](agent.py#L719), [_SearchEngine](agent.py#L749).

Observed service route literals: `/inference/chat/completions` (line 492), `/search/find_product` (line 827), `/search/view_product_information` (line 136).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 180), `openai/gpt-oss-120b-TEE` (line 183), `deepseek-ai/DeepSeek-V3.1-TEE` (line 184).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 180](agent.py#L180); [openai/gpt-oss-120b-TEE, line 183](agent.py#L183); [deepseek-ai/DeepSeek-V3.1-TEE, line 184](agent.py#L184).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [wait, line 69](agent.py#L69); [call, line 89](agent.py#L89); [call, line 107](agent.py#L107).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 827](agent.py#L827); [/search/view_product_information, line 136](agent.py#L136).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
