# CartBenchmark — version 14

Version: `06a7c239-656d-77e0-8000-ff4400096fba`. SHA-256: `c77d2353a3652f3669e4313e883f6eef08d6275a087afa9731ac9ad6a748558d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 13,073 lines, 680 function/method definitions and 91 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 13055](agent.py#L13055).

Class structure: [YK_ShoppingTaskType](agent.py#L120), [YK_Vocab](agent.py#L143), [YK_JsonModel](agent.py#L210), [YK_SubQuery](agent.py#L282), [YK_VoucherOption](agent.py#L303), [YK_QueryInfo](agent.py#L312), [YK_SearchOption](agent.py#L322), [YK_Product](agent.py#L383), [YK_Weight](agent.py#L472), [YK_MiscUtil](agent.py#L560), [YK_EngineUtil](agent.py#L647), [YK_ProxyUtil](agent.py#L958), [YK_SegTree](agent.py#L1255), [YK_Debugger](agent.py#L1316), [YK_Prompt](agent.py#L1378), [YK_SearchSession](agent.py#L2281) (first 16 classes).

Observed service route literals: `/search/find_product` (line 49), `/search/view_product_information` (line 54), `/inference/chat/completions` (line 12569).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 961), `moonshotai/Kimi-K2.5-TEE` (line 961), `Qwen/Qwen3.5-397B-A17B-TEE` (line 963), `deepseek-ai/DeepSeek-V3.2-TEE` (line 965), `deepseek-ai/DeepSeek-V3.1-TEE` (line 965), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 965), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 965), `google/gemma-4-31B-turbo-TEE` (line 966), `Qwen/Qwen3-32B-TEE` (line 966), `google/gemma-4-31b-it` (line 969), `deepseek/deepseek-v3.2` (line 969), `deepseek/deepseek-chat-v3.1` (line 969), `deepseek/deepseek-chat-v3-0324` (line 969), `openai/gpt-oss-120b` (line 970), `moonshotai/kimi-k2.5` (line 970), `qwen/qwen3-32b` (line 970).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 961](agent.py#L961); [moonshotai/Kimi-K2.5-TEE, line 961](agent.py#L961); [Qwen/Qwen3.5-397B-A17B-TEE, line 963](agent.py#L963); [deepseek-ai/DeepSeek-V3.2-TEE, line 965](agent.py#L965); [deepseek-ai/DeepSeek-V3.1-TEE, line 965](agent.py#L965); [deepseek-ai/DeepSeek-V3-0324-TEE, line 965](agent.py#L965); [deepseek-ai/DeepSeek-R1-0528-TEE, line 965](agent.py#L965); [google/gemma-4-31B-turbo-TEE, line 966](agent.py#L966).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [invoke_registered_sandbox_tool_with_retry, line 12518](agent.py#L12518); [call_api, line 12727](agent.py#L12727); [find_products, line 1179](agent.py#L1179); [view_products, line 1207](agent.py#L1207); [view_products, line 6455](agent.py#L6455); [find_products, line 6509](agent.py#L6509); [search, line 10212](agent.py#L10212); [view, line 10238](agent.py#L10238).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [LP__alt_quiet_probe, line 12060](agent.py#L12060); [LP__alt_model_choose, line 12588](agent.py#L12588); [LP__enrich_listings, line 12776](agent.py#L12776); [promptfy_price, line 943](agent.py#L943); [_voucher_clause_ok, line 3089](agent.py#L3089); [promptfy_price, line 6233](agent.py#L6233); [promptfy_price, line 10494](agent.py#L10494); [__gate_combo_still_valid__, line 4766](agent.py#L4766).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 49](agent.py#L49); [/search/view_product_information, line 54](agent.py#L54).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [it_QueryPipeline._ascertain_task_type, line 13017](agent.py#L13017); [LP_Agent.__classify__, line 13040](agent.py#L13040).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [LP__alt_quiet_probe, line 12054](agent.py#L12054); [LP__alt_probe_product, line 12611](agent.py#L12611); [attr_key_bonus, line 7981](agent.py#L7981); [attr_line_ok, line 7993](agent.py#L7993); [prep_attr_combs, line 8023](agent.py#L8023); [__probe_filtered_combo__, line 8683](agent.py#L8683); [_probe, line 12622](agent.py#L12622).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
