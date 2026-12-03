# MUSK — version 8

Version: `06a6636c-72fc-7478-8000-a1715309c9be`. SHA-256: `46865f754cdb30c546611741902d4c6be0e0b1752450be7d304c7bca3947c37e`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,783 lines, 482 function/method definitions and 48 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 121](agent.py#L121).

Class structure: [burger_CatalogHttpScoringGateway](agent.py#L61), [asthma_DialogueSessionContext](agent.py#L152), [curious_QueryParsingCoordinator](agent.py#L158), [almost_DataUtils](agent.py#L404), [impact_SandboxToolInvoker](agent.py#L510), [Prompt](agent.py#L701), [fashion_WorkbenchConfig](agent.py#L1755), [direct_TraceManager](agent.py#L1799), [action_RateLimiter](agent.py#L1860), [Vocab](agent.py#L1892), [circle_TracedProxy](agent.py#L1975), [economy_InferenceEngine](agent.py#L2002), [income_ModelConfig](agent.py#L2095), [ExtTool](agent.py#L2110), [Challenge](agent.py#L2173), [JsonModel](agent.py#L2322) (first 16 classes).

Observed service route literals: `/search/find_product` (line 1759), `/inference/chat/completions` (line 595), `/search/view_product_information` (line 2118).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 2130), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 2130), `google/gemma-4-31B-turbo-TEE` (line 2130), `deepseek/deepseek-v3.2` (line 2131), `google/gemma-4-31b-it` (line 2131), `deepseek/deepseek-chat-v3.1` (line 2131), `moonshotai/Kimi-K2.6-TEE` (line 3365), `moonshotai/Kimi-K2.5-TEE` (line 3365), `deepseek-ai/DeepSeek-V3.2-TEE` (line 3366), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 3366), `Qwen/Qwen3.5-397B-A17B-TEE` (line 3367), `Qwen/Qwen3-32B-TEE` (line 3367).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 2130](agent.py#L2130); [deepseek-ai/DeepSeek-V3-0324-TEE, line 2130](agent.py#L2130); [google/gemma-4-31B-turbo-TEE, line 2130](agent.py#L2130); [deepseek/deepseek-v3.2, line 2131](agent.py#L2131); [google/gemma-4-31b-it, line 2131](agent.py#L2131); [deepseek/deepseek-chat-v3.1, line 2131](agent.py#L2131); [moonshotai/Kimi-K2.6-TEE, line 3365](agent.py#L3365); [moonshotai/Kimi-K2.5-TEE, line 3365](agent.py#L3365).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [charge_during_96f182, line 517](agent.py#L517); [bounce_cram_b147b9, line 1890](agent.py#L1890); [cruise_core_a07b86, line 2019](agent.py#L2019); [charge_during_96f182, line 529](agent.py#L529); [cruise_core_a07b86, line 2031](agent.py#L2031); [search, line 3451](agent.py#L3451); [view, line 3477](agent.py#L3477).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [essence_alt_quiet_probe, line 47](agent.py#L47); [captain_alt_model_choose, line 602](agent.py#L602); [flat_enrich_listings, line 2068](agent.py#L2068); [cruel_safe_score, line 2570](agent.py#L2570); [culture_wnd_pipe_weigh_multi, line 1718](agent.py#L1718); [promptfy_price, line 3668](agent.py#L3668); [fan_pipe_weigh_multi, line 5238](agent.py#L5238); [follow_flame_c522ad, line 6287](agent.py#L6287).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1759](agent.py#L1759); [/search/view_product_information, line 2118](agent.py#L2118).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [essence_alt_quiet_probe, line 41](agent.py#L41); [dial_alt_probe_product, line 625](agent.py#L625); [fame_alt_probe_shop, line 644](agent.py#L644); [example_alt_probe_voucher, line 1691](agent.py#L1691); [blast_attr_score, line 2205](agent.py#L2205); [elder_case_attr_score, line 2218](agent.py#L2218); [curtain_probe_edges, line 2984](agent.py#L2984); [because_probe_edges_base, line 2987](agent.py#L2987).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
