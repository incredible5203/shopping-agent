# Nine_Spectrum — version 1

Version: `06a57937-c974-7333-8000-00ad801c2b82`. SHA-256: `52ad4d3ef9adf52b61982999b7abf9c20e1cf17b2dd860924a2d2619b58ff57b`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,112 lines, 237 function/method definitions and 31 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 46](agent.py#L46).

Class structure: [ShoppingTaskType](agent.py#L146), [Vocab](agent.py#L175), [HOO19_HardTokens](agent.py#L225), [HOO19_CoverageConsensus](agent.py#L350), [HOO19_PrecisionGate](agent.py#L401), [JsonModel](agent.py#L494), [SubQuery](agent.py#L566), [VoucherOption](agent.py#L587), [QueryInfo](agent.py#L596), [SearchOption](agent.py#L606), [Product](agent.py#L654), [Weight](agent.py#L742), [MiscUtil](agent.py#L811), [EngineUtil](agent.py#L898), [ProxyUtil](agent.py#L1190), [SegTree](agent.py#L1487) (first 16 classes).

Observed service route literals: `/search/find_product` (line 75), `/search/view_product_information` (line 80), `/inference/chat/completions` (line 1313).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1193), `moonshotai/Kimi-K2.5-TEE` (line 1193), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1195), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1197), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1197), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1197), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1197), `google/gemma-4-31B-turbo-TEE` (line 1198), `Qwen/Qwen3-32B-TEE` (line 1198), `google/gemma-4-31b-it` (line 1201), `deepseek/deepseek-v3.2` (line 1201), `deepseek/deepseek-chat-v3.1` (line 1201), `deepseek/deepseek-chat-v3-0324` (line 1201), `openai/gpt-oss-120b` (line 1202), `moonshotai/kimi-k2.5` (line 1202), `qwen/qwen3-32b` (line 1202).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1193](agent.py#L1193); [moonshotai/Kimi-K2.5-TEE, line 1193](agent.py#L1193); [Qwen/Qwen3.5-397B-A17B-TEE, line 1195](agent.py#L1195); [deepseek-ai/DeepSeek-V3.2-TEE, line 1197](agent.py#L1197); [deepseek-ai/DeepSeek-V3.1-TEE, line 1197](agent.py#L1197); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1197](agent.py#L1197); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1197](agent.py#L1197); [google/gemma-4-31B-turbo-TEE, line 1198](agent.py#L1198).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1411](agent.py#L1411); [view_products, line 1439](agent.py#L1439); [trigger_llm, line 1321](agent.py#L1321).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 1175](agent.py#L1175); [_vsf_shortlist, line 4651](agent.py#L4651); [_pick_with_judge, line 4704](agent.py#L4704).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 75](agent.py#L75); [/search/view_product_information, line 80](agent.py#L80).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 4924](agent.py#L4924).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
