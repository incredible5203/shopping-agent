# tot — version 4

Version: `069eec7a-3471-727a-8000-e2df7af040f2`. SHA-256: `5a2911d874b9344d842de6eeeb18848f64091ea4d61b7e58eaf4dcf218816ebc`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 3,465 lines, 88 function/method definitions and 5 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 3464](agent.py#L3464).

Class structure: [TokenBudgetCoordinator](agent.py#L62), [ToolDispatcher](agent.py#L114), [RelevanceEvaluator](agent.py#L352), [ProductScorer](agent.py#L1155), [ShoppingAgentPipeline](agent.py#L2446).

Observed service route literals: `/search/find_product` (line 44), `/search/view_product_information` (line 45), `/inference/chat/completions` (line 1941).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 154), `openai/gpt-oss-120b-TEE` (line 157), `moonshotai/Kimi-K2.5-TEE` (line 163).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 154](agent.py#L154); [openai/gpt-oss-120b-TEE, line 157](agent.py#L157); [moonshotai/Kimi-K2.5-TEE, line 163](agent.py#L163).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [wait_for_slot, line 100](agent.py#L100); [execute, line 126](agent.py#L126); [execute, line 144](agent.py#L144).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 44](agent.py#L44); [/search/view_product_information, line 45](agent.py#L45).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 4. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_scan_product_attributes, line 1426](agent.py#L1426).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
