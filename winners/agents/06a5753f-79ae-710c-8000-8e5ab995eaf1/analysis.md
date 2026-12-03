# So-Astra — version 3

Version: `06a5753f-79ae-710c-8000-8e5ab995eaf1`. SHA-256: `1b83ec857f18c00bdb9adbc3282f6bee7123017f26e5bd35e322cf64802e908b`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,022 lines, 241 function/method definitions and 32 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 32](agent.py#L32).

Class structure: [SO2_PromptGuard](agent.py#L148), [SO2_SoftRouter](agent.py#L168), [SO2_PhaseBudget](agent.py#L202), [SO2_GateUtil](agent.py#L218), [ShoppingTaskType](agent.py#L338), [Vocab](agent.py#L367), [JsonModel](agent.py#L412), [SubQuery](agent.py#L484), [VoucherOption](agent.py#L505), [QueryInfo](agent.py#L514), [SearchOption](agent.py#L524), [Product](agent.py#L572), [Weight](agent.py#L655), [MiscUtil](agent.py#L724), [EngineUtil](agent.py#L811), [ProxyUtil](agent.py#L1107) (first 16 classes).

Observed service route literals: `/search/find_product` (line 76), `/search/view_product_information` (line 81), `/inference/chat/completions` (line 1230).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1110), `moonshotai/Kimi-K2.5-TEE` (line 1110), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1112), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1114), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1114), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1114), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1114), `google/gemma-4-31B-turbo-TEE` (line 1115), `Qwen/Qwen3-32B-TEE` (line 1115), `google/gemma-4-31b-it` (line 1118), `deepseek/deepseek-v3.2` (line 1118), `deepseek/deepseek-chat-v3.1` (line 1118), `deepseek/deepseek-chat-v3-0324` (line 1118), `openai/gpt-oss-120b` (line 1119), `moonshotai/kimi-k2.5` (line 1119), `qwen/qwen3-32b` (line 1119).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1110](agent.py#L1110); [moonshotai/Kimi-K2.5-TEE, line 1110](agent.py#L1110); [Qwen/Qwen3.5-397B-A17B-TEE, line 1112](agent.py#L1112); [deepseek-ai/DeepSeek-V3.2-TEE, line 1114](agent.py#L1114); [deepseek-ai/DeepSeek-V3.1-TEE, line 1114](agent.py#L1114); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1114](agent.py#L1114); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1114](agent.py#L1114); [google/gemma-4-31B-turbo-TEE, line 1115](agent.py#L1115).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1346](agent.py#L1346); [view_products, line 1374](agent.py#L1374); [trigger_llm, line 1238](agent.py#L1238).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 1092](agent.py#L1092); [__so2_vsf__, line 4553](agent.py#L4553); [__so2_pick_with_judge__, line 4597](agent.py#L4597).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 76](agent.py#L76); [/search/view_product_information, line 81](agent.py#L81).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 4829](agent.py#L4829).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
