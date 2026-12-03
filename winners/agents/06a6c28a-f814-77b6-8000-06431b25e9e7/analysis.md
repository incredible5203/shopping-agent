# my wife — version 42

Version: `06a6c28a-f814-77b6-8000-06431b25e9e7`. SHA-256: `30ef543f8930c7b304f9d217871c7f5b5cfad0c55125ff7ba8e16b88a26a5b4e`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,495 lines, 679 function/method definitions and 88 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12475](agent.py#L12475).

Class structure: [P_ShoppingTaskType](agent.py#L46), [P_Vocab](agent.py#L67), [P_JsonModel](agent.py#L79), [P_SubQuery](agent.py#L143), [P_VoucherOption](agent.py#L164), [P_QueryInfo](agent.py#L173), [P_SearchOption](agent.py#L181), [P_Product](agent.py#L231), [P_Weight](agent.py#L296), [P_TextCodec](agent.py#L340), [P_MiscUtil](agent.py#L415), [P_EngineUtil](agent.py#L441), [P_ProxyUtil](agent.py#L731), [P_TopKTree](agent.py#L970), [P_TraceLog](agent.py#L1017), [P_Prompt](agent.py#L1063) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3571), `/search/view_product_information` (line 3592), `/inference/chat/completions` (line 841).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 733), `Qwen/Qwen3.5-397B-A17B-TEE` (line 733), `deepseek-ai/DeepSeek-V3.2-TEE` (line 733), `deepseek-ai/DeepSeek-V3.1-TEE` (line 733), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 733), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 733), `google/gemma-4-31B-turbo-TEE` (line 733), `Qwen/Qwen3-32B-TEE` (line 733), `google/gemma-4-31b-it` (line 734), `deepseek/deepseek-v3.2` (line 734), `deepseek/deepseek-chat-v3.1` (line 734), `deepseek/deepseek-chat-v3-0324` (line 734), `openai/gpt-oss-120b` (line 734), `moonshotai/kimi-k2.6` (line 734), `qwen/qwen3-32b` (line 734).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 733](agent.py#L733); [Qwen/Qwen3.5-397B-A17B-TEE, line 733](agent.py#L733); [deepseek-ai/DeepSeek-V3.2-TEE, line 733](agent.py#L733); [deepseek-ai/DeepSeek-V3.1-TEE, line 733](agent.py#L733); [deepseek-ai/DeepSeek-V3-0324-TEE, line 733](agent.py#L733); [deepseek-ai/DeepSeek-R1-0528-TEE, line 733](agent.py#L733); [google/gemma-4-31B-turbo-TEE, line 733](agent.py#L733); [Qwen/Qwen3-32B-TEE, line 733](agent.py#L733).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [view_products, line 938](agent.py#L938); [find_products, line 4609](agent.py#L4609); [view_products, line 4637](agent.py#L4637); [find_products, line 9030](agent.py#L9030); [view_products, line 9054](agent.py#L9054); [find_products, line 916](agent.py#L916); [trigger_llm, line 4519](agent.py#L4519).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 12486](agent.py#L12486); [promptfy_price, line 714](agent.py#L714); [add_tool_result, line 1248](agent.py#L1248); [__salvage__, line 3557](agent.py#L3557); [promptfy_price, line 4374](agent.py#L4374); [promptfy_price, line 8833](agent.py#L8833); [__salvage__, line 12113](agent.py#L12113).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3571](agent.py#L3571); [/search/view_product_information, line 3592](agent.py#L3592).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 1912](agent.py#L1912); [attr_line_ok, line 1927](agent.py#L1927); [prep_attr_combs, line 1977](agent.py#L1977); [__probe_price_edges__, line 2736](agent.py#L2736); [attr_key_bonus, line 10133](agent.py#L10133); [attr_line_ok, line 10151](agent.py#L10151); [prep_attr_combs, line 10204](agent.py#L10204); [__probe_price_edges__, line 11041](agent.py#L11041).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
