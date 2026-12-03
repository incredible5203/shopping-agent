# green_oro — version 2

Version: `06a5b0f2-b93a-7e15-8000-d50b3232beee`. SHA-256: `04c1d6a5798a831885411406f9576f56bb71a279fccdcd0460925cbf44f1d367`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,788 lines, 395 function/method definitions and 54 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7777](agent.py#L7777).

Class structure: [ShoppingTaskType](agent.py#L89), [Vocab](agent.py#L113), [JsonModel](agent.py#L153), [SubQuery](agent.py#L203), [VoucherOption](agent.py#L217), [QueryInfo](agent.py#L225), [SearchOption](agent.py#L232), [Product](agent.py#L267), [Weight](agent.py#L332), [TextCodec](agent.py#L379), [MiscUtil](agent.py#L419), [EngineUtil](agent.py#L441), [ProxyUtil](agent.py#L679), [SegTree](agent.py#L870), [Debugger](agent.py#L914), [Prompt](agent.py#L960) (first 16 classes).

Observed service route literals: `/search/find_product` (line 32), `/search/view_product_information` (line 36), `/inference/chat/completions` (line 774).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 682), `moonshotai/Kimi-K2.5-TEE` (line 682), `Qwen/Qwen3.5-397B-A17B-TEE` (line 684), `deepseek-ai/DeepSeek-V3.2-TEE` (line 686), `deepseek-ai/DeepSeek-V3.1-TEE` (line 686), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 686), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 686), `google/gemma-4-31B-turbo-TEE` (line 687), `Qwen/Qwen3-32B-TEE` (line 687), `google/gemma-4-31b-it` (line 690), `deepseek/deepseek-v3.2` (line 690), `deepseek/deepseek-chat-v3.1` (line 690), `deepseek/deepseek-chat-v3-0324` (line 690), `openai/gpt-oss-120b` (line 691), `moonshotai/kimi-k2.5` (line 691), `qwen/qwen3-32b` (line 691).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 682](agent.py#L682); [moonshotai/Kimi-K2.5-TEE, line 682](agent.py#L682); [Qwen/Qwen3.5-397B-A17B-TEE, line 684](agent.py#L684); [deepseek-ai/DeepSeek-V3.2-TEE, line 686](agent.py#L686); [deepseek-ai/DeepSeek-V3.1-TEE, line 686](agent.py#L686); [deepseek-ai/DeepSeek-V3-0324-TEE, line 686](agent.py#L686); [deepseek-ai/DeepSeek-R1-0528-TEE, line 686](agent.py#L686); [google/gemma-4-31B-turbo-TEE, line 687](agent.py#L687).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 806](agent.py#L806); [view_products, line 826](agent.py#L826); [find_products, line 5098](agent.py#L5098); [view_products, line 5126](agent.py#L5126); [trigger_llm, line 776](agent.py#L776); [trigger_llm, line 5009](agent.py#L5009).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 667](agent.py#L667); [promptfy_price, line 4860](agent.py#L4860).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 32](agent.py#L32); [/search/view_product_information, line 36](agent.py#L36).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [spo_QueryPipeline._identify_task_type, line 7713](agent.py#L7713); [QueryPipeline._identify_task_type, line 7757](agent.py#L7757).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 2391](agent.py#L2391); [attr_line_ok, line 2403](agent.py#L2403); [prep_attr_combs, line 2433](agent.py#L2433); [__probe_price_edges__, line 3214](agent.py#L3214).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
