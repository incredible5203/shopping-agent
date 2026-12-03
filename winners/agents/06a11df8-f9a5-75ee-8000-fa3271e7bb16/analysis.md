# Admin — version 1

Version: `06a11df8-f9a5-75ee-8000-fa3271e7bb16`. SHA-256: `e17e477d6af0b35c9e438ee4545f87079af90c97b274cc84839cbc91712b7588`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,942 lines, 275 function/method definitions and 19 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6940](agent.py#L6940).

Class structure: [_RateLimiter](agent.py#L354), [_TracedProxy](agent.py#L411), [_RetryDirective](agent.py#L641), [_CallTallyEntry](agent.py#L661), [_DomainNormalizer](agent.py#L679), [_IdentifierLedger](agent.py#L715), [_ModelProvisioning](agent.py#L765), [_BackoffStrategy](agent.py#L803), [_SkuPanel](agent.py#L1036), [_CandidateSignal](agent.py#L1252), [_HeuristicVault](agent.py#L1265), [_SearchKnobs](agent.py#L2060), [_SearchOrchestrator](agent.py#L2294), [_PriceBand](agent.py#L2462), [_PriceCartographer](agent.py#L2491), [_ShopResult](agent.py#L3863) (first 16 classes).

Observed service route literals: `/search/find_product` (line 138), `/search/view_product_information` (line 946), `/inference/chat/completions` (line 3785).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 31), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 33), `google/gemma-4-31B-turbo-TEE` (line 34), `deepseek/deepseek-v3.2` (line 42), `google/gemma-4-31b-it` (line 44), `deepseek/deepseek-chat-v3.1` (line 46).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 31](agent.py#L31); [deepseek-ai/DeepSeek-V3-0324-TEE, line 33](agent.py#L33); [google/gemma-4-31B-turbo-TEE, line 34](agent.py#L34); [deepseek/deepseek-v3.2, line 42](agent.py#L42); [google/gemma-4-31b-it, line 44](agent.py#L44); [deepseek/deepseek-chat-v3.1, line 46](agent.py#L46).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_enforce_min_gap, line 480](agent.py#L480); [acquire, line 396](agent.py#L396); [_call_api, line 509](agent.py#L509).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_safe_score, line 1797](agent.py#L1797); [_m_top_alternatives_for_narration, line 1959](agent.py#L1959); [_pipe_weigh_single, line 4101](agent.py#L4101); [_pipe_weigh_multi, line 4171](agent.py#L4171).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 138](agent.py#L138); [/search/view_product_information, line 946](agent.py#L946).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_score, line 1162](agent.py#L1162); [_case_attr_score, line 1177](agent.py#L1177); [_probe_edges, line 2611](agent.py#L2611); [_probe_edges_base, line 2618](agent.py#L2618); [_probe_edges_shop, line 2646](agent.py#L2646); [_attr_coverage, line 3831](agent.py#L3831); [_product_verification_probe, line 5071](agent.py#L5071); [__getattr__, line 418](agent.py#L418).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
