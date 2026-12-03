# Hey — version 4

Version: `06a89a18-1b97-7978-8000-e04fe3d8c420`. SHA-256: `1f5598f2e5112d892be175b892c798b8e9d66910d98a15f5919815b0e72ad584`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,261 lines, 724 function/method definitions and 83 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11243](agent.py#L11243).

Class structure: [Angel_P_ShopEngine](agent.py#L34), [Angel_P_ShoppingTaskType](agent.py#L67), [Angel_P_Specs](agent.py#L80), [Angel_P_JsonModel](agent.py#L160), [Angel_P_SubQuery](agent.py#L197), [Angel_P_VoucherOption](agent.py#L210), [Angel_P_QueryInfo](agent.py#L218), [Angel_P_SearchOption](agent.py#L225), [Angel_P_Product](agent.py#L253), [Angel_P_Weight](agent.py#L303), [Angel_P_Support](agent.py#L331), [Angel_P_Gateway](agent.py#L814), [Angel_P_Trace](agent.py#L967), [Angel_P_Session](agent.py#L998), [Angel_P_Planner](agent.py#L1208), [Angel_P_Engine](agent.py#L1557) (first 16 classes).

Observed service route literals: `/search/find_product` (line 38), `/search/view_product_information` (line 39), `/inference/chat/completions` (line 3207).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 132), `Qwen/Qwen3.5-397B-A17B-TEE` (line 132), `Qwen/Qwen3.6-27B-TEE` (line 132), `google/gemma-4-31B-turbo-TEE` (line 132), `deepseek-ai/DeepSeek-V3.2-TEE` (line 132), `Qwen/Qwen3-32B-TEE` (line 132), `deepseek-ai/DeepSeek-V3.1-TEE` (line 132), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 132), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 132), `z-ai/glm-5.2` (line 133), `moonshotai/kimi-k2.6` (line 133), `openai/gpt-oss-120b` (line 133), `z-ai/glm-5.1` (line 133), `google/gemma-4-31b-it` (line 133), `deepseek/deepseek-v3.2` (line 133), `qwen/qwen3.5-397b-a17b` (line 133), `qwen/qwen3.6-27b` (line 133), `deepseek/deepseek-chat-v3.1` (line 133), `deepseek/deepseek-chat-v3-0324` (line 133), `deepseek/deepseek-r1-0528` (line 133), `qwen/qwen3-32b` (line 133).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 132](agent.py#L132); [Qwen/Qwen3.5-397B-A17B-TEE, line 132](agent.py#L132); [Qwen/Qwen3.6-27B-TEE, line 132](agent.py#L132); [google/gemma-4-31B-turbo-TEE, line 132](agent.py#L132); [deepseek-ai/DeepSeek-V3.2-TEE, line 132](agent.py#L132); [Qwen/Qwen3-32B-TEE, line 132](agent.py#L132); [deepseek-ai/DeepSeek-V3.1-TEE, line 132](agent.py#L132); [deepseek-ai/DeepSeek-V3-0324-TEE, line 132](agent.py#L132).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 918](agent.py#L918); [view_products, line 942](agent.py#L942); [find_products, line 3246](agent.py#L3246); [view_products, line 3273](agent.py#L3273); [find_products, line 8047](agent.py#L8047); [view_products, line 8067](agent.py#L8067); [trigger_llm, line 873](agent.py#L873); [_trigger_llm, line 3145](agent.py#L3145).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 11256](agent.py#L11256); [promptfy_price, line 557](agent.py#L557); [__so2_vsf__, line 2242](agent.py#L2242); [__so2_pick_with_judge__, line 2265](agent.py#L2265); [promptfy_price, line 3037](agent.py#L3037); [promptfy_price, line 7922](agent.py#L7922); [decompose_query, line 9396](agent.py#L9396); [run, line 9466](agent.py#L9466).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 38](agent.py#L38); [/search/view_product_information, line 39](agent.py#L39).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [Angel_V_QueryPipeline._identify_task_type, line 11136](agent.py#L11136); [Angel_P_Planner._identify_task_type, line 2471](agent.py#L2471); [Angel_P_Planner._try_voucher_rescue, line 2472](agent.py#L2472); [Angel_S_QueryPipeline._identify_task_type, line 7266](agent.py#L7266).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cross_attribute_pool, line 6712](agent.py#L6712); [_probe_shop_slot, line 6808](agent.py#L6808); [attr_key_bonus, line 9676](agent.py#L9676); [attr_line_ok, line 9688](agent.py#L9688); [prep_attr_combs, line 9718](agent.py#L9718); [__probe_price_edges__, line 10769](agent.py#L10769).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
