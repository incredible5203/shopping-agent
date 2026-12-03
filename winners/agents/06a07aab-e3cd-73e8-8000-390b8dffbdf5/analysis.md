# Adrien — version 3

Version: `06a07aab-e3cd-73e8-8000-390b8dffbdf5`. SHA-256: `6231a61e708c0e5085c32addb2ef53f8879457c2e4f1fbf8fc20322756e5ee08`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,724 lines, 267 function/method definitions and 19 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6710](agent.py#L6710).

Class structure: [_InferenceModelRegistry](agent.py#L30), [_AclTraceBuffer](agent.py#L276), [_RateLimiter](agent.py#L404), [_TracedProxy](agent.py#L471), [_ShopResult](agent.py#L3625), [_PipeCtx](agent.py#L3635), [_OpenRouterTable](agent.py#L33), [_ChutesTable](agent.py#L45), [_DelayPlanner](agent.py#L407), [_BudgetRemaining](agent.py#L536), [_ToolCallExecutor](agent.py#L556), [_ServicePath](agent.py#L613), [_FindProductFlow](agent.py#L742), [_CommaPrices](agent.py#L800), [_DiscountFromTotal](agent.py#L812), [_ParsedShaper](agent.py#L3426) (first 16 classes).

Observed service route literals: `/search/find_product` (line 149), `/search/view_product_information` (line 885), `/inference/chat/completions` (line 3471).

Observed model literals: `deepseek/deepseek-v3.2` (line 35), `google/gemma-4-31b-it` (line 37), `deepseek/deepseek-chat-v3.1` (line 39), `deepseek-ai/DeepSeek-V3.1-TEE` (line 47), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 49), `google/gemma-4-31B-turbo-TEE` (line 50).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 35](agent.py#L35); [google/gemma-4-31b-it, line 37](agent.py#L37); [deepseek/deepseek-chat-v3.1, line 39](agent.py#L39); [deepseek-ai/DeepSeek-V3.1-TEE, line 47](agent.py#L47); [deepseek-ai/DeepSeek-V3-0324-TEE, line 49](agent.py#L49); [google/gemma-4-31B-turbo-TEE, line 50](agent.py#L50).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 460](agent.py#L460); [_sleep_backoff, line 574](agent.py#L574); [_respect_gap, line 566](agent.py#L566).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_safe_score, line 1599](agent.py#L1599); [_m_top_alternatives_for_narration, line 1761](agent.py#L1761); [_pipe_weigh_single, line 3851](agent.py#L3851); [_pipe_weigh_multi, line 3921](agent.py#L3921).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 149](agent.py#L149); [/search/view_product_information, line 885](agent.py#L885).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_score, line 1049](agent.py#L1049); [_case_attr_score, line 1064](agent.py#L1064); [_probe_edges, line 2218](agent.py#L2218); [_probe_edges_base, line 2225](agent.py#L2225); [_probe_edges_shop, line 2253](agent.py#L2253); [_attr_coverage, line 3520](agent.py#L3520); [_product_probe_time_ok, line 3553](agent.py#L3553); [_product_verification_probe, line 4821](agent.py#L4821).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
