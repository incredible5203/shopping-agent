# QueryTorque — version 7

Version: `06a83830-9bfd-739a-8000-0c4f89bc8ed4`. SHA-256: `afefbbe785f8c40253f97c8a44c942d8634b61d5ce86c8f23c6e7f3561c270e4`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,104 lines, 531 function/method definitions and 72 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 8095](agent.py#L8095).

Class structure: [pA_FN_ShoppingTaskType](agent.py#L37), [pA_FN_Vocab](agent.py#L55), [pA_FN_JsonModel](agent.py#L66), [pA_FN_SubQuery](agent.py#L123), [pA_FN_VoucherOption](agent.py#L144), [pA_FN_QueryInfo](agent.py#L153), [pA_FN_SearchOption](agent.py#L161), [pA_FN_Product](agent.py#L210), [pA_FN_Weight](agent.py#L275), [pA_FN_MiscUtil](agent.py#L316), [pA_FN_EngineUtil](agent.py#L394), [pA_FN_ProxyUtil](agent.py#L769), [pA_FN_Debugger](agent.py#L991), [pA_FN_Prompt](agent.py#L1044), [pA_FN_SearchSession](agent.py#L1212), [pA_FN_QueryPipeline](agent.py#L1460) (first 16 classes).

Observed service route literals: `/search/find_product` (line 24), `/search/view_product_information` (line 28), `/inference/chat/completions` (line 848).

Observed model literals: `Qwen/Qwen3.6-27B-TEE` (line 771), `moonshotai/Kimi-K2.6-TEE` (line 771), `Qwen/Qwen3.5-397B-A17B-TEE` (line 771), `deepseek-ai/DeepSeek-V3.2-TEE` (line 771), `google/gemma-4-31B-turbo-TEE` (line 771), `Qwen/Qwen3-32B-TEE` (line 771), `z-ai/glm-5.2` (line 772), `qwen/qwen3.6-27b` (line 772), `moonshotai/kimi-k2.6` (line 772), `z-ai/glm-5.1` (line 772), `qwen/qwen3.5-397b-a17b` (line 772), `deepseek/deepseek-v3.2` (line 772), `google/gemma-4-31b-it` (line 772), `qwen/qwen3-32b` (line 772), `deepseek/deepseek-chat-v3.1` (line 772), `deepseek/deepseek-chat-v3-0324` (line 772), `deepseek/deepseek-r1-0528` (line 772), `openai/gpt-oss-120b` (line 772), `deepseek-ai/DeepSeek-V3.1-TEE` (line 4133), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 4133), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 4133), `moonshotai/Kimi-K2.5-TEE` (line 4133).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [Qwen/Qwen3.6-27B-TEE, line 771](agent.py#L771); [moonshotai/Kimi-K2.6-TEE, line 771](agent.py#L771); [Qwen/Qwen3.5-397B-A17B-TEE, line 771](agent.py#L771); [deepseek-ai/DeepSeek-V3.2-TEE, line 771](agent.py#L771); [google/gemma-4-31B-turbo-TEE, line 771](agent.py#L771); [Qwen/Qwen3-32B-TEE, line 771](agent.py#L771); [z-ai/glm-5.2, line 772](agent.py#L772); [qwen/qwen3.6-27b, line 772](agent.py#L772).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 898](agent.py#L898); [find_products, line 938](agent.py#L938); [view_products, line 962](agent.py#L962); [search, line 4199](agent.py#L4199); [view, line 4245](agent.py#L4245); [search, line 6567](agent.py#L6567); [view, line 6589](agent.py#L6589); [trigger_llm, line 855](agent.py#L855).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 752](agent.py#L752); [__verify_shortlist__, line 2365](agent.py#L2365); [__build_targeted_sos_llm__, line 2453](agent.py#L2453); [price_fit_bonus, line 4038](agent.py#L4038); [promptfy_price, line 4370](agent.py#L4370); [add_tool_result, line 4411](agent.py#L4411); [promptfy_price, line 6712](agent.py#L6712); [add_tool_result, line 6800](agent.py#L6800).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 24](agent.py#L24); [/search/view_product_information, line 28](agent.py#L28).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
