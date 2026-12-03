# iWillbeSUPER — version 1

Version: `06a99c24-0a16-7081-8000-b5c193904b0f`. SHA-256: `0fd66d07cb8b68f7573457ca05e007a8e41469834c9b703d82a22622b6f5f9ae`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 14,460 lines, 887 function/method definitions and 109 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 14436](agent.py#L14436).

Class structure: [PF_P_P_ShoppingTaskType](agent.py#L171), [PF_P_P_Vocab](agent.py#L195), [PF_P_P_JsonModel](agent.py#L209), [PF_P_P_SubQuery](agent.py#L269), [PF_P_P_VoucherOption](agent.py#L293), [PF_P_P_QueryInfo](agent.py#L305), [PF_P_P_SearchOption](agent.py#L316), [PF_P_P_Product](agent.py#L368), [PF_P_P_Weight](agent.py#L436), [PF_P_P_MiscUtil](agent.py#L483), [PF_P_P_EngineUtil](agent.py#L564), [PF_P_P_ProxyUtil](agent.py#L942), [PF_P_P_Debugger](agent.py#L1167), [PF_P_P_Prompt](agent.py#L1223), [PF_P_P_SearchSession](agent.py#L1394), [PF_P_P_QueryPipeline](agent.py#L1645) (first 16 classes).

Observed service route literals: `/search/find_product` (line 109), `/search/view_product_information` (line 117), `/inference/chat/completions` (line 7853).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 944), `Qwen/Qwen3.5-397B-A17B-TEE` (line 944), `Qwen/Qwen3.6-27B-TEE` (line 944), `google/gemma-4-31B-turbo-TEE` (line 944), `deepseek-ai/DeepSeek-V3.2-TEE` (line 944), `Qwen/Qwen3-32B-TEE` (line 944), `deepseek-ai/DeepSeek-V3.1-TEE` (line 944), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 944), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 944), `z-ai/glm-5.2` (line 945), `moonshotai/kimi-k2.6` (line 945), `openai/gpt-oss-120b` (line 945), `z-ai/glm-5.1` (line 945), `google/gemma-4-31b-it` (line 945), `deepseek/deepseek-v3.2` (line 945), `qwen/qwen3.5-397b-a17b` (line 945), `qwen/qwen3.6-27b` (line 945), `deepseek/deepseek-chat-v3.1` (line 945), `qwen/qwen3-32b` (line 945), `deepseek/deepseek-chat-v3-0324` (line 945), `deepseek/deepseek-r1-0528` (line 945), `moonshotai/Kimi-K2.5-TEE` (line 4860).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 944](agent.py#L944); [Qwen/Qwen3.5-397B-A17B-TEE, line 944](agent.py#L944); [Qwen/Qwen3.6-27B-TEE, line 944](agent.py#L944); [google/gemma-4-31B-turbo-TEE, line 944](agent.py#L944); [deepseek-ai/DeepSeek-V3.2-TEE, line 944](agent.py#L944); [Qwen/Qwen3-32B-TEE, line 944](agent.py#L944); [deepseek-ai/DeepSeek-V3.1-TEE, line 944](agent.py#L944); [deepseek-ai/DeepSeek-V3-0324-TEE, line 944](agent.py#L944).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1071](agent.py#L1071); [find_products, line 1111](agent.py#L1111); [view_products, line 1135](agent.py#L1135); [search, line 4908](agent.py#L4908); [view, line 4930](agent.py#L4930); [find_products, line 7882](agent.py#L7882); [view_products, line 7910](agent.py#L7910); [find_products, line 11810](agent.py#L11810).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_portfolio_restore_symbol, line 39](agent.py#L39); [_portfolio_restore_symbol, line 43](agent.py#L43); [PF_S__uncached_build_lane, line 10584](agent.py#L10584); [PF_S__uncached_build_lane, line 10614](agent.py#L10614); [PF_S_agent_main, line 4030](agent.py#L4030); [promptfy_price, line 922](agent.py#L922); [__verify_shortlist__, line 2553](agent.py#L2553); [__build_targeted_sos_llm__, line 2641](agent.py#L2641).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 109](agent.py#L109); [/search/view_product_information, line 117](agent.py#L117).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [PF_S_Agent.__run_newstart_shop__, line 10410](agent.py#L10410); [PF_P_P_QueryPipeline._identify_task_type, line 3540](agent.py#L3540); [PF_V_KAK_QueryPipeline._identify_task_type, line 14373](agent.py#L14373).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [PF_S_probe_token_stats, line 3920](agent.py#L3920); [_cross_attribute_pool, line 9992](agent.py#L9992); [_probe_shop_slot, line 10080](agent.py#L10080); [attr_key_bonus, line 12941](agent.py#L12941); [attr_line_ok, line 12959](agent.py#L12959); [prep_attr_combs, line 13012](agent.py#L13012); [__probe_price_edges__, line 13865](agent.py#L13865).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
