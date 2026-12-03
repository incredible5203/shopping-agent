# Iamtop — version 2

Version: `06a5cf52-9c98-7773-8000-27e8a6e48850`. SHA-256: `53988822ddcb4ca02d761c70c822a5ff52b18a9fbd8781a2cf71bfea38285dee`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,009 lines, 403 function/method definitions and 53 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7998](agent.py#L7998).

Class structure: [ShoppingTaskType](agent.py#L201), [Vocab](agent.py#L225), [JsonModel](agent.py#L265), [SubQuery](agent.py#L315), [VoucherOption](agent.py#L329), [QueryInfo](agent.py#L337), [SearchOption](agent.py#L344), [Product](agent.py#L379), [Weight](agent.py#L444), [TextCodec](agent.py#L491), [MiscUtil](agent.py#L531), [EngineUtil](agent.py#L553), [ProxyUtil](agent.py#L791), [SegTree](agent.py#L982), [Debugger](agent.py#L1026), [Prompt](agent.py#L1072) (first 16 classes).

Observed service route literals: `/search/find_product` (line 144), `/search/view_product_information` (line 148), `/inference/chat/completions` (line 878).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 794), `moonshotai/Kimi-K2.5-TEE` (line 794), `Qwen/Qwen3.5-397B-A17B-TEE` (line 796), `deepseek-ai/DeepSeek-V3.2-TEE` (line 798), `deepseek-ai/DeepSeek-V3.1-TEE` (line 798), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 798), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 798), `google/gemma-4-31B-turbo-TEE` (line 799), `Qwen/Qwen3-32B-TEE` (line 799), `google/gemma-4-31b-it` (line 802), `deepseek/deepseek-v3.2` (line 802), `deepseek/deepseek-chat-v3.1` (line 802), `deepseek/deepseek-chat-v3-0324` (line 802), `openai/gpt-oss-120b` (line 803), `moonshotai/kimi-k2.5` (line 803), `qwen/qwen3-32b` (line 803).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 794](agent.py#L794); [moonshotai/Kimi-K2.5-TEE, line 794](agent.py#L794); [Qwen/Qwen3.5-397B-A17B-TEE, line 796](agent.py#L796); [deepseek-ai/DeepSeek-V3.2-TEE, line 798](agent.py#L798); [deepseek-ai/DeepSeek-V3.1-TEE, line 798](agent.py#L798); [deepseek-ai/DeepSeek-V3-0324-TEE, line 798](agent.py#L798); [deepseek-ai/DeepSeek-R1-0528-TEE, line 798](agent.py#L798); [google/gemma-4-31B-turbo-TEE, line 799](agent.py#L799).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [view_products, line 926](agent.py#L926); [find_products, line 980](agent.py#L980); [view_products, line 5279](agent.py#L5279); [find_products, line 5333](agent.py#L5333); [trigger_llm, line 880](agent.py#L880); [trigger_llm, line 5207](agent.py#L5207).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 704](agent.py#L704); [promptfy_price, line 4972](agent.py#L4972); [__arm_stopwatch__, line 2611](agent.py#L2611); [__consult_watch__, line 2616](agent.py#L2616); [__consult_watch__, line 2619](agent.py#L2619); [__enact_filter__, line 2636](agent.py#L2636); [__enact_filter__, line 2639](agent.py#L2639); [__enact_search__, line 2679](agent.py#L2679).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 144](agent.py#L144); [/search/view_product_information, line 148](agent.py#L148).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [dyad_QueryPipeline._ascertain_task_type, line 7934](agent.py#L7934); [QueryPipeline._ascertain_task_type, line 7978](agent.py#L7978).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 2503](agent.py#L2503); [attr_line_ok, line 2515](agent.py#L2515); [prep_attr_combs, line 2545](agent.py#L2545); [__probe_filtered_combo__, line 3205](agent.py#L3205).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
