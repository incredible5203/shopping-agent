# Habby — version 1

Version: `06a78cda-0604-7c59-8000-8688e3ff497e`. SHA-256: `1472deb162a06470a89be989ce69cbc7d93a096ac38bf52fa46adfc1ba145d81`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,559 lines, 345 function/method definitions and 74 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1806](agent.py#L1806).

Class structure: [LIFE881_RateLimiter](agent.py#L95), [LIFE881_TracedHttpProxy](agent.py#L144), [LIFE881_ShopResolutionResult](agent.py#L172), [LIFE881_PipelineCtxMgr](agent.py#L180), [LIFE881_SingleProductOrchestrator](agent.py#L185), [_SmithEvent](agent.py#L1000), [_SmithObservable](agent.py#L1013), [SmithMark](agent.py#L1041), [SmithLog](agent.py#L1053), [SmithDisc](agent.py#L1070), [SmithTStake](agent.py#L1078), [SmithRaisingHammer](agent.py#L1087), [SmithPlanishingHammer](agent.py#L1096), [SmithSinkingBlock](agent.py#L1105), [SmithSwage](agent.py#L1114), [SmithChasingHammer](agent.py#L1123) (first 16 classes).

Observed service route literals: `/search/find_product` (line 33), `/search/view_product_information` (line 2114), `/inference/chat/completions` (line 5133).

Observed model literals: `deepseek/deepseek-v3.2` (line 14), `google/gemma-4-31b-it` (line 14), `qwen/qwen3.5-397b-a17b` (line 14), `moonshotai/Kimi-K2.6-TEE` (line 2637), `deepseek-ai/DeepSeek-V3.2-TEE` (line 2637), `deepseek-ai/DeepSeek-V3.1-TEE` (line 2637), `Qwen/Qwen3.5-397B-A17B-TEE` (line 2637), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 2638), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 2638), `Qwen/Qwen3-32B-TEE` (line 2639), `google/gemma-4-31B-turbo-TEE` (line 2639), `deepseek/deepseek-chat-v3.1` (line 5438).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 14](agent.py#L14); [google/gemma-4-31b-it, line 14](agent.py#L14); [qwen/qwen3.5-397b-a17b, line 14](agent.py#L14); [moonshotai/Kimi-K2.6-TEE, line 2637](agent.py#L2637); [deepseek-ai/DeepSeek-V3.2-TEE, line 2637](agent.py#L2637); [deepseek-ai/DeepSeek-V3.1-TEE, line 2637](agent.py#L2637); [Qwen/Qwen3.5-397B-A17B-TEE, line 2637](agent.py#L2637); [deepseek-ai/DeepSeek-V3-0324-TEE, line 2638](agent.py#L2638).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [LIFE881_execute_registered_tool_call, line 450](agent.py#L450); [acquire, line 128](agent.py#L128); [invoke_registered_sandbox_tool_with_retry, line 5082](agent.py#L5082); [call_api, line 5291](agent.py#L5291); [LIFE881_execute_registered_tool_call, line 466](agent.py#L466); [search, line 2727](agent.py#L2727); [view, line 2753](agent.py#L2753); [invoke_registered_sandbox_tool_with_retry, line 5094](agent.py#L5094).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [module configuration, line 1402](agent.py#L1402); [module configuration, line 1412](agent.py#L1412); [module configuration, line 1426](agent.py#L1426); [module configuration, line 1559](agent.py#L1559); [module configuration, line 1599](agent.py#L1599); [module configuration, line 1629](agent.py#L1629); [module configuration, line 1674](agent.py#L1674); [module configuration, line 5533](agent.py#L5533).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 33](agent.py#L33); [/search/view_product_information, line 2114](agent.py#L2114).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [LIFE881_iterate_detail_attribute_pairs, line 679](agent.py#L679); [LIFE881_attribute_relevance_score, line 702](agent.py#L702); [_alt_quiet_probe, line 4618](agent.py#L4618); [_alt_probe_product, line 5175](agent.py#L5175); [_smith_install_probes, line 5493](agent.py#L5493); [__getattr__, line 149](agent.py#L149); [stage_optional_verification_probe, line 238](agent.py#L238); [_probe, line 5186](agent.py#L5186).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
