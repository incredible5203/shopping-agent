# beam — version 1

Version: `06a37e0f-b64f-7503-8000-9297e9b6221d`. SHA-256: `fdeaf2cf049f741fa820213349715e9f024579d855a3aac9727e96f3f259a4c8`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 15,946 lines, 1063 function/method definitions and 88 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 15935](agent.py#L15935).

Class structure: [ModelConfig](agent.py#L187), [_WorkbenchConfig](agent.py#L204), [TraceManager](agent.py#L307), [_RateLimiter](agent.py#L366), [_TracedProxy](agent.py#L399), [InferenceEngine](agent.py#L428), [DataUtils](agent.py#L463), [_AnchorStrategy](agent.py#L2012), [_ShopResult](agent.py#L2331), [_PipeCtx](agent.py#L2339), [_BidirTwoSpecResolver](agent.py#L2439), [_ThreeSpecResolver](agent.py#L2581), [_VoucherResultEmitter](agent.py#L2798), [EvaluatorSessionLog](agent.py#L2970), [AgentConfigRegistry](agent.py#L3008), [AgentSessionSettings](agent.py#L3032) (first 16 classes).

Observed service route literals: `/search/find_product` (line 12143), `/inference/chat/completions` (line 84), `/search/view_product_information` (line 622).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 183), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 183), `google/gemma-4-31B-turbo-TEE` (line 183), `deepseek/deepseek-v3.2` (line 184), `google/gemma-4-31b-it` (line 184), `deepseek/deepseek-chat-v3.1` (line 184), `openai/gpt-oss-120b` (line 3025).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 183](agent.py#L183); [deepseek-ai/DeepSeek-V3-0324-TEE, line 183](agent.py#L183); [google/gemma-4-31B-turbo-TEE, line 183](agent.py#L183); [deepseek/deepseek-v3.2, line 184](agent.py#L184); [google/gemma-4-31b-it, line 184](agent.py#L184); [deepseek/deepseek-chat-v3.1, line 184](agent.py#L184); [openai/gpt-oss-120b, line 3025](agent.py#L3025).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_wnd_call_api, line 12325](agent.py#L12325); [acquire, line 396](agent.py#L396); [call_api, line 446](agent.py#L446); [invoke_registered_sandbox_tool_with_retry, line 5332](agent.py#L5332); [acquire, line 5806](agent.py#L5806); [koko_acquire, line 8234](agent.py#L8234); [_koko_sleep_catalog_inter_call_gap, line 10623](agent.py#L10623); [acquire, line 12222](agent.py#L12222).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_alt_quiet_probe, line 58](agent.py#L58); [_alt_model_choose, line 91](agent.py#L91); [_enrich_listings, line 654](agent.py#L654); [_safe_score, line 1084](agent.py#L1084); [_uh_top_alternatives_for_narration, line 1196](agent.py#L1196); [_pipe_weigh_single, line 2399](agent.py#L2399); [_enrich_listings, line 12512](agent.py#L12512); [_safe_score, line 12946](agent.py#L12946).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 12143](agent.py#L12143); [/search/view_product_information, line 622](agent.py#L622).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_alt_quiet_probe, line 52](agent.py#L52); [_alt_probe_product, line 111](agent.py#L111); [_alt_probe_shop, line 130](agent.py#L130); [_alt_probe_voucher, line 154](agent.py#L154); [_attr_score, line 749](agent.py#L749); [_case_attr_score, line 762](agent.py#L762); [_probe_edges, line 1477](agent.py#L1477); [_probe_edges_base, line 1480](agent.py#L1480).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
