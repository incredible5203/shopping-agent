# SOSO — version 3

Version: `06a4a818-fc43-7680-8000-ca4e21a3f444`. SHA-256: `5d58be6b8dabe7c5c9a6dc567e0dc40c1975d07e7d3ee6765a4e119e97b1651c`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,440 lines, 746 function/method definitions and 63 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 133](agent.py#L133).

Class structure: [base_CatalogHttpScoringGateway](agent.py#L67), [baby_DialogueSessionContext](agent.py#L154), [better_QueryParsingCoordinator](agent.py#L160), [garlic_DataUtils](agent.py#L420), [group_SandboxToolInvoker](agent.py#L526), [human_TraceManager](agent.py#L683), [Prompt](agent.py#L752), [gift_InferenceEngine](agent.py#L963), [camp_ModelConfig](agent.py#L1056), [Vocab](agent.py#L1146), [ExtTool](agent.py#L1279), [Challenge](agent.py#L1423), [JsonModel](agent.py#L1556), [Voucher](agent.py#L1643), [SubQuery](agent.py#L1751), [Query](agent.py#L1840) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 611), `/search/find_product` (line 1282), `/search/view_product_information` (line 1287).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 1106), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1108), `google/gemma-4-31B-turbo-TEE` (line 1109), `deepseek/deepseek-v3.2` (line 1123), `google/gemma-4-31b-it` (line 1125), `deepseek/deepseek-chat-v3.1` (line 1127), `moonshotai/Kimi-K2.6-TEE` (line 2723), `moonshotai/Kimi-K2.5-TEE` (line 2723), `deepseek-ai/DeepSeek-V3.2-TEE` (line 2724), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 2724), `Qwen/Qwen3.5-397B-A17B-TEE` (line 2725), `Qwen/Qwen3-32B-TEE` (line 2725).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 1106](agent.py#L1106); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1108](agent.py#L1108); [google/gemma-4-31B-turbo-TEE, line 1109](agent.py#L1109); [deepseek/deepseek-v3.2, line 1123](agent.py#L1123); [google/gemma-4-31b-it, line 1125](agent.py#L1125); [deepseek/deepseek-chat-v3.1, line 1127](agent.py#L1127); [moonshotai/Kimi-K2.6-TEE, line 2723](agent.py#L2723); [moonshotai/Kimi-K2.5-TEE, line 2723](agent.py#L2723).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [evoke_invoke_registered_sandbox_tool_with_retry, line 533](agent.py#L533); [genuine_call_api, line 980](agent.py#L980); [evolve_koko_sleep_catalog_inter_call_gap, line 9385](agent.py#L9385); [evoke_invoke_registered_sandbox_tool_with_retry, line 545](agent.py#L545); [genuine_call_api, line 992](agent.py#L992); [search, line 2813](agent.py#L2813); [view, line 2839](agent.py#L2839); [educate_koko_invoke_tool_with_backoff_retries, line 11037](agent.py#L11037).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [evolve_alt_quiet_probe, line 53](agent.py#L53); [excess_alt_model_choose, line 630](agent.py#L630); [follow_enrich_listings, line 1029](agent.py#L1029); [large_safe_score, line 1609](agent.py#L1609); [promptfy_price, line 3217](agent.py#L3217); [check_pipe_weigh_multi, line 3394](agent.py#L3394); [beef_safe_rounded_score, line 4073](agent.py#L4073); [chase_emit_calculate_voucher, line 4453](agent.py#L4453).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1282](agent.py#L1282); [/search/view_product_information, line 1287](agent.py#L1287).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [evolve_alt_quiet_probe, line 47](agent.py#L47); [climb_alt_probe_product, line 653](agent.py#L653); [govern_attr_score, line 1298](agent.py#L1298); [kingdom_case_attr_score, line 1311](agent.py#L1311); [glimpse_probe_edges, line 1955](agent.py#L1955); [chicken_probe_edges_base, line 1958](agent.py#L1958); [frost_probe_edges_shop, line 1976](agent.py#L1976); [human_probe, line 664](agent.py#L664).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
