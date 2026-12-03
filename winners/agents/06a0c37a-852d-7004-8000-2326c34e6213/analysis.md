# mother — version 1

Version: `06a0c37a-852d-7004-8000-2326c34e6213`. SHA-256: `61c01b23c2a2a97c3550502ef9a7f1fbbe3025f3f0402d94b5aaf5300be60577`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,027 lines, 293 function/method definitions and 18 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 3479](agent.py#L3479).

Class structure: [_JunkRateLimiter](agent.py#L222), [_JunkTycheKnobs](agent.py#L697), [_JunkTycheCatalog](agent.py#L712), [_JunkApiThrottle](agent.py#L825), [_JunkToolInvoker](agent.py#L845), [_JunkProxyAuditor](agent.py#L1457), [_JunkSession](agent.py#L1526), [_JunkForgeProfile](agent.py#L1605), [_ZQ9PipeCtx](agent.py#L1742), [_JunkStopWords](agent.py#L3818), [_JunkConfig](agent.py#L3832), [_JunkDeadlines](agent.py#L3844), [_JunkModels](agent.py#L3852), [_JunkPrompts](agent.py#L3862), [_JunkRetriableToolExecutor](agent.py#L3868), [_JunkTracingClient](agent.py#L3938) (first 16 classes).

Observed service route literals: `/search/find_product` (line 275), `/search/view_product_information` (line 297), `/inference/chat/completions` (line 871).

Observed model literals: `deepseek/deepseek-v3.2` (line 683), `deepseek/deepseek-chat-v3.1` (line 685), `qwen/qwen3.5-397b-a17b` (line 686), `deepseek-ai/DeepSeek-V3.1-TEE` (line 687), `Qwen/Qwen3.5-397B-A17B-TEE` (line 688), `google/gemma-4-31B-turbo-TEE` (line 689), `moonshotai/Kimi-K2.5-TEE` (line 3854), `Qwen/Qwen3-32B-TEE` (line 3855).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 683](agent.py#L683); [deepseek/deepseek-chat-v3.1, line 685](agent.py#L685); [qwen/qwen3.5-397b-a17b, line 686](agent.py#L686); [deepseek-ai/DeepSeek-V3.1-TEE, line 687](agent.py#L687); [Qwen/Qwen3.5-397B-A17B-TEE, line 688](agent.py#L688); [google/gemma-4-31B-turbo-TEE, line 689](agent.py#L689); [moonshotai/Kimi-K2.5-TEE, line 3854](agent.py#L3854); [Qwen/Qwen3-32B-TEE, line 3855](agent.py#L3855).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_jk36_throttle_oro, line 174](agent.py#L174); [inference, line 889](agent.py#L889); [_jk55_await_rate_slot, line 1496](agent.py#L1496); [_jk58_dispatch_tool_with_backoff, line 1521](agent.py#L1521); [await_slot, line 245](agent.py#L245); [wait_for_window, line 839](agent.py#L839); [wait_for_window, line 841](agent.py#L841); [__call__, line 859](agent.py#L859).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_jk59_oro_call, line 1544](agent.py#L1544).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 275](agent.py#L275); [/search/view_product_information, line 297](agent.py#L297).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_zq9_probe_edges_base, line 2104](agent.py#L2104); [_zq9_probe_edges, line 2128](agent.py#L2128); [_zq9_probe_edges_shop, line 2132](agent.py#L2132); [_jk73_current_profile, line 3991](agent.py#L3991); [_jk121_score_attribute_hit, line 4446](agent.py#L4446); [_jk122_score_attributes_blob, line 4451](agent.py#L4451); [_jk178_legacy_v45_band_probe, line 4950](agent.py#L4950).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
