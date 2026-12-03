# MUSK — version 7

Version: `06a60b52-9217-7970-8000-1c34ca5f9201`. SHA-256: `c4265fd139381673369bdeb3611bfd313980ae468cd0ddae6369bb41eaa59a19`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,784 lines, 482 function/method definitions and 48 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 121](agent.py#L121).

Class structure: [burger_CatalogHttpScoringGateway](agent.py#L61), [asthma_DialogueSessionContext](agent.py#L152), [curious_QueryParsingCoordinator](agent.py#L158), [almost_DataUtils](agent.py#L404), [impact_SandboxToolInvoker](agent.py#L510), [Prompt](agent.py#L701), [fashion_WorkbenchConfig](agent.py#L1752), [direct_TraceManager](agent.py#L1796), [action_RateLimiter](agent.py#L1857), [Vocab](agent.py#L1889), [circle_TracedProxy](agent.py#L1972), [economy_InferenceEngine](agent.py#L1999), [income_ModelConfig](agent.py#L2092), [ExtTool](agent.py#L2107), [Challenge](agent.py#L2170), [JsonModel](agent.py#L2319) (first 16 classes).

Observed service route literals: `/search/find_product` (line 1756), `/inference/chat/completions` (line 595), `/search/view_product_information` (line 2115).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 2127), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 2127), `google/gemma-4-31B-turbo-TEE` (line 2127), `deepseek/deepseek-v3.2` (line 2128), `google/gemma-4-31b-it` (line 2128), `deepseek/deepseek-chat-v3.1` (line 2128), `moonshotai/Kimi-K2.6-TEE` (line 3362), `moonshotai/Kimi-K2.5-TEE` (line 3362), `deepseek-ai/DeepSeek-V3.2-TEE` (line 3363), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 3363), `Qwen/Qwen3.5-397B-A17B-TEE` (line 3364), `Qwen/Qwen3-32B-TEE` (line 3364).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 2127](agent.py#L2127); [deepseek-ai/DeepSeek-V3-0324-TEE, line 2127](agent.py#L2127); [google/gemma-4-31B-turbo-TEE, line 2127](agent.py#L2127); [deepseek/deepseek-v3.2, line 2128](agent.py#L2128); [google/gemma-4-31b-it, line 2128](agent.py#L2128); [deepseek/deepseek-chat-v3.1, line 2128](agent.py#L2128); [moonshotai/Kimi-K2.6-TEE, line 3362](agent.py#L3362); [moonshotai/Kimi-K2.5-TEE, line 3362](agent.py#L3362).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [charge_during_96f182, line 517](agent.py#L517); [bounce_cram_b147b9, line 1887](agent.py#L1887); [cruise_core_a07b86, line 2016](agent.py#L2016); [charge_during_96f182, line 529](agent.py#L529); [cruise_core_a07b86, line 2028](agent.py#L2028); [search, line 3448](agent.py#L3448); [view, line 3474](agent.py#L3474).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [essence_alt_quiet_probe, line 47](agent.py#L47); [captain_alt_model_choose, line 602](agent.py#L602); [flat_enrich_listings, line 2065](agent.py#L2065); [cruel_safe_score, line 2567](agent.py#L2567); [culture_wnd_pipe_weigh_multi, line 1715](agent.py#L1715); [promptfy_price, line 3665](agent.py#L3665); [fan_pipe_weigh_multi, line 5239](agent.py#L5239); [follow_flame_c522ad, line 6288](agent.py#L6288).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1756](agent.py#L1756); [/search/view_product_information, line 2115](agent.py#L2115).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [essence_alt_quiet_probe, line 41](agent.py#L41); [dial_alt_probe_product, line 625](agent.py#L625); [fame_alt_probe_shop, line 644](agent.py#L644); [example_alt_probe_voucher, line 1688](agent.py#L1688); [blast_attr_score, line 2202](agent.py#L2202); [elder_case_attr_score, line 2215](agent.py#L2215); [curtain_probe_edges, line 2981](agent.py#L2981); [because_probe_edges_base, line 2984](agent.py#L2984).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
