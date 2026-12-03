# niceoro — version 1

Version: `06a9ef8c-cb40-7e89-8000-7cc3e2a3b979`. SHA-256: `434fc078133a15ea118250adbdd5658ecf6a89f7b4b2ffccfe6ef52546518274`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,404 lines, 526 function/method definitions and 70 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 8367](agent.py#L8367).

Class structure: [p0_Prompt](agent.py#L32), [p0_Vocab](agent.py#L176), [p0_ExtTool](agent.py#L200), [p0_Challenge](agent.py#L211), [p0_JsonModel](agent.py#L226), [p0_Voucher](agent.py#L268), [p0_SubQuery](agent.py#L316), [p0_Query](agent.py#L332), [p0_Keywords](agent.py#L339), [p0_Filter](agent.py#L356), [p0_Product](agent.py#L375), [p0_Weight](agent.py#L407), [p0_Misc](agent.py#L433), [p0_Proxy](agent.py#L574), [p0_Util](agent.py#L671), [p0_Debugger](agent.py#L897) (first 16 classes).

Observed service route literals: `/search/find_product` (line 6120), `/search/view_product_information` (line 6123), `/inference/chat/completions` (line 2454).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 577), `deepseek-ai/DeepSeek-V3.2-TEE` (line 577), `deepseek-ai/DeepSeek-V3.1-TEE` (line 577), `Qwen/Qwen3.5-397B-A17B-TEE` (line 577), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 577), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 577), `Qwen/Qwen3-32B-TEE` (line 577), `google/gemma-4-31B-turbo-TEE` (line 577), `deepseek/deepseek-v3.2` (line 2305), `google/gemma-4-31b-it` (line 2305), `moonshotai/Kimi-K2.5-TEE` (line 6789).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 577](agent.py#L577); [deepseek-ai/DeepSeek-V3.2-TEE, line 577](agent.py#L577); [deepseek-ai/DeepSeek-V3.1-TEE, line 577](agent.py#L577); [Qwen/Qwen3.5-397B-A17B-TEE, line 577](agent.py#L577); [deepseek-ai/DeepSeek-V3-0324-TEE, line 577](agent.py#L577); [deepseek-ai/DeepSeek-R1-0528-TEE, line 577](agent.py#L577); [Qwen/Qwen3-32B-TEE, line 577](agent.py#L577); [google/gemma-4-31B-turbo-TEE, line 577](agent.py#L577).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 623](agent.py#L623); [view, line 644](agent.py#L644); [find_products, line 2509](agent.py#L2509); [view_products, line 2536](agent.py#L2536); [search, line 6840](agent.py#L6840); [view, line 6859](agent.py#L6859); [_trigger_llm, line 2390](agent.py#L2390).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 825](agent.py#L825); [promptfy_price, line 2258](agent.py#L2258); [promptfy_price, line 6946](agent.py#L6946); [add_tool_result, line 7012](agent.py#L7012); [__bundle_select__, line 7813](agent.py#L7813); [_restore_vd_identity, line 8402](agent.py#L8402); [__select__, line 8045](agent.py#L8045).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 6120](agent.py#L6120); [/search/view_product_information, line 6123](agent.py#L6123).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cross_attribute_pool, line 5530](agent.py#L5530); [_probe_shop_slot, line 5633](agent.py#L5633).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
