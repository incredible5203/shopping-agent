# Eighth — version 4

Version: `06a757ef-3050-7816-8000-a7976bf03a41`. SHA-256: `33e76f709499e049ed3a5d81b4db249ab64073aad1eecfe5eadb46d7db87af64`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,269 lines, 451 function/method definitions and 53 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6261](agent.py#L6261).

Class structure: [P_Prompt](agent.py#L133), [P_Vocab](agent.py#L225), [P_Challenge](agent.py#L240), [P_JsonModel](agent.py#L245), [P_SubQuery](agent.py#L279), [P_Query](agent.py#L294), [P_Filter](agent.py#L302), [P_Product](agent.py#L326), [P_Weight](agent.py#L358), [P_MiscUtil](agent.py#L390), [P_ProxyUtil](agent.py#L551), [P_EngineUtil](agent.py#L637), [P_Session](agent.py#L722), [P_BaseEngine](agent.py#L785), [P_ProductEngine](agent.py#L1225), [P_Agent](agent.py#L1232) (first 16 classes).

Observed service route literals: `/search/find_product` (line 58), `/search/view_product_information` (line 63), `/inference/chat/completions` (line 564).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 554), `moonshotai/Kimi-K2.5-TEE` (line 554), `deepseek-ai/DeepSeek-V3.2-TEE` (line 554), `deepseek-ai/DeepSeek-V3.1-TEE` (line 554), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 554), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 554), `Qwen/Qwen3.5-397B-A17B-TEE` (line 554), `Qwen/Qwen3-32B-TEE` (line 554), `google/gemma-4-31B-turbo-TEE` (line 554), `google/gemma-4-31b-it` (line 1825), `deepseek/deepseek-v3.2` (line 1825), `deepseek/deepseek-chat-v3.1` (line 1825), `deepseek/deepseek-chat-v3-0324` (line 1825), `openai/gpt-oss-120b` (line 1825), `moonshotai/kimi-k2.5` (line 1825), `qwen/qwen3-32b` (line 1825).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 554](agent.py#L554); [moonshotai/Kimi-K2.5-TEE, line 554](agent.py#L554); [deepseek-ai/DeepSeek-V3.2-TEE, line 554](agent.py#L554); [deepseek-ai/DeepSeek-V3.1-TEE, line 554](agent.py#L554); [deepseek-ai/DeepSeek-V3-0324-TEE, line 554](agent.py#L554); [deepseek-ai/DeepSeek-R1-0528-TEE, line 554](agent.py#L554); [Qwen/Qwen3.5-397B-A17B-TEE, line 554](agent.py#L554); [Qwen/Qwen3-32B-TEE, line 554](agent.py#L554).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 592](agent.py#L592); [view, line 611](agent.py#L611); [find_products, line 1940](agent.py#L1940); [view_products, line 1966](agent.py#L1966); [find_products, line 4378](agent.py#L4378); [view_products, line 4406](agent.py#L4406); [trigger_llm, line 1899](agent.py#L1899); [trigger_llm, line 4326](agent.py#L4326).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_ensure_shared_tools, line 131](agent.py#L131); [promptfy_price, line 708](agent.py#L708); [add_tool_result, line 737](agent.py#L737); [promptfy_price, line 1804](agent.py#L1804); [promptfy_price, line 3960](agent.py#L3960); [run_voucher_lane, line 6253](agent.py#L6253); [_restore_prefixed_identity_p, line 1328](agent.py#L1328); [_restore_prefixed_identity_s, line 3399](agent.py#L3399).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 58](agent.py#L58); [/search/view_product_information, line 63](agent.py#L63).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 5742](agent.py#L5742).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
