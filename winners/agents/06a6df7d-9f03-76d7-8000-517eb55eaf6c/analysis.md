# YSL — version 16

Version: `06a6df7d-9f03-76d7-8000-517eb55eaf6c`. SHA-256: `b1379d225d483dd08650d10110ee2a681a35a26ef2b3ea840e38ff7cf2d612a5`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,038 lines, 511 function/method definitions and 70 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 8027](agent.py#L8027).

Class structure: [P_ShoppingTaskType](agent.py#L97), [P_Vocab](agent.py#L117), [P_JsonModel](agent.py#L128), [P_VoucherOption](agent.py#L185), [P_SubQuery](agent.py#L207), [P_SearchOption](agent.py#L228), [P_Weight](agent.py#L281), [P_Product](agent.py#L320), [P_QueryInfo](agent.py#L385), [P_MiscUtil](agent.py#L395), [P_EngineUtil](agent.py#L473), [P_ProxyUtil](agent.py#L638), [P_Debugger](agent.py#L801), [P_PromptTemplates](agent.py#L854), [P_PromptParsers](agent.py#L862), [P_Prompt](agent.py#L1020) (first 16 classes).

Observed service route literals: `/search/find_product` (line 30), `/search/view_product_information` (line 35), `/inference/chat/completions` (line 717).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 654), `Qwen/Qwen3.5-397B-A17B-TEE` (line 654), `deepseek-ai/DeepSeek-V3.2-TEE` (line 654), `deepseek-ai/DeepSeek-V3.1-TEE` (line 654), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 654), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 654), `google/gemma-4-31B-turbo-TEE` (line 654), `Qwen/Qwen3-32B-TEE` (line 654), `deepseek/deepseek-v3.2` (line 657), `google/gemma-4-31b-it` (line 657).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 654](agent.py#L654); [Qwen/Qwen3.5-397B-A17B-TEE, line 654](agent.py#L654); [deepseek-ai/DeepSeek-V3.2-TEE, line 654](agent.py#L654); [deepseek-ai/DeepSeek-V3.1-TEE, line 654](agent.py#L654); [deepseek-ai/DeepSeek-V3-0324-TEE, line 654](agent.py#L654); [deepseek-ai/DeepSeek-R1-0528-TEE, line 654](agent.py#L654); [google/gemma-4-31B-turbo-TEE, line 654](agent.py#L654); [Qwen/Qwen3-32B-TEE, line 654](agent.py#L654).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 766](agent.py#L766); [view_products, line 790](agent.py#L790); [find_products, line 2895](agent.py#L2895); [view_products, line 2919](agent.py#L2919); [find_products, line 5546](agent.py#L5546); [view_products, line 5570](agent.py#L5570); [trigger_llm, line 724](agent.py#L724); [trigger_llm, line 2853](agent.py#L2853).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 621](agent.py#L621); [promptfy_price, line 2746](agent.py#L2746); [promptfy_price, line 5356](agent.py#L5356); [__salvage__, line 7911](agent.py#L7911).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 30](agent.py#L30); [/search/view_product_information, line 35](agent.py#L35).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [P_QueryPipeline._identify_task_type, line 7969](agent.py#L7969); [S_QueryPipeline._identify_task_type, line 7990](agent.py#L7990); [V_QueryPipeline._identify_task_type, line 8011](agent.py#L8011).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 6640](agent.py#L6640); [attr_line_ok, line 6658](agent.py#L6658); [prep_attr_combs, line 6711](agent.py#L6711); [__probe_price_edges__, line 7468](agent.py#L7468).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
