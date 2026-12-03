# YouKnowIt — version 41

Version: `06a5a4fb-0da6-7d3a-8000-f78a5033d612`. SHA-256: `7d33a5749a879b05347a231b0b701d878d8228b5fa82890a288e214cd2e16ef0`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,808 lines, 226 function/method definitions and 28 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 34](agent.py#L34).

Class structure: [ShoppingTaskType](agent.py#L134), [Vocab](agent.py#L163), [JsonModel](agent.py#L223), [SubQuery](agent.py#L295), [VoucherOption](agent.py#L316), [QueryInfo](agent.py#L325), [SearchOption](agent.py#L335), [Product](agent.py#L396), [Weight](agent.py#L479), [MiscUtil](agent.py#L567), [EngineUtil](agent.py#L654), [ProxyUtil](agent.py#L965), [SegTree](agent.py#L1262), [Debugger](agent.py#L1323), [Prompt](agent.py#L1385), [SearchSession](agent.py#L2298) (first 16 classes).

Observed service route literals: `/search/find_product` (line 63), `/search/view_product_information` (line 68), `/inference/chat/completions` (line 1088).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 968), `moonshotai/Kimi-K2.5-TEE` (line 968), `Qwen/Qwen3.5-397B-A17B-TEE` (line 970), `deepseek-ai/DeepSeek-V3.2-TEE` (line 972), `deepseek-ai/DeepSeek-V3.1-TEE` (line 972), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 972), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 972), `google/gemma-4-31B-turbo-TEE` (line 973), `Qwen/Qwen3-32B-TEE` (line 973), `google/gemma-4-31b-it` (line 976), `deepseek/deepseek-v3.2` (line 976), `deepseek/deepseek-chat-v3.1` (line 976), `deepseek/deepseek-chat-v3-0324` (line 976), `openai/gpt-oss-120b` (line 977), `moonshotai/kimi-k2.5` (line 977), `qwen/qwen3-32b` (line 977).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 968](agent.py#L968); [moonshotai/Kimi-K2.5-TEE, line 968](agent.py#L968); [Qwen/Qwen3.5-397B-A17B-TEE, line 970](agent.py#L970); [deepseek-ai/DeepSeek-V3.2-TEE, line 972](agent.py#L972); [deepseek-ai/DeepSeek-V3.1-TEE, line 972](agent.py#L972); [deepseek-ai/DeepSeek-V3-0324-TEE, line 972](agent.py#L972); [deepseek-ai/DeepSeek-R1-0528-TEE, line 972](agent.py#L972); [google/gemma-4-31B-turbo-TEE, line 973](agent.py#L973).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1186](agent.py#L1186); [view_products, line 1214](agent.py#L1214); [trigger_llm, line 1096](agent.py#L1096).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 950](agent.py#L950).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 63](agent.py#L63); [/search/view_product_information, line 68](agent.py#L68).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 4696](agent.py#L4696).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
