# power — version 19

Version: `06a81dcd-2ce8-7259-8000-2b8a1478efa3`. SHA-256: `f92acbe2f5704350e32578109077ca99a7dd7fda315ccc83d5c1e1bfec0d5748`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,935 lines, 621 function/method definitions and 69 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 9915](agent.py#L9915).

Class structure: [LP_ShoppingTaskType](agent.py#L89), [LP_Specs](agent.py#L104), [LP_JsonModel](agent.py#L194), [LP_SubQuery](agent.py#L251), [LP_VoucherOption](agent.py#L272), [LP_QueryInfo](agent.py#L281), [LP_SearchOption](agent.py#L290), [LP_Product](agent.py#L339), [LP_Weight](agent.py#L404), [LP_Support](agent.py#L441), [LP_Gateway](agent.py#L1096), [LP_Trace](agent.py#L1311), [LP_Session](agent.py#L1361), [LP_Planner](agent.py#L1633), [LP_Engine](agent.py#L2173), [LP_ProductEngine](agent.py#L2867) (first 16 classes).

Observed service route literals: `/search/find_product` (line 46), `/search/view_product_information` (line 50), `/inference/chat/completions` (line 1191), `/inference/chat/c` (line 4376).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 165), `Qwen/Qwen3.5-397B-A17B-TEE` (line 165), `deepseek-ai/DeepSeek-V3.2-TEE` (line 165), `google/gemma-4-31B-turbo-TEE` (line 165), `Qwen/Qwen3-32B-TEE` (line 165), `google/gemma-4-31b-it` (line 166), `deepseek/deepseek-v3.2` (line 166), `deepseek/deepseek-chat-v3.1` (line 166), `deepseek/deepseek-chat-v3-0324` (line 166), `openai/gpt-oss-120b` (line 166), `moonshotai/kimi-k2.6` (line 166), `qwen/qwen3-32b` (line 166), `Qwen/Qwen3.6-27B-TEE` (line 4306), `z-ai/glm-5.2` (line 4307), `qwen/qwen3.6-27b` (line 4307), `z-ai/glm-5.1` (line 4307), `qwen/qwen3.5-397b-a17b` (line 4307), `deepseek/deepseek-r1-0528` (line 4307).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 165](agent.py#L165); [Qwen/Qwen3.5-397B-A17B-TEE, line 165](agent.py#L165); [deepseek-ai/DeepSeek-V3.2-TEE, line 165](agent.py#L165); [google/gemma-4-31B-turbo-TEE, line 165](agent.py#L165); [Qwen/Qwen3-32B-TEE, line 165](agent.py#L165); [google/gemma-4-31b-it, line 166](agent.py#L166); [deepseek/deepseek-v3.2, line 166](agent.py#L166); [deepseek/deepseek-chat-v3.1, line 166](agent.py#L166).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1251](agent.py#L1251); [view_products, line 1280](agent.py#L1280); [find_products, line 4435](agent.py#L4435); [view_products, line 4458](agent.py#L4458); [find_products, line 7282](agent.py#L7282); [view_products, line 7310](agent.py#L7310); [trigger_llm, line 1198](agent.py#L1198); [trigger_llm, line 4383](agent.py#L4383).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [kak_self_route, line 9713](agent.py#L9713); [_product_pipeline_main, line 9838](agent.py#L9838); [_shop_pipeline_main, line 9871](agent.py#L9871); [_voucher_pipeline_main, line 9901](agent.py#L9901); [agent_main, line 9926](agent.py#L9926); [promptfy_price, line 728](agent.py#L728); [__so2_vsf__, line 2962](agent.py#L2962); [__so2_pick_with_judge__, line 2995](agent.py#L2995).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 46](agent.py#L46); [/search/view_product_information, line 50](agent.py#L50).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [LP_Planner._identify_task_type, line 9832](agent.py#L9832); [AT_QueryPipeline._identify_task_type, line 9865](agent.py#L9865); [KAK_QueryPipeline._identify_task_type, line 9895](agent.py#L9895).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 8389](agent.py#L8389); [attr_line_ok, line 8407](agent.py#L8407); [prep_attr_combs, line 8460](agent.py#L8460); [__probe_price_edges__, line 9228](agent.py#L9228).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
