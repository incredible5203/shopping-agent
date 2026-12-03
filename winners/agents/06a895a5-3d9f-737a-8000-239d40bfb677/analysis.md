# Uak — version 2

Version: `06a895a5-3d9f-737a-8000-239d40bfb677`. SHA-256: `ce5d2eaeeead45fa8811377cea2b63b0b977a90f3982910d1a11d8ed0b65fc85`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,912 lines, 750 function/method definitions and 89 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12904](agent.py#L12904).

Class structure: [ppp_L_ShopEngine](agent.py#L46), [ppp_L_ShoppingTaskType](agent.py#L79), [ppp_L_Specs](agent.py#L92), [ppp_L_JsonModel](agent.py#L172), [ppp_L_SubQuery](agent.py#L209), [ppp_L_VoucherOption](agent.py#L222), [ppp_L_QueryInfo](agent.py#L230), [ppp_L_SearchOption](agent.py#L237), [ppp_L_Product](agent.py#L265), [ppp_L_Weight](agent.py#L315), [ppp_L_Support](agent.py#L343), [ppp_L_Gateway](agent.py#L826), [ppp_L_Trace](agent.py#L979), [ppp_L_Session](agent.py#L1010), [ppp_L_Planner](agent.py#L1220), [ppp_L_Engine](agent.py#L1569) (first 16 classes).

Observed service route literals: `/search/find_product` (line 50), `/search/view_product_information` (line 51), `/inference/chat/completions` (line 3368).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 144), `Qwen/Qwen3.5-397B-A17B-TEE` (line 144), `Qwen/Qwen3.6-27B-TEE` (line 144), `google/gemma-4-31B-turbo-TEE` (line 144), `deepseek-ai/DeepSeek-V3.2-TEE` (line 144), `Qwen/Qwen3-32B-TEE` (line 144), `deepseek-ai/DeepSeek-V3.1-TEE` (line 144), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 144), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 144), `z-ai/glm-5.2` (line 145), `moonshotai/kimi-k2.6` (line 145), `openai/gpt-oss-120b` (line 145), `z-ai/glm-5.1` (line 145), `google/gemma-4-31b-it` (line 145), `deepseek/deepseek-v3.2` (line 145), `qwen/qwen3.5-397b-a17b` (line 145), `qwen/qwen3.6-27b` (line 145), `deepseek/deepseek-chat-v3.1` (line 145), `deepseek/deepseek-chat-v3-0324` (line 145), `deepseek/deepseek-r1-0528` (line 145), `qwen/qwen3-32b` (line 145), `moonshotai/Kimi-K2.5-TEE` (line 9314), `moonshotai/kimi-k2.5` (line 9323).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 144](agent.py#L144); [Qwen/Qwen3.5-397B-A17B-TEE, line 144](agent.py#L144); [Qwen/Qwen3.6-27B-TEE, line 144](agent.py#L144); [google/gemma-4-31B-turbo-TEE, line 144](agent.py#L144); [deepseek-ai/DeepSeek-V3.2-TEE, line 144](agent.py#L144); [Qwen/Qwen3-32B-TEE, line 144](agent.py#L144); [deepseek-ai/DeepSeek-V3.1-TEE, line 144](agent.py#L144); [deepseek-ai/DeepSeek-V3-0324-TEE, line 144](agent.py#L144).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 930](agent.py#L930); [view_products, line 954](agent.py#L954); [find_products, line 3423](agent.py#L3423); [view_products, line 3450](agent.py#L3450); [find_products, line 9444](agent.py#L9444); [view_products, line 9464](agent.py#L9464); [trigger_llm, line 885](agent.py#L885); [_trigger_llm, line 3294](agent.py#L3294).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [vvv__bind_tool, line 12862](agent.py#L12862); [_bind_tool, line 12877](agent.py#L12877); [promptfy_price, line 569](agent.py#L569); [__so2_vsf__, line 2254](agent.py#L2254); [__so2_pick_with_judge__, line 2277](agent.py#L2277); [promptfy_price, line 3142](agent.py#L3142); [promptfy_price, line 9299](agent.py#L9299); [register_tool, line 34](agent.py#L34).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 50](agent.py#L50); [/search/view_product_information, line 51](agent.py#L51).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [vvv_vvv_QueryPipeline._identify_task_type, line 12832](agent.py#L12832); [ppp_L_Planner._identify_task_type, line 2470](agent.py#L2470); [ppp_L_Planner._try_voucher_rescue, line 2471](agent.py#L2471).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cross_attribute_pool, line 7547](agent.py#L7547); [_probe_shop_slot, line 7674](agent.py#L7674); [attr_key_bonus, line 11188](agent.py#L11188); [attr_line_ok, line 11200](agent.py#L11200); [prep_attr_combs, line 11230](agent.py#L11230); [__probe_price_edges__, line 12402](agent.py#L12402).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
