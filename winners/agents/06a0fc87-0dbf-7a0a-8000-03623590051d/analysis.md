# duty — version 1

Version: `06a0fc87-0dbf-7a0a-8000-03623590051d`. SHA-256: `e455a22353a4cd7c71d6316ae6f54bc52da9714bbaef4324763a93ab4c25983d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 3,611 lines, 249 function/method definitions and 19 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 3609](agent.py#L3609).

Class structure: [ModelConfig](agent.py#L21), [_WorkbenchConfig](agent.py#L38), [TraceManager](agent.py#L141), [_RateLimiter](agent.py#L200), [_TracedProxy](agent.py#L233), [InferenceEngine](agent.py#L262), [DataUtils](agent.py#L297), [_AnchorStrategy](agent.py#L1846), [_ShopResult](agent.py#L2165), [_PipeCtx](agent.py#L2173), [_BidirTwoSpecResolver](agent.py#L2312), [_ThreeSpecResolver](agent.py#L2454), [_VoucherResultEmitter](agent.py#L2671), [_SingleProductOrchestrator](agent.py#L2807), [_ShopQueryOrchestrator](agent.py#L2971), [_ShopVoucherOrchestrator](agent.py#L3223) (first 16 classes).

Observed service route literals: `/search/find_product` (line 42), `/search/view_product_information` (line 456), `/inference/chat/completions` (line 2087).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 17), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 17), `google/gemma-4-31B-turbo-TEE` (line 17), `deepseek/deepseek-v3.2` (line 18), `google/gemma-4-31b-it` (line 18), `deepseek/deepseek-chat-v3.1` (line 18).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 17](agent.py#L17); [deepseek-ai/DeepSeek-V3-0324-TEE, line 17](agent.py#L17); [google/gemma-4-31B-turbo-TEE, line 17](agent.py#L17); [deepseek/deepseek-v3.2, line 18](agent.py#L18); [google/gemma-4-31b-it, line 18](agent.py#L18); [deepseek/deepseek-chat-v3.1, line 18](agent.py#L18).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 230](agent.py#L230); [call_api, line 280](agent.py#L280); [call_api, line 292](agent.py#L292).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_enrich_listings, line 488](agent.py#L488); [_safe_score, line 918](agent.py#L918); [_uh_top_alternatives_for_narration, line 1030](agent.py#L1030); [_pipe_weigh_single, line 2270](agent.py#L2270); [_pipe_weigh_multi, line 2292](agent.py#L2292).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 42](agent.py#L42); [/search/view_product_information, line 456](agent.py#L456).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_score, line 583](agent.py#L583); [_case_attr_score, line 596](agent.py#L596); [_probe_edges, line 1311](agent.py#L1311); [_probe_edges_base, line 1314](agent.py#L1314); [_probe_edges_shop, line 1332](agent.py#L1332); [_attr_coverage, line 2107](agent.py#L2107); [_product_probe_time_ok, line 2135](agent.py#L2135); [_product_verification_probe, line 2757](agent.py#L2757).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
