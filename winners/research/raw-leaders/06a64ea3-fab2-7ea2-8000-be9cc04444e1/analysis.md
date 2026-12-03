# madlol — version 1

Version: `06a64ea3-fab2-7ea2-8000-be9cc04444e1`. SHA-256: `798cf3017f1ab592acd7b880353489565dc8ee0f64c16c5da3bc4bf447192e2d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,445 lines, 523 function/method definitions and 83 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 141](agent.py#L141).

Class structure: [ShoppingTaskType](agent.py#L222), [Vocab](agent.py#L539), [JsonModel](agent.py#L1271), [SubQuery](agent.py#L1321), [VoucherOption](agent.py#L1335), [QueryInfo](agent.py#L1343), [SearchOption](agent.py#L1350), [Product](agent.py#L1385), [Weight](agent.py#L1758), [TextCodec](agent.py#L1805), [MiscUtil](agent.py#L1832), [EngineUtil](agent.py#L1848), [ProxyUtil](agent.py#L2285), [SegTree](agent.py#L3044), [Debugger](agent.py#L3088), [Prompt](agent.py#L3549) (first 16 classes).

Observed service route literals: `/search/find_product` (line 165), `/search/view_product_information` (line 169), `/inference/chat/completions` (line 2535).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 2288), `moonshotai/Kimi-K2.5-TEE` (line 2288), `Qwen/Qwen3.5-397B-A17B-TEE` (line 2290), `deepseek-ai/DeepSeek-V3.2-TEE` (line 2292), `deepseek-ai/DeepSeek-V3.1-TEE` (line 2292), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 2292), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 2292), `google/gemma-4-31B-turbo-TEE` (line 2293), `Qwen/Qwen3-32B-TEE` (line 2293), `google/gemma-4-31b-it` (line 2296), `deepseek/deepseek-v3.2` (line 2296), `deepseek/deepseek-chat-v3.1` (line 2296), `deepseek/deepseek-chat-v3-0324` (line 2296), `openai/gpt-oss-120b` (line 2297), `moonshotai/kimi-k2.5` (line 2297), `qwen/qwen3-32b` (line 2297).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 2288](agent.py#L2288); [moonshotai/Kimi-K2.5-TEE, line 2288](agent.py#L2288); [Qwen/Qwen3.5-397B-A17B-TEE, line 2290](agent.py#L2290); [deepseek-ai/DeepSeek-V3.2-TEE, line 2292](agent.py#L2292); [deepseek-ai/DeepSeek-V3.1-TEE, line 2292](agent.py#L2292); [deepseek-ai/DeepSeek-V3-0324-TEE, line 2292](agent.py#L2292); [deepseek-ai/DeepSeek-R1-0528-TEE, line 2292](agent.py#L2292); [google/gemma-4-31B-turbo-TEE, line 2293](agent.py#L2293).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [LnMw2_T__respect_tool_gap, line 3154](agent.py#L3154); [acquire, line 3205](agent.py#L3205); [find_products, line 2407](agent.py#L2407); [view_products, line 2427](agent.py#L2427); [search, line 6140](agent.py#L6140); [view, line 6162](agent.py#L6162); [find_products, line 1701](agent.py#L1701); [view_products, line 1734](agent.py#L1734).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 2074](agent.py#L2074); [LnTc1_P__safe_inference_post, line 2536](agent.py#L2536); [LnTc1__zn1p_safe_heuristic_score, line 2667](agent.py#L2667); [LnMw2_T__log_pipeline_event, line 3147](agent.py#L3147); [_product_vsf_filter, line 7175](agent.py#L7175); [active_inference_provider, line 1475](agent.py#L1475); [default_llm_priorities, line 1485](agent.py#L1485); [get_llm_priorities, line 1499](agent.py#L1499).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 165](agent.py#L165); [/search/view_product_information, line 169](agent.py#L169).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [LnTc1__zn1p_probe_price_edges, line 3006](agent.py#L3006); [LnTc1__zn1p_probe_price_edges_base, line 3009](agent.py#L3009); [LnTc1__zn1p_probe_price_edges_in_shop, line 3027](agent.py#L3027); [LnSk2_V_hundred_probe_edges, line 5751](agent.py#L5751); [LnSk2_V_enrich_probe_edges_base, line 5754](agent.py#L5754); [LnSk2_V_identify_probe_edges_shop, line 5772](agent.py#L5772); [attr_key_bonus, line 6247](agent.py#L6247); [attr_line_ok, line 6259](agent.py#L6259).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
