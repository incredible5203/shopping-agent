# dominate — version 9

Version: `06a4c98d-d730-7fd7-8000-95be47becfd0`. SHA-256: `4c594314eee7042f24012d5534f1e5d81bf12ee489700677abc6302d716640bf`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,505 lines, 398 function/method definitions and 51 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7484](agent.py#L7484).

Class structure: [P_UG18_CoreShared](agent.py#L85), [P_UG18_AttributeSkuProbe](agent.py#L418), [P_UG18_ProductSearchSpecialist](agent.py#L479), [P_UG18_CoreSharedExtensions](agent.py#L1221), [P_UG18_NumericAttributeParser](agent.py#L1356), [P_UG18_TaskClassificationHeuristics](agent.py#L1479), [S_Prompt](agent.py#L1555), [S_Challenge](agent.py#L1711), [S_Vocab](agent.py#L1725), [S_JsonModel](agent.py#L1737), [S_SubQuery](agent.py#L1790), [S_VoucherOption](agent.py#L1809), [S_QueryInfo](agent.py#L1818), [S_SearchOption](agent.py#L1826), [S_Product](agent.py#L1867), [S_Weight](agent.py#L1933) (first 16 classes).

Observed service route literals: `/search/find_product` (line 534), `/search/view_product_information` (line 555), `/inference/chat/completions` (line 756).

Observed model literals: `google/gemma-4-31b-it` (line 741), `deepseek/deepseek-v3.2` (line 744), `moonshotai/kimi-k2.5` (line 745), `deepseek/deepseek-chat-v3.1` (line 2022), `moonshotai/Kimi-K2.6-TEE` (line 4997), `moonshotai/Kimi-K2.5-TEE` (line 4997), `Qwen/Qwen3.5-397B-A17B-TEE` (line 4999), `deepseek-ai/DeepSeek-V3.2-TEE` (line 5001), `deepseek-ai/DeepSeek-V3.1-TEE` (line 5001), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 5001), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 5001), `google/gemma-4-31B-turbo-TEE` (line 5002), `Qwen/Qwen3-32B-TEE` (line 5002), `deepseek/deepseek-chat-v3-0324` (line 5005), `openai/gpt-oss-120b` (line 5006), `qwen/qwen3-32b` (line 5006).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [google/gemma-4-31b-it, line 741](agent.py#L741); [deepseek/deepseek-v3.2, line 744](agent.py#L744); [moonshotai/kimi-k2.5, line 745](agent.py#L745); [deepseek/deepseek-chat-v3.1, line 2022](agent.py#L2022); [moonshotai/Kimi-K2.6-TEE, line 4997](agent.py#L4997); [moonshotai/Kimi-K2.5-TEE, line 4997](agent.py#L4997); [Qwen/Qwen3.5-397B-A17B-TEE, line 4999](agent.py#L4999); [deepseek-ai/DeepSeek-V3.2-TEE, line 5001](agent.py#L5001).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [P_UG18_P_inference, line 774](agent.py#L774); [find_products, line 2090](agent.py#L2090); [view_products, line 2111](agent.py#L2111); [find_products, line 5169](agent.py#L5169); [view_products, line 5198](agent.py#L5198); [trigger_llm, line 2055](agent.py#L2055); [trigger_llm, line 5081](agent.py#L5081).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [P_UG18_P_agent_main, line 1345](agent.py#L1345); [promptfy_price, line 2347](agent.py#L2347); [__verify_shortlist__, line 3007](agent.py#L3007); [__build_targeted_sos_llm__, line 3120](agent.py#L3120); [promptfy_price, line 5447](agent.py#L5447).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 534](agent.py#L534); [/search/view_product_information, line 555](agent.py#L555).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [S_Agent.__identify_challenge__, line 7434](agent.py#L7434); [V_Agent.__identify_challenge__, line 7464](agent.py#L7464).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [format_verification_probe, line 361](agent.py#L361); [__weigh_attr_valid__, line 2810](agent.py#L2810).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
