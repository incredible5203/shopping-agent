# genial — version 1

Version: `06a4019c-b7bc-7cbd-8000-518e55e122c6`. SHA-256: `12baf3e313033d31bb8333c59b5208fa5384b06643cb04b6605985c91ebe702e`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 15,957 lines, 1064 function/method definitions and 88 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 15946](agent.py#L15946).

Class structure: [ModelConfig](agent.py#L201), [_WorkbenchConfig](agent.py#L218), [TraceManager](agent.py#L321), [_RateLimiter](agent.py#L380), [_TracedProxy](agent.py#L413), [InferenceEngine](agent.py#L442), [DataUtils](agent.py#L477), [_AnchorStrategy](agent.py#L2024), [_ShopResult](agent.py#L2343), [_PipeCtx](agent.py#L2351), [_BidirTwoSpecResolver](agent.py#L2453), [_ThreeSpecResolver](agent.py#L2595), [_VoucherResultEmitter](agent.py#L2812), [EvaluatorSessionLog](agent.py#L2984), [AgentConfigRegistry](agent.py#L3022), [AgentSessionSettings](agent.py#L3046) (first 16 classes).

Observed service route literals: `/search/find_product` (line 12155), `/inference/chat/completions` (line 98), `/search/view_product_information` (line 636).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 197), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 197), `google/gemma-4-31B-turbo-TEE` (line 197), `deepseek/deepseek-v3.2` (line 198), `google/gemma-4-31b-it` (line 198), `deepseek/deepseek-chat-v3.1` (line 198), `openai/gpt-oss-120b` (line 3039).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 197](agent.py#L197); [deepseek-ai/DeepSeek-V3-0324-TEE, line 197](agent.py#L197); [google/gemma-4-31B-turbo-TEE, line 197](agent.py#L197); [deepseek/deepseek-v3.2, line 198](agent.py#L198); [google/gemma-4-31b-it, line 198](agent.py#L198); [deepseek/deepseek-chat-v3.1, line 198](agent.py#L198); [openai/gpt-oss-120b, line 3039](agent.py#L3039).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_wnd_call_api, line 12337](agent.py#L12337); [acquire, line 410](agent.py#L410); [call_api, line 460](agent.py#L460); [invoke_registered_sandbox_tool_with_retry, line 5344](agent.py#L5344); [acquire, line 5818](agent.py#L5818); [koko_acquire, line 8246](agent.py#L8246); [_koko_sleep_catalog_inter_call_gap, line 10635](agent.py#L10635); [acquire, line 12234](agent.py#L12234).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_alt_quiet_probe, line 58](agent.py#L58); [_alt_model_choose, line 105](agent.py#L105); [_enrich_listings, line 668](agent.py#L668); [_safe_score, line 1098](agent.py#L1098); [_uh_top_alternatives_for_narration, line 1208](agent.py#L1208); [_pipe_weigh_single, line 2411](agent.py#L2411); [_enrich_listings, line 12524](agent.py#L12524); [_safe_score, line 12958](agent.py#L12958).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 12155](agent.py#L12155); [/search/view_product_information, line 636](agent.py#L636).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_alt_quiet_probe, line 52](agent.py#L52); [_alt_probe_product, line 125](agent.py#L125); [_alt_probe_shop, line 144](agent.py#L144); [_alt_probe_voucher, line 168](agent.py#L168); [_attr_score, line 763](agent.py#L763); [_case_attr_score, line 776](agent.py#L776); [_probe_edges, line 1489](agent.py#L1489); [_probe_edges_base, line 1492](agent.py#L1492).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
