# Yosiki — version 1

Version: `06a5b9e4-ddc4-723e-8000-727b6a82c7eb`. SHA-256: `51528f30b4d5a0e97134ed6ea7e5c4bc7531c141bf4fccbfa403986fb8d046ac`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,845 lines, 268 function/method definitions and 36 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 23](agent.py#L23).

Class structure: [ShoppingTaskType](agent.py#L129), [L1_PromptGuard](agent.py#L156), [L1_SoftRouter](agent.py#L176), [L1_PhaseBudget](agent.py#L209), [L1_GateUtil](agent.py#L226), [Vocab](agent.py#L366), [JsonModel](agent.py#L406), [SubQuery](agent.py#L456), [VoucherOption](agent.py#L470), [QueryInfo](agent.py#L478), [SearchOption](agent.py#L485), [Product](agent.py#L520), [Weight](agent.py#L585), [TextCodec](agent.py#L632), [MiscUtil](agent.py#L672), [EngineUtil](agent.py#L694) (first 16 classes).

Observed service route literals: `/search/find_product` (line 72), `/search/view_product_information` (line 76), `/inference/chat/completions` (line 1027).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 935), `moonshotai/Kimi-K2.5-TEE` (line 935), `Qwen/Qwen3.5-397B-A17B-TEE` (line 937), `deepseek-ai/DeepSeek-V3.2-TEE` (line 939), `deepseek-ai/DeepSeek-V3.1-TEE` (line 939), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 939), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 939), `google/gemma-4-31B-turbo-TEE` (line 940), `Qwen/Qwen3-32B-TEE` (line 940), `google/gemma-4-31b-it` (line 943), `deepseek/deepseek-v3.2` (line 943), `deepseek/deepseek-chat-v3.1` (line 943), `deepseek/deepseek-chat-v3-0324` (line 943), `openai/gpt-oss-120b` (line 944), `moonshotai/kimi-k2.5` (line 944), `qwen/qwen3-32b` (line 944).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 935](agent.py#L935); [moonshotai/Kimi-K2.5-TEE, line 935](agent.py#L935); [Qwen/Qwen3.5-397B-A17B-TEE, line 937](agent.py#L937); [deepseek-ai/DeepSeek-V3.2-TEE, line 939](agent.py#L939); [deepseek-ai/DeepSeek-V3.1-TEE, line 939](agent.py#L939); [deepseek-ai/DeepSeek-V3-0324-TEE, line 939](agent.py#L939); [deepseek-ai/DeepSeek-R1-0528-TEE, line 939](agent.py#L939); [google/gemma-4-31B-turbo-TEE, line 940](agent.py#L940).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1059](agent.py#L1059); [view_products, line 1079](agent.py#L1079); [trigger_llm, line 1029](agent.py#L1029).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 920](agent.py#L920); [__l1_vsf__, line 3520](agent.py#L3520); [__l1_pick_with_judge__, line 3564](agent.py#L3564).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 72](agent.py#L72); [/search/view_product_information, line 76](agent.py#L76).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 2677](agent.py#L2677); [attr_line_ok, line 2689](agent.py#L2689); [prep_attr_combs, line 2719](agent.py#L2719); [__probe_price_edges__, line 3750](agent.py#L3750).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
