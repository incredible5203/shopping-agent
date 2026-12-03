# pride — version 1

Version: `06a20b5b-79c5-76c6-8000-4f0bdfed2172`. SHA-256: `c8fcbd4491db73be6a446b94bd67fbedd35f9ebb64cb3e30c18a45a361c79960`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,639 lines, 212 function/method definitions and 8 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6637](agent.py#L6637).

Class structure: [_BsWorkbenchConfig](agent.py#L119), [_BsRateLimiter](agent.py#L352), [_BsTracedProxy](agent.py#L391), [_BsShopResult](agent.py#L3334), [_BsPipeCtx](agent.py#L3343), [BsSession](agent.py#L3376), [_BsSingleProductOrchestrator](agent.py#L4560), [_AbortPipeline](agent.py#L4562).

Observed service route literals: `/search/find_product` (line 123), `/search/view_product_information` (line 668), `/inference/chat/completions` (line 3201).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 29), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 31), `google/gemma-4-31B-turbo-TEE` (line 32), `deepseek/deepseek-v3.2` (line 40), `google/gemma-4-31b-it` (line 42), `deepseek/deepseek-chat-v3.1` (line 44).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 29](agent.py#L29); [deepseek-ai/DeepSeek-V3-0324-TEE, line 31](agent.py#L31); [google/gemma-4-31B-turbo-TEE, line 32](agent.py#L32); [deepseek/deepseek-v3.2, line 40](agent.py#L40); [google/gemma-4-31b-it, line 42](agent.py#L42); [deepseek/deepseek-chat-v3.1, line 44](agent.py#L44).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_bs_call_api, line 453](agent.py#L453); [acquire, line 382](agent.py#L382); [_bs_call_api, line 469](agent.py#L469).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_bs_safe_score, line 1340](agent.py#L1340); [_bs_m_top_alternatives_for_narration, line 1493](agent.py#L1493); [_bs_pipe_weigh_single, line 3535](agent.py#L3535); [_bs_pipe_weigh_multi, line 3604](agent.py#L3604).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 123](agent.py#L123); [/search/view_product_information, line 668](agent.py#L668).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_bs_attr_score, line 818](agent.py#L818); [_bs_case_attr_score, line 832](agent.py#L832); [_bs_probe_edges, line 1910](agent.py#L1910); [_bs_probe_edges_base, line 1917](agent.py#L1917); [_bs_probe_edges_shop, line 1945](agent.py#L1945); [_bs_attr_coverage, line 3241](agent.py#L3241); [_bs_product_probe_time_ok, line 3270](agent.py#L3270); [_bs_product_verification_probe, line 4451](agent.py#L4451).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
