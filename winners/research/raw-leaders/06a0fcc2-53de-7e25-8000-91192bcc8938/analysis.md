# captain — version 3

Version: `06a0fcc2-53de-7e25-8000-91192bcc8938`. SHA-256: `c547545e3c1181f7cb6d689b8298698c1c9701338305edc9ff05d9a06d7b624c`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,984 lines, 315 function/method definitions and 26 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7970](agent.py#L7970).

Class structure: [CaptainModelCatalog](agent.py#L107), [_WorkbenchConfig](agent.py#L227), [_RateLimiter](agent.py#L492), [_TracedProxy](agent.py#L548), [_ShopResult](agent.py#L3987), [_PipeCtx](agent.py#L3997), [_SingleProductOrchestrator](agent.py#L5293), [CaptainParsedView](agent.py#L7387), [CaptainPhaseMark](agent.py#L7415), [CaptainPhaseTrace](agent.py#L7430), [CaptainChainLibrary](agent.py#L7469), [CaptainToolJournal](agent.py#L7511), [CaptainToolBridge](agent.py#L7552), [CaptainApiThrottle](agent.py#L7606), [CaptainLexiconGate](agent.py#L7630), [CaptainScalarHub](agent.py#L7653) (first 16 classes).

Observed service route literals: `/search/find_product` (line 231), `/inference/chat/completions` (line 1361), `/search/view_product_information` (line 923).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 31), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 33), `google/gemma-4-31B-turbo-TEE` (line 34), `deepseek/deepseek-v3.2` (line 42), `google/gemma-4-31b-it` (line 44), `deepseek/deepseek-chat-v3.1` (line 46), `deepseek/deepseek-chat-v3-0324` (line 126).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 31](agent.py#L31); [deepseek-ai/DeepSeek-V3-0324-TEE, line 33](agent.py#L33); [google/gemma-4-31B-turbo-TEE, line 34](agent.py#L34); [deepseek/deepseek-v3.2, line 42](agent.py#L42); [google/gemma-4-31b-it, line 44](agent.py#L44); [deepseek/deepseek-chat-v3.1, line 46](agent.py#L46); [deepseek/deepseek-chat-v3-0324, line 126](agent.py#L126).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_api_retry_backoff_sleep, line 694](agent.py#L694); [_api_gap_sleep_if_needed, line 677](agent.py#L677); [acquire, line 523](agent.py#L523); [acquire, line 7627](agent.py#L7627); [invoke, line 7600](agent.py#L7600).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_safe_score, line 1788](agent.py#L1788); [_m_top_alternatives_for_narration, line 1958](agent.py#L1958); [_pipe_weigh_single, line 4198](agent.py#L4198); [_pipe_weigh_multi, line 4268](agent.py#L4268); [maybe_parse, line 7695](agent.py#L7695).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 231](agent.py#L231); [/search/view_product_information, line 923](agent.py#L923).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_score, line 1094](agent.py#L1094); [_case_attr_score, line 1109](agent.py#L1109); [_bc_bounded_attributes, line 1301](agent.py#L1301); [_probe_edges, line 2415](agent.py#L2415); [_probe_edges_base, line 2422](agent.py#L2422); [_probe_edges_shop, line 2450](agent.py#L2450); [_attr_coverage, line 3882](agent.py#L3882); [_product_probe_time_ok, line 3915](agent.py#L3915).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
