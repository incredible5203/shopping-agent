# SOSO — version 1

Version: `06a50db5-ab1c-7ee5-8000-7e818765d5ef`. SHA-256: `9cb4c446b37cf00bdaedb608200809e685cd4c9d166a308312206be6e9b7bee3`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,276 lines, 481 function/method definitions and 48 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 175](agent.py#L175).

Class structure: [drive_CatalogHttpScoringGateway](agent.py#L61), [apology_DialogueSessionContext](agent.py#L196), [asthma_QueryParsingCoordinator](agent.py#L202), [excess_DataUtils](agent.py#L542), [habit_SandboxToolInvoker](agent.py#L648), [Prompt](agent.py#L850), [bottom_WorkbenchConfig](agent.py#L1141), [goose_TraceManager](agent.py#L1185), [boring_RateLimiter](agent.py#L1254), [Vocab](agent.py#L1286), [dynamic_TracedProxy](agent.py#L1369), [crystal_InferenceEngine](agent.py#L1396), [describe_ModelConfig](agent.py#L1489), [ExtTool](agent.py#L1536), [Challenge](agent.py#L1632), [JsonModel](agent.py#L1781) (first 16 classes).

Observed service route literals: `/search/find_product` (line 1145), `/inference/chat/completions` (line 733), `/search/view_product_information` (line 1544).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 1558), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1560), `google/gemma-4-31B-turbo-TEE` (line 1561), `deepseek/deepseek-v3.2` (line 1575), `google/gemma-4-31b-it` (line 1577), `deepseek/deepseek-chat-v3.1` (line 1579), `moonshotai/Kimi-K2.6-TEE` (line 2830), `moonshotai/Kimi-K2.5-TEE` (line 2830), `deepseek-ai/DeepSeek-V3.2-TEE` (line 2831), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 2831), `Qwen/Qwen3.5-397B-A17B-TEE` (line 2832), `Qwen/Qwen3-32B-TEE` (line 2832).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 1558](agent.py#L1558); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1560](agent.py#L1560); [google/gemma-4-31B-turbo-TEE, line 1561](agent.py#L1561); [deepseek/deepseek-v3.2, line 1575](agent.py#L1575); [google/gemma-4-31b-it, line 1577](agent.py#L1577); [deepseek/deepseek-chat-v3.1, line 1579](agent.py#L1579); [moonshotai/Kimi-K2.6-TEE, line 2830](agent.py#L2830); [moonshotai/Kimi-K2.5-TEE, line 2830](agent.py#L2830).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [dwarf_invoke_registered_sandbox_tool_with_retry, line 655](agent.py#L655); [alpha_acquire, line 1284](agent.py#L1284); [exchange_call_api, line 1413](agent.py#L1413); [dwarf_invoke_registered_sandbox_tool_with_retry, line 667](agent.py#L667); [exchange_call_api, line 1425](agent.py#L1425); [search, line 2920](agent.py#L2920); [view, line 2946](agent.py#L2946).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [define_alt_quiet_probe, line 47](agent.py#L47); [boil_alt_model_choose, line 752](agent.py#L752); [battle_enrich_listings, line 1462](agent.py#L1462); [build_safe_score, line 2035](agent.py#L2035); [globe_wnd_pipe_weigh_multi, line 1088](agent.py#L1088); [promptfy_price, line 3141](agent.py#L3141); [cup_pipe_weigh_multi, line 4746](agent.py#L4746); [cruise_safe_rounded_score, line 5776](agent.py#L5776).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1145](agent.py#L1145); [/search/view_product_information, line 1544](agent.py#L1544).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [define_alt_quiet_probe, line 41](agent.py#L41); [dream_alt_probe_product, line 775](agent.py#L775); [always_alt_probe_shop, line 794](agent.py#L794); [insect_alt_probe_voucher, line 1061](agent.py#L1061); [giggle_attr_score, line 1664](agent.py#L1664); [apology_case_attr_score, line 1677](agent.py#L1677); [hundred_probe_edges, line 2449](agent.py#L2449); [enrich_probe_edges_base, line 2452](agent.py#L2452).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
