# 111 — version 4

Version: `06a83520-45ba-74c1-8000-7b303ac9b42b`. SHA-256: `faf006cf80c6be6dc7d3182eaba0e5a6c47ec4eaa898c354a85e2365cee3cab2`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 21,176 lines, 1618 function/method definitions and 90 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 16166](agent.py#L16166).

Class structure: [kl_Prompt](agent.py#L74), [kl_Vocab](agent.py#L284), [kl_ExtTool](agent.py#L360), [kl_Challenge](agent.py#L387), [kl_JsonModel](agent.py#L407), [kl_Voucher](agent.py#L470), [kl_SubQuery](agent.py#L533), [kl_Query](agent.py#L560), [kl_Keywords](agent.py#L570), [kl_Filter](agent.py#L600), [kl_Product](agent.py#L641), [kl_Weight](agent.py#L705), [kl_BundleScore](agent.py#L777), [kl_Misc](agent.py#L830), [kl_Proxy](agent.py#L1029), [kl_Util](agent.py#L1225) (first 16 classes).

Observed service route literals: `/search/find_product` (line 9669), `/search/view_product_information` (line 9676), `/inference/chat/completions` (line 10801).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1034), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1034), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1034), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1034), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1035), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1035), `Qwen/Qwen3-32B-TEE` (line 1036), `google/gemma-4-31B-turbo-TEE` (line 1036), `moonshotai/Kimi-K2.5-TEE` (line 4344), `deepseek/deepseek-v3.2` (line 4352), `deepseek/deepseek-chat-v3.1` (line 4352), `deepseek/deepseek-chat-v3-0324` (line 4352), `google/gemma-4-31b-it` (line 4353), `openai/gpt-oss-120b` (line 4353), `moonshotai/kimi-k2.5` (line 4353), `qwen/qwen3-32b` (line 4353).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1034](agent.py#L1034); [deepseek-ai/DeepSeek-V3.2-TEE, line 1034](agent.py#L1034); [deepseek-ai/DeepSeek-V3.1-TEE, line 1034](agent.py#L1034); [Qwen/Qwen3.5-397B-A17B-TEE, line 1034](agent.py#L1034); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1035](agent.py#L1035); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1035](agent.py#L1035); [Qwen/Qwen3-32B-TEE, line 1036](agent.py#L1036); [google/gemma-4-31B-turbo-TEE, line 1036](agent.py#L1036).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 1128](agent.py#L1128); [view, line 1157](agent.py#L1157); [find_products, line 4561](agent.py#L4561); [view_products, line 4600](agent.py#L4600); [find_products, line 10870](agent.py#L10870); [view_products, line 10908](agent.py#L10908); [trigger_llm, line 4469](agent.py#L4469); [trigger_llm, line 10731](agent.py#L10731).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 1461](agent.py#L1461); [promptfy_price, line 4295](agent.py#L4295); [promptfy_price, line 10590](agent.py#L10590).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 9669](agent.py#L9669); [/search/view_product_information, line 9676](agent.py#L9676).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_probe_price_edges, line 8491](agent.py#L8491).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
