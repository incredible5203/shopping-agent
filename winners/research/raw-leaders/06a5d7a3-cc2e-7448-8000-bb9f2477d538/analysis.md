# ancestor — version 6

Version: `06a5d7a3-cc2e-7448-8000-bb9f2477d538`. SHA-256: `331e01348d659e3b6deb676892341d54769a2dd6682444388c27ae155f039572`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,033 lines, 417 function/method definitions and 70 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 8013](agent.py#L8013).

Class structure: [P_ShoppingTaskType](agent.py#L191), [P__LexicalVocab](agent.py#L211), [P__PolarityVocab](agent.py#L220), [P__DescriptiveVocab](agent.py#L224), [P__EquivalenceVocab](agent.py#L238), [P_Vocab](agent.py#L255), [P_JsonModel](agent.py#L261), [P_SubQuery](agent.py#L333), [P_VoucherOption](agent.py#L354), [P_QueryInfo](agent.py#L363), [P_SearchOption](agent.py#L373), [P_Product](agent.py#L421), [P_Weight](agent.py#L504), [P__NumberCoercion](agent.py#L567), [P__TextNormalizer](agent.py#L596), [P__ComboMath](agent.py#L609) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3662), `/search/view_product_information` (line 3666), `/inference/chat/completions` (line 1005).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 935), `moonshotai/Kimi-K2.5-TEE` (line 935), `Qwen/Qwen3.5-397B-A17B-TEE` (line 937), `deepseek-ai/DeepSeek-V3.2-TEE` (line 939), `deepseek-ai/DeepSeek-V3.1-TEE` (line 939), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 939), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 939), `google/gemma-4-31B-turbo-TEE` (line 940), `Qwen/Qwen3-32B-TEE` (line 940), `deepseek/deepseek-v3.2` (line 943), `deepseek/deepseek-chat-v3.1` (line 943), `deepseek/deepseek-chat-v3-0324` (line 943), `google/gemma-4-31b-it` (line 944), `openai/gpt-oss-120b` (line 944), `moonshotai/kimi-k2.5` (line 944), `qwen/qwen3-32b` (line 944).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 935](agent.py#L935); [moonshotai/Kimi-K2.5-TEE, line 935](agent.py#L935); [Qwen/Qwen3.5-397B-A17B-TEE, line 937](agent.py#L937); [deepseek-ai/DeepSeek-V3.2-TEE, line 939](agent.py#L939); [deepseek-ai/DeepSeek-V3.1-TEE, line 939](agent.py#L939); [deepseek-ai/DeepSeek-V3-0324-TEE, line 939](agent.py#L939); [deepseek-ai/DeepSeek-R1-0528-TEE, line 939](agent.py#L939); [google/gemma-4-31B-turbo-TEE, line 940](agent.py#L940).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1103](agent.py#L1103); [view_products, line 1131](agent.py#L1131); [find_products, line 4431](agent.py#L4431); [view_products, line 4451](agent.py#L4451); [trigger_llm, line 1013](agent.py#L1013); [trigger_llm, line 4401](agent.py#L4401).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [agent_main, line 8024](agent.py#L8024); [promptfy_price, line 885](agent.py#L885); [promptfy_price, line 4292](agent.py#L4292).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3662](agent.py#L3662); [/search/view_product_information, line 3666](agent.py#L3666).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__verify_probe__, line 3465](agent.py#L3465); [attr_key_bonus, line 6016](agent.py#L6016); [attr_line_ok, line 6028](agent.py#L6028); [prep_attr_combs, line 6058](agent.py#L6058); [__probe_price_edges__, line 6809](agent.py#L6809).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
