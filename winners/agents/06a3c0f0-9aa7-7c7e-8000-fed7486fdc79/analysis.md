# oro_hero — version 3

Version: `06a3c0f0-9aa7-7c7e-8000-fed7486fdc79`. SHA-256: `e8c94f059c7187bcb29a587f7a898fc54941ccdf2dbd55cd9374e1966d9a3fe3`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,838 lines, 562 function/method definitions and 63 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1359](agent.py#L1359).

Class structure: [_BackendModelRegistry](agent.py#L22), [_ProxyCallLedger](agent.py#L468), [_RequestThrottle](agent.py#L561), [_AuditedProxyClient](agent.py#L624), [_PriceBoundsFacade](agent.py#L873), [_ModelChainResolver](agent.py#L1050), [_HeuristicScoringKernel](agent.py#L1079), [_ReasonGroundingSuite](agent.py#L1263), [_MerchantResolutionBundle](agent.py#L1343), [_AgentRunContext](agent.py#L1352), [ParsingOps](agent.py#L1385), [ScoringOps](agent.py#L1747), [RetrievalOps](agent.py#L2208), [PlanningOps](agent.py#L2724), [OutputOps](agent.py#L3672), [ValidationOps](agent.py#L3890) (first 16 classes).

Observed service route literals: `/search/find_product` (line 317), `/inference/chat/completions` (line 728), `/search/view_product_information` (line 9775).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 8738), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 8740), `google/gemma-4-31B-turbo-TEE` (line 8741), `deepseek/deepseek-v3.2` (line 8749), `google/gemma-4-31b-it` (line 8751), `deepseek/deepseek-chat-v3.1` (line 8753), `z-ai/glm-5.1` (line 29).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 8738](agent.py#L8738); [deepseek-ai/DeepSeek-V3-0324-TEE, line 8740](agent.py#L8740); [google/gemma-4-31B-turbo-TEE, line 8741](agent.py#L8741); [deepseek/deepseek-v3.2, line 8749](agent.py#L8749); [google/gemma-4-31b-it, line 8751](agent.py#L8751); [deepseek/deepseek-chat-v3.1, line 8753](agent.py#L8753); [z-ai/glm-5.1, line 29](agent.py#L29).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 616](agent.py#L616); [acquire, line 9150](agent.py#L9150); [call_api, line 9713](agent.py#L9713); [_sleep_backoff, line 7309](agent.py#L7309); [_respect_gap, line 7305](agent.py#L7305); [call_api, line 9725](agent.py#L9725).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_aside_model_pick, line 743](agent.py#L743); [_jasper_m_top_alternatives_for_narration, line 10463](agent.py#L10463); [_jasper_pipe_weigh_single, line 11184](agent.py#L11184); [_guarded_heuristic_score, line 1906](agent.py#L1906); [_session_complete_single_product, line 5572](agent.py#L5572); [_runner_up_lines, line 7687](agent.py#L7687); [safe_score, line 9428](agent.py#L9428); [enrich_listings, line 9810](agent.py#L9810).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 317](agent.py#L317); [/search/view_product_information, line 9775](agent.py#L9775).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_jasper_product_probe_time_ok, line 10990](agent.py#L10990); [_jasper_product_verification_probe, line 11238](agent.py#L11238); [_jasper_alt_keyword_probe_query, line 11309](agent.py#L11309); [__getattr__, line 630](agent.py#L630); [attribute_overlap_score, line 1166](agent.py#L1166); [case_sensitive_attr_score, line 1180](agent.py#L1180); [_case_sensitive_attr_score, line 1789](agent.py#L1789); [_within_probe_deadline, line 2614](agent.py#L2614).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
