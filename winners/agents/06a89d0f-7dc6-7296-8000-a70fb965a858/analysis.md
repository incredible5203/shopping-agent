# Former TOP — version 3

Version: `06a89d0f-7dc6-7296-8000-a70fb965a858`. SHA-256: `43807905b2339d15c73590078cf116c51838857828c457fea7551dad98e163d2`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 3 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 17,178 lines, 1076 function/method definitions and 104 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 578](agent.py#L578).

Class structure: [HighResolutionClock](agent.py#L48), [SpanContext](agent.py#L86), [TraceSpan](agent.py#L93), [HeartbeatMonitor](agent.py#L134), [PolicyEngine](agent.py#L180), [FeatureFlags](agent.py#L220), [WorkflowMonitor](agent.py#L247), [burger_CatalogHttpScoringGateway](agent.py#L406), [B_DialogCompact](agent.py#L483), [asthma_DialogueSessionContext](agent.py#L619), [curious_QueryParsingCoordinator](agent.py#L625), [almost_DataUtils](agent.py#L893), [impact_SandboxToolInvoker](agent.py#L1021), [Prompt](agent.py#L1222), [fashion_WorkbenchConfig](agent.py#L2289), [direct_TraceManager](agent.py#L2333) (first 16 classes).

Observed service route literals: `/search/find_product` (line 2293), `/search/view_product_information` (line 2678), `/inference/chat/completions` (line 1111).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 4034), `moonshotai/Kimi-K2.5-TEE` (line 4034), `deepseek-ai/DeepSeek-V3.2-TEE` (line 4035), `deepseek-ai/DeepSeek-V3.1-TEE` (line 4035), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 4035), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 4035), `Qwen/Qwen3.5-397B-A17B-TEE` (line 4036), `Qwen/Qwen3-32B-TEE` (line 4036), `google/gemma-4-31B-turbo-TEE` (line 4036), `deepseek/deepseek-v3.2` (line 10694), `google/gemma-4-31b-it` (line 10694), `deepseek/deepseek-chat-v3.1` (line 2692).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 4034](agent.py#L4034); [moonshotai/Kimi-K2.5-TEE, line 4034](agent.py#L4034); [deepseek-ai/DeepSeek-V3.2-TEE, line 4035](agent.py#L4035); [deepseek-ai/DeepSeek-V3.1-TEE, line 4035](agent.py#L4035); [deepseek-ai/DeepSeek-V3-0324-TEE, line 4035](agent.py#L4035); [deepseek-ai/DeepSeek-R1-0528-TEE, line 4035](agent.py#L4035); [Qwen/Qwen3.5-397B-A17B-TEE, line 4036](agent.py#L4036); [Qwen/Qwen3-32B-TEE, line 4036](agent.py#L4036).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [charge_during_96f182, line 1028](agent.py#L1028); [cruise_core_a07b86, line 2571](agent.py#L2571); [_lane_wrap_1883, line 2437](agent.py#L2437); [charge_during_96f182, line 1040](agent.py#L1040); [cruise_core_a07b86, line 2583](agent.py#L2583); [search, line 4120](agent.py#L4120); [view, line 4146](agent.py#L4146); [find_products, line 10939](agent.py#L10939).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [module configuration, line 17050](agent.py#L17050); [module configuration, line 17075](agent.py#L17075); [module configuration, line 17131](agent.py#L17131); [_bench_open_workflow, line 479](agent.py#L479); [format_duration_ns, line 16916](agent.py#L16916); [format_bytes, line 16928](agent.py#L16928); [_post_maintenance_job, line 17068](agent.py#L17068); [__exit__, line 126](agent.py#L126).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 2293](agent.py#L2293); [/search/view_product_information, line 2678](agent.py#L2678).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [Agent.__run_newstart_shop__, line 16380](agent.py#L16380).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [sample_wall_ns, line 345](agent.py#L345); [essence_alt_quiet_probe, line 382](agent.py#L382); [dial_alt_probe_product, line 1144](agent.py#L1144); [fame_alt_probe_shop, line 1163](agent.py#L1163); [example_alt_probe_voucher, line 2221](agent.py#L2221); [blast_attr_score, line 2777](agent.py#L2777); [elder_case_attr_score, line 2792](agent.py#L2792); [curtain_probe_edges, line 3638](agent.py#L3638).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
