# wonder — version 6

Version: `06a45460-d404-7e65-8000-11c3b53c623d`. SHA-256: `ba18fa454dc3bc7e0b709175c6c66f58248074bd2682b073ea7ca28a038013b7`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 17,702 lines, 1154 function/method definitions and 110 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 17692](agent.py#L17692).

Class structure: [_ak](agent.py#L112), [_j](agent.py#L320), [_bd](agent.py#L335), [_bt](agent.py#L347), [_cm](agent.py#L368), [_et](agent.py#L455), [_p_JsonModel](agent.py#L523), [_p_SubQuery](agent.py#L580), [_p_VoucherOption](agent.py#L603), [_ab](agent.py#L612), [_p_SearchOption](agent.py#L620), [_p_Product](agent.py#L671), [_p_Weight](agent.py#L756), [_ac](agent.py#L794), [_u](agent.py#L873), [_h](agent.py#L1003) (first 16 classes).

Observed service route literals: `/search/find_product` (line 8749), `/search/view_product_information` (line 81), `/inference/chat/completions` (line 9626).

Observed model literals: `moonshotai/kimi-k2.6` (line 876), `moonshotai/kimi-k2.5` (line 876), `z-ai/glm-5.1` (line 876), `z-ai/glm-5` (line 876), `qwen/qwen3.5-397b-a17b` (line 876), `deepseek/deepseek-v3.2` (line 876), `deepseek/deepseek-chat-v3.1` (line 876), `deepseek/deepseek-chat-v3-0324` (line 876), `deepseek/deepseek-r1-0528` (line 876), `google/gemma-4-31b-it` (line 876), `qwen/qwen3-32b` (line 876), `openai/gpt-oss-120b` (line 877).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/kimi-k2.6, line 876](agent.py#L876); [moonshotai/kimi-k2.5, line 876](agent.py#L876); [z-ai/glm-5.1, line 876](agent.py#L876); [z-ai/glm-5, line 876](agent.py#L876); [qwen/qwen3.5-397b-a17b, line 876](agent.py#L876); [deepseek/deepseek-v3.2, line 876](agent.py#L876); [deepseek/deepseek-chat-v3.1, line 876](agent.py#L876); [deepseek/deepseek-chat-v3-0324, line 876](agent.py#L876).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [callApi, line 8954](agent.py#L8954); [voucherCallApi, line 11933](agent.py#L11933); [acquire, line 16350](agent.py#L16350); [acquire, line 16701](agent.py#L16701); [acquire, line 17023](agent.py#L17023); [_sleep_backoff, line 9880](agent.py#L9880); [block_until_slot, line 17349](agent.py#L17349); [_sleep_for_tool_gap, line 17357](agent.py#L17357).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_p_agent_main, line 3577](agent.py#L3577); [_s_agent_main, line 6634](agent.py#L6634); [_br, line 17408](agent.py#L17408); [_gg, line 17428](agent.py#L17428); [_du, line 17441](agent.py#L17441); [_d, line 10](agent.py#L10); [promptfy_price, line 1273](agent.py#L1273); [__llm_batch_scores__, line 2079](agent.py#L2079).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 8749](agent.py#L8749); [/search/view_product_information, line 81](agent.py#L81).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__alt_probe_deep__, line 2095](agent.py#L2095); [__probe_time_ok__, line 2176](agent.py#L2176); [__verify_probe__, line 2760](agent.py#L2760); [__probe_price_edges__, line 2989](agent.py#L2989); [__deep_probe_rows__, line 5557](agent.py#L5557); [__probe_time_ok__, line 5679](agent.py#L5679); [__probe_price_edges__, line 6130](agent.py#L6130); [productProbeTimeOk, line 9677](agent.py#L9677).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
