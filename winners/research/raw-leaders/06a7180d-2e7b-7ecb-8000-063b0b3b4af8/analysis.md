# U_U — version 3

Version: `06a7180d-2e7b-7ecb-8000-063b0b3b4af8`. SHA-256: `d540b6abd303b5419712a1305e5311e59ca80620f43bc644126c34b599ddd894`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,839 lines, 399 function/method definitions and 53 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4190](agent.py#L4190).

Class structure: [P_ShoppingTaskType](agent.py#L158), [P_Vocab](agent.py#L181), [P_JsonModel](agent.py#L193), [P_SubQuery](agent.py#L250), [P_VoucherOption](agent.py#L271), [P_QueryInfo](agent.py#L280), [P_SearchOption](agent.py#L288), [P_Product](agent.py#L337), [P_Weight](agent.py#L402), [P_MiscUtil](agent.py#L444), [P_EngineUtil](agent.py#L522), [P_ProxyUtil](agent.py#L872), [P_SegTree](agent.py#L1101), [P_Debugger](agent.py#L1150), [P_Prompt](agent.py#L1203), [P_SearchSession](agent.py#L1371) (first 16 classes).

Observed service route literals: `/search/find_product` (line 115), `/search/view_product_information` (line 119), `/inference/chat/completions` (line 958).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 874), `moonshotai/Kimi-K2.5-TEE` (line 874), `Qwen/Qwen3.5-397B-A17B-TEE` (line 874), `deepseek-ai/DeepSeek-V3.2-TEE` (line 874), `deepseek-ai/DeepSeek-V3.1-TEE` (line 874), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 874), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 874), `google/gemma-4-31B-turbo-TEE` (line 874), `Qwen/Qwen3-32B-TEE` (line 874), `google/gemma-4-31b-it` (line 875), `deepseek/deepseek-v3.2` (line 875), `deepseek/deepseek-chat-v3.1` (line 875), `deepseek/deepseek-chat-v3-0324` (line 875), `openai/gpt-oss-120b` (line 875), `moonshotai/kimi-k2.5` (line 875), `qwen/qwen3-32b` (line 875).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 874](agent.py#L874); [moonshotai/Kimi-K2.5-TEE, line 874](agent.py#L874); [Qwen/Qwen3.5-397B-A17B-TEE, line 874](agent.py#L874); [deepseek-ai/DeepSeek-V3.2-TEE, line 874](agent.py#L874); [deepseek-ai/DeepSeek-V3.1-TEE, line 874](agent.py#L874); [deepseek-ai/DeepSeek-V3-0324-TEE, line 874](agent.py#L874); [deepseek-ai/DeepSeek-R1-0528-TEE, line 874](agent.py#L874); [google/gemma-4-31B-turbo-TEE, line 874](agent.py#L874).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1008](agent.py#L1008); [find_products, line 1048](agent.py#L1048); [view_products, line 1072](agent.py#L1072); [search, line 4761](agent.py#L4761); [view, line 4778](agent.py#L4778); [trigger_llm, line 965](agent.py#L965).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [P_agent_main_entry, line 4182](agent.py#L4182); [promptfy_price, line 855](agent.py#L855); [__verify_shortlist__, line 2537](agent.py#L2537); [__build_targeted_sos_llm__, line 2625](agent.py#L2625); [promptfy_price, line 4866](agent.py#L4866); [add_tool_result, line 4931](agent.py#L4931).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 115](agent.py#L115); [/search/view_product_information, line 119](agent.py#L119).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 3185](agent.py#L3185).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
