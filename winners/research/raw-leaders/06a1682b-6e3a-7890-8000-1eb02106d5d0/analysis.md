# snowangel — version 1

Version: `06a1682b-6e3a-7890-8000-1eb02106d5d0`. SHA-256: `9c1e3d982efa2b825a51ee23b5dfa5d3d4110961ed9327c86dbb90d020c4b3d3`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,600 lines, 256 function/method definitions and 23 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7599](agent.py#L7599).

Class structure: [SnowangelModelCatalog](agent.py#L80), [SnowangelInferenceMatrix](agent.py#L134), [AuroraIngressProbe](agent.py#L173), [AuroraTelemetryLattice](agent.py#L181), [_AgentSettings](agent.py#L296), [_CallThrottle](agent.py#L458), [_MonitoredClient](agent.py#L596), [SnowangelOpenRouterProfile](agent.py#L677), [SnowangelInferenceSession](agent.py#L696), [SnowangelToolGateway](agent.py#L749), [SnowangelSearchTransport](agent.py#L759), [SnowangelCatalogProbe](agent.py#L769), [SnowangelListingSanitizer](agent.py#L811), [AuroraRegexWorkbench](agent.py#L3812), [AuroraParseBroker](agent.py#L3829), [_ShopOutcome](agent.py#L4119) (first 16 classes).

Observed service route literals: `/search/find_product` (line 300), `/search/view_product_information` (line 1062), `/inference/chat/completions` (line 3786).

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

Evidence: [_invoke_tool, line 842](agent.py#L842); [acquire, line 489](agent.py#L489); [chat_completion, line 724](agent.py#L724); [_invoke_tool, line 856](agent.py#L856).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_try_score, line 1777](agent.py#L1777); [_top_alternatives, line 1939](agent.py#L1939); [_explain_single, line 4359](agent.py#L4359); [chat_completion, line 739](agent.py#L739); [_explain_multi, line 4429](agent.py#L4429).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 300](agent.py#L300); [/search/view_product_information, line 1062](agent.py#L1062).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_overlap, line 1226](agent.py#L1226); [_case_attr_overlap, line 1241](agent.py#L1241); [_probe_range, line 2396](agent.py#L2396); [_probe_price_range, line 2403](agent.py#L2403); [_probe_shop_range, line 2431](agent.py#L2431); [_probe_time_ok, line 3938](agent.py#L3938); [_verification_probe, line 5329](agent.py#L5329); [probe_payload, line 187](agent.py#L187).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
