# Lovelystar — version 1

Version: `06a65fc6-9d95-754b-8000-60829d7bba27`. SHA-256: `8a4a844b92fe854ba80f6b223c7ccb0372f1708c951d18d06cb92452b04ddeea`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 3 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,303 lines, 701 function/method definitions and 91 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12280](agent.py#L12280).

Class structure: [L_ShoppingTaskType](agent.py#L80), [L_Specs](agent.py#L93), [L_JsonModel](agent.py#L183), [L_SubQuery](agent.py#L235), [L_VoucherOption](agent.py#L253), [L_QueryInfo](agent.py#L261), [L_SearchOption](agent.py#L269), [L_Product](agent.py#L311), [L_Weight](agent.py#L370), [L_Support](agent.py#L402), [L_Gateway](agent.py#L1011), [L_Trace](agent.py#L1210), [L_Session](agent.py#L1252), [L_Planner](agent.py#L1501), [L_Engine](agent.py#L2015), [L_ProductEngine](agent.py#L2593) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3353), `/search/view_product_information` (line 3359), `/inference/chat/completions` (line 1096).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 155), `moonshotai/Kimi-K2.5-TEE` (line 155), `Qwen/Qwen3.5-397B-A17B-TEE` (line 155), `deepseek-ai/DeepSeek-V3.2-TEE` (line 155), `deepseek-ai/DeepSeek-V3.1-TEE` (line 155), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 155), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 155), `google/gemma-4-31B-turbo-TEE` (line 155), `Qwen/Qwen3-32B-TEE` (line 155), `google/gemma-4-31b-it` (line 156), `deepseek/deepseek-v3.2` (line 156), `deepseek/deepseek-chat-v3.1` (line 156), `deepseek/deepseek-chat-v3-0324` (line 156), `openai/gpt-oss-120b` (line 156), `moonshotai/kimi-k2.5` (line 156), `qwen/qwen3-32b` (line 156).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 155](agent.py#L155); [moonshotai/Kimi-K2.5-TEE, line 155](agent.py#L155); [Qwen/Qwen3.5-397B-A17B-TEE, line 155](agent.py#L155); [deepseek-ai/DeepSeek-V3.2-TEE, line 155](agent.py#L155); [deepseek-ai/DeepSeek-V3.1-TEE, line 155](agent.py#L155); [deepseek-ai/DeepSeek-V3-0324-TEE, line 155](agent.py#L155); [deepseek-ai/DeepSeek-R1-0528-TEE, line 155](agent.py#L155); [google/gemma-4-31B-turbo-TEE, line 155](agent.py#L155).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1155](agent.py#L1155); [view_products, line 1183](agent.py#L1183); [find_products, line 4451](agent.py#L4451); [view_products, line 4479](agent.py#L4479); [find_products, line 9444](agent.py#L9444); [view_products, line 9468](agent.py#L9468); [trigger_llm, line 1103](agent.py#L1103); [trigger_llm, line 4361](agent.py#L4361).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [P_agent_main_entry, line 12219](agent.py#L12219); [S_agent_main_entry, line 12249](agent.py#L12249); [V_agent_main_entry, line 12275](agent.py#L12275); [promptfy_price, line 672](agent.py#L672); [__so2_vsf__, line 2684](agent.py#L2684); [__so2_pick_with_judge__, line 2716](agent.py#L2716); [promptfy_price, line 4215](agent.py#L4215); [coverage_ok, line 8511](agent.py#L8511).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3353](agent.py#L3353); [/search/view_product_information, line 3359](agent.py#L3359).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [L_Planner._identify_task_type, line 3380](agent.py#L3380).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 10436](agent.py#L10436); [attr_line_ok, line 10451](agent.py#L10451); [prep_attr_combs, line 10500](agent.py#L10500); [__probe_price_edges__, line 11257](agent.py#L11257).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
