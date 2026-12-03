# Bno8 — version 19

Version: `06a70820-fcd6-7e61-8000-8d4fe11e6e3a`. SHA-256: `47d4fc117e38a944623354e72ec4866dbf7f898cb3a014f76c655d2295b6b5d7`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,274 lines, 726 function/method definitions and 49 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 133](agent.py#L133).

Class structure: [burger_CatalogHttpScoringGateway](agent.py#L69), [asthma_DialogueSessionContext](agent.py#L168), [curious_QueryParsingCoordinator](agent.py#L174), [almost_DataUtils](agent.py#L442), [impact_SandboxToolInvoker](agent.py#L570), [Prompt](agent.py#L771), [fashion_WorkbenchConfig](agent.py#L1838), [direct_TraceManager](agent.py#L1882), [action_RateLimiter](agent.py#L1953), [Vocab](agent.py#L1989), [circle_TracedProxy](agent.py#L2072), [economy_InferenceEngine](agent.py#L2101), [income_ModelConfig](agent.py#L2202), [ExtTool](agent.py#L2219), [Challenge](agent.py#L2290), [JsonModel](agent.py#L2453) (first 16 classes).

Observed service route literals: `/search/find_product` (line 1842), `/search/view_product_information` (line 2227), `/inference/chat/completions` (line 660).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 3592), `moonshotai/Kimi-K2.5-TEE` (line 3592), `deepseek-ai/DeepSeek-V3.2-TEE` (line 3593), `deepseek-ai/DeepSeek-V3.1-TEE` (line 3593), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 3593), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 3593), `Qwen/Qwen3.5-397B-A17B-TEE` (line 3594), `Qwen/Qwen3-32B-TEE` (line 3594), `google/gemma-4-31B-turbo-TEE` (line 3594), `deepseek/deepseek-v3.2` (line 2241), `google/gemma-4-31b-it` (line 2241), `deepseek/deepseek-chat-v3.1` (line 2241).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 3592](agent.py#L3592); [moonshotai/Kimi-K2.5-TEE, line 3592](agent.py#L3592); [deepseek-ai/DeepSeek-V3.2-TEE, line 3593](agent.py#L3593); [deepseek-ai/DeepSeek-V3.1-TEE, line 3593](agent.py#L3593); [deepseek-ai/DeepSeek-V3-0324-TEE, line 3593](agent.py#L3593); [deepseek-ai/DeepSeek-R1-0528-TEE, line 3593](agent.py#L3593); [Qwen/Qwen3.5-397B-A17B-TEE, line 3594](agent.py#L3594); [Qwen/Qwen3-32B-TEE, line 3594](agent.py#L3594).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [charge_during_96f182, line 577](agent.py#L577); [cruise_core_a07b86, line 2120](agent.py#L2120); [_lane_wrap_1883, line 1986](agent.py#L1986); [charge_during_96f182, line 589](agent.py#L589); [cruise_core_a07b86, line 2132](agent.py#L2132); [search, line 3678](agent.py#L3678); [view, line 3704](agent.py#L3704).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_lane_wrap_41, line 52](agent.py#L52); [_lane_wrap_586, line 667](agent.py#L667); [_lane_wrap_2066, line 2174](agent.py#L2174); [_lane_wrap_2568, line 2722](agent.py#L2722); [entry_burden_d1f277, line 6939](agent.py#L6939); [fury_excuse_69d023, line 8757](agent.py#L8757); [_lane_wrap_1709, line 1798](agent.py#L1798); [_lane_wrap_3655, line 3900](agent.py#L3900).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1842](agent.py#L1842); [/search/view_product_information, line 2227](agent.py#L2227).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [essence_alt_quiet_probe, line 45](agent.py#L45); [dial_alt_probe_product, line 693](agent.py#L693); [fame_alt_probe_shop, line 712](agent.py#L712); [example_alt_probe_voucher, line 1770](agent.py#L1770); [blast_attr_score, line 2326](agent.py#L2326); [elder_case_attr_score, line 2341](agent.py#L2341); [curtain_probe_edges, line 3187](agent.py#L3187); [because_probe_edges_base, line 3190](agent.py#L3190).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
