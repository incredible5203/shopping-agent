# ICAN — version 1

Version: `06a79f5e-3839-765d-8000-db67095c3ff3`. SHA-256: `bfda6e8aeccdd49dae3ce35eb4d82e28ed01fe4d9be52896fee691dade138b7c`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,813 lines, 616 function/method definitions and 73 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 9802](agent.py#L9802).

Class structure: [P_ShoppingTaskType](agent.py#L93), [P_Vocab](agent.py#L107), [P_JsonModel](agent.py#L117), [P_SubQuery](agent.py#L154), [P_VoucherOption](agent.py#L167), [P_QueryInfo](agent.py#L175), [P_SearchOption](agent.py#L182), [P_Product](agent.py#L210), [P_Weight](agent.py#L260), [P_MiscUtil](agent.py#L292), [P_EngineUtil](agent.py#L352), [P_ProxyUtil](agent.py#L633), [P_Debugger](agent.py#L832), [P_Prompt](agent.py#L871), [P_SearchSession](agent.py#L1485), [P_QueryPipeline](agent.py#L1705) (first 16 classes).

Observed service route literals: `/search/find_product` (line 31), `/search/view_product_information` (line 36), `/inference/chat/completions` (line 700).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 635), `Qwen/Qwen3.5-397B-A17B-TEE` (line 635), `Qwen/Qwen3.6-27B-TEE` (line 635), `google/gemma-4-31B-turbo-TEE` (line 635), `deepseek-ai/DeepSeek-V3.2-TEE` (line 635), `Qwen/Qwen3-32B-TEE` (line 635), `deepseek-ai/DeepSeek-V3.1-TEE` (line 635), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 635), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 635), `z-ai/glm-5.2` (line 638), `moonshotai/kimi-k2.6` (line 638), `openai/gpt-oss-120b` (line 638), `z-ai/glm-5.1` (line 638), `google/gemma-4-31b-it` (line 638), `deepseek/deepseek-v3.2` (line 638), `qwen/qwen3.5-397b-a17b` (line 638), `qwen/qwen3.6-27b` (line 638), `deepseek/deepseek-chat-v3.1` (line 638), `qwen/qwen3-32b` (line 638), `deepseek/deepseek-chat-v3-0324` (line 638), `deepseek/deepseek-r1-0528` (line 638).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 635](agent.py#L635); [Qwen/Qwen3.5-397B-A17B-TEE, line 635](agent.py#L635); [Qwen/Qwen3.6-27B-TEE, line 635](agent.py#L635); [google/gemma-4-31B-turbo-TEE, line 635](agent.py#L635); [deepseek-ai/DeepSeek-V3.2-TEE, line 635](agent.py#L635); [Qwen/Qwen3-32B-TEE, line 635](agent.py#L635); [deepseek-ai/DeepSeek-V3.1-TEE, line 635](agent.py#L635); [deepseek-ai/DeepSeek-V3-0324-TEE, line 635](agent.py#L635).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 747](agent.py#L747); [find_products, line 781](agent.py#L781); [view_products, line 802](agent.py#L802); [view_products, line 4026](agent.py#L4026); [find_products, line 4080](agent.py#L4080); [find_products, line 7259](agent.py#L7259); [view_products, line 7287](agent.py#L7287); [trigger_llm, line 706](agent.py#L706).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 621](agent.py#L621); [__verify_shortlist__, line 2506](agent.py#L2506); [__build_targeted_sos_llm__, line 2574](agent.py#L2574); [promptfy_price, line 3814](agent.py#L3814); [promptfy_price, line 7061](agent.py#L7061); [__salvage__, line 9685](agent.py#L9685).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 31](agent.py#L31); [/search/view_product_information, line 36](agent.py#L36).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [P_QueryPipeline._identify_task_type, line 9756](agent.py#L9756); [V_QueryPipeline._identify_task_type, line 9786](agent.py#L9786).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 5559](agent.py#L5559); [attr_line_ok, line 5571](agent.py#L5571); [prep_attr_combs, line 5601](agent.py#L5601); [__probe_filtered_combo__, line 6159](agent.py#L6159); [attr_key_bonus, line 8366](agent.py#L8366); [attr_line_ok, line 8384](agent.py#L8384); [prep_attr_combs, line 8437](agent.py#L8437); [__probe_price_edges__, line 9236](agent.py#L9236).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
