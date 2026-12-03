# Arizona — version 20

Version: `06a896ec-104e-78c4-8000-21790154245f`. SHA-256: `86cf5ab909bb2b4f107a2595887647bfa4dae0c863a57ea831a8ffb10fdf9bd5`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,491 lines, 724 function/method definitions and 54 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4690](agent.py#L4690).

Class structure: [P_ShoppingTaskType](agent.py#L178), [P_Vocab](agent.py#L209), [P_JsonModel](agent.py#L221), [P_SubQuery](agent.py#L282), [P_VoucherOption](agent.py#L303), [P_QueryInfo](agent.py#L312), [P_SearchOption](agent.py#L320), [P_Product](agent.py#L385), [P_Weight](agent.py#L462), [P_MiscUtil](agent.py#L520), [P_EngineUtil](agent.py#L614), [P_ProxyUtil](agent.py#L1048), [P_SegTree](agent.py#L1285), [P_Debugger](agent.py#L1334), [P_Prompt](agent.py#L1415), [P_SearchSession](agent.py#L1591) (first 16 classes).

Observed service route literals: `/search/find_product` (line 4894), `/search/view_product_information` (line 4898), `/inference/chat/completions` (line 1134).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1050), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1050), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1050), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1050), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1050), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1050), `google/gemma-4-31B-turbo-TEE` (line 1050), `Qwen/Qwen3-32B-TEE` (line 1050), `google/gemma-4-31b-it` (line 1051), `deepseek/deepseek-v3.2` (line 1051), `deepseek/deepseek-chat-v3.1` (line 1051), `deepseek/deepseek-chat-v3-0324` (line 1051), `openai/gpt-oss-120b` (line 1051), `z-ai/glm-5.2` (line 1051), `qwen/qwen3-32b` (line 1051).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1050](agent.py#L1050); [Qwen/Qwen3.5-397B-A17B-TEE, line 1050](agent.py#L1050); [deepseek-ai/DeepSeek-V3.2-TEE, line 1050](agent.py#L1050); [deepseek-ai/DeepSeek-V3.1-TEE, line 1050](agent.py#L1050); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1050](agent.py#L1050); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1050](agent.py#L1050); [google/gemma-4-31B-turbo-TEE, line 1050](agent.py#L1050); [Qwen/Qwen3-32B-TEE, line 1050](agent.py#L1050).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1184](agent.py#L1184); [find_products, line 1224](agent.py#L1224); [view_products, line 1248](agent.py#L1248); [trigger_llm, line 1141](agent.py#L1141); [_lane_wrap_24754_27038, line 5355](agent.py#L5355); [_lane_wrap_24767_4227, line 5376](agent.py#L5376).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [P_agent_main_entry, line 4682](agent.py#L4682); [__verify_shortlist__, line 2893](agent.py#L2893); [__build_targeted_sos_llm__, line 2981](agent.py#L2981); [_lane_wrap_2841_21114, line 1021](agent.py#L1021); [_lane_wrap_24860_53130, line 5468](agent.py#L5468); [_lane_wrap_24931_37177, line 5545](agent.py#L5545).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 4894](agent.py#L4894); [/search/view_product_information, line 4898](agent.py#L4898).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 3549](agent.py#L3549).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
