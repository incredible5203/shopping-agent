# Tapir — version 1

Version: `06a9637c-6c81-702f-8000-69cf179d3baf`. SHA-256: `58c7d001f54834bdaa437831fd3e209ae5387aa9b9a653dd1b360c9c9d2c6381`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,923 lines, 822 function/method definitions and 91 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 90](agent.py#L90).

Class structure: [Prompt](agent.py#L179), [Vocab](agent.py#L1276), [Challenge](agent.py#L1360), [JsonModel](agent.py#L1378), [Voucher](agent.py#L1430), [SubQuery](agent.py#L1485), [Query](agent.py#L1507), [Filter](agent.py#L1521), [Product](agent.py#L1556), [Weight](agent.py#L1610), [MiscUtil](agent.py#L1676), [ProxyUtil](agent.py#L1895), [EngineUtil](agent.py#L2075), [Debugger](agent.py#L2187), [Debuggable](agent.py#L2204), [Session](agent.py#L2214) (first 16 classes).

Observed service route literals: `/search/find_product` (line 8135), `/search/view_product_information` (line 8140), `/inference/chat/completions` (line 5425).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1899), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1899), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1899), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1899), `Qwen/Qwen3-32B-TEE` (line 1899), `google/gemma-4-31B-turbo-TEE` (line 1899), `moonshotai/kimi-k2.6` (line 1901), `deepseek/deepseek-v3.2` (line 1901), `deepseek/deepseek-chat-v3.1` (line 1901), `qwen/qwen3.5-397b-a17b` (line 1901), `qwen/qwen3-32b` (line 1901), `google/gemma-4-31b-it` (line 1901), `Qwen/Qwen3.6-27B-TEE` (line 9165), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 9165), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 9165), `z-ai/glm-5.2` (line 9166), `openai/gpt-oss-120b` (line 9166), `z-ai/glm-5.1` (line 9166), `qwen/qwen3.6-27b` (line 9166), `deepseek/deepseek-chat-v3-0324` (line 9166), `deepseek/deepseek-r1-0528` (line 9166).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1899](agent.py#L1899); [deepseek-ai/DeepSeek-V3.2-TEE, line 1899](agent.py#L1899); [deepseek-ai/DeepSeek-V3.1-TEE, line 1899](agent.py#L1899); [Qwen/Qwen3.5-397B-A17B-TEE, line 1899](agent.py#L1899); [Qwen/Qwen3-32B-TEE, line 1899](agent.py#L1899); [google/gemma-4-31B-turbo-TEE, line 1899](agent.py#L1899); [moonshotai/kimi-k2.6, line 1901](agent.py#L1901); [deepseek/deepseek-v3.2, line 1901](agent.py#L1901).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 1990](agent.py#L1990); [view, line 2016](agent.py#L2016); [find_products, line 5454](agent.py#L5454); [view_products, line 5482](agent.py#L5482); [find_products, line 9374](agent.py#L9374); [view_products, line 9402](agent.py#L9402); [_trigger_llm, line 5364](agent.py#L5364); [trigger_llm, line 9322](agent.py#L9322).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_boot_shop_solver, line 8096](agent.py#L8096); [_boot_shop_solver, line 8114](agent.py#L8114); [_product_pipeline_main, line 3746](agent.py#L3746); [s_agent_main, line 4096](agent.py#L4096); [promptfy_price, line 2171](agent.py#L2171); [__llm_filter__, line 2639](agent.py#L2639); [_emit, line 3914](agent.py#L3914); [value, line 3958](agent.py#L3958).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 8135](agent.py#L8135); [/search/view_product_information, line 8140](agent.py#L8140).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [s_Agent.__run_newstart_shop__, line 7955](agent.py#L7955); [QtQueryPipeline._identify_task_type, line 11900](agent.py#L11900).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [s_probe_token_stats, line 3994](agent.py#L3994); [_cross_attribute_pool, line 7546](agent.py#L7546); [_probe_shop_slot, line 7634](agent.py#L7634); [attr_key_bonus, line 10571](agent.py#L10571); [attr_line_ok, line 10589](agent.py#L10589); [prep_attr_combs, line 10642](agent.py#L10642); [__probe_price_edges__, line 11408](agent.py#L11408).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
