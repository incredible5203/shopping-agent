# 0828 — version 4

Version: `06a9428a-b1d0-7bd0-8000-694db27d6432`. SHA-256: `0a1374460c44384331da96c382c75389a29222a872bac4ebc18f7654e40dab9a`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,087 lines, 207 function/method definitions and 26 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 21](agent.py#L21).

Class structure: [Prompt](agent.py#L86), [Vocab](agent.py#L1190), [Challenge](agent.py#L1274), [JsonModel](agent.py#L1292), [Voucher](agent.py#L1344), [SubQuery](agent.py#L1399), [Query](agent.py#L1421), [Filter](agent.py#L1435), [Product](agent.py#L1470), [Weight](agent.py#L1527), [MiscUtil](agent.py#L1606), [ProxyUtil](agent.py#L1837), [EngineUtil](agent.py#L2024), [SegTree](agent.py#L2138), [Debugger](agent.py#L2197), [Debuggable](agent.py#L2214) (first 16 classes).

Observed service route literals: `/search/find_product` (line 4508), `/search/view_product_information` (line 4513), `/inference/chat/completions` (line 1868).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1842), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1843), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1843), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1843), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1843), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1844), `Qwen/Qwen3-32B-TEE` (line 1844), `google/gemma-4-31B-turbo-TEE` (line 1844).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1842](agent.py#L1842); [deepseek-ai/DeepSeek-V3.2-TEE, line 1843](agent.py#L1843); [deepseek-ai/DeepSeek-V3.1-TEE, line 1843](agent.py#L1843); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1843](agent.py#L1843); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1843](agent.py#L1843); [Qwen/Qwen3.5-397B-A17B-TEE, line 1844](agent.py#L1844); [Qwen/Qwen3-32B-TEE, line 1844](agent.py#L1844); [google/gemma-4-31B-turbo-TEE, line 1844](agent.py#L1844).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 1938](agent.py#L1938); [view, line 1967](agent.py#L1967).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 53](agent.py#L53); [promptfy_price, line 2120](agent.py#L2120).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 4508](agent.py#L4508); [/search/view_product_information, line 4513](agent.py#L4513).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_shop_slot__, line 3405](agent.py#L3405); [__cross_attribute_pool__, line 3810](agent.py#L3810).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
