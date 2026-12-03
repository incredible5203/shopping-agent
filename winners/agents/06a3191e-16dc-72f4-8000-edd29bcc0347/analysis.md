# deep_blue — version 1

Version: `06a3191e-16dc-72f4-8000-edd29bcc0347`. SHA-256: `0e150b969bef8ddbce48c9bbc22fac991d3662f6f768f67ed45bee9c88b0efd6`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,908 lines, 688 function/method definitions and 45 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11897](agent.py#L11897).

Class structure: [InferenceProfileMatrix](agent.py#L177), [ProxyInteractionLedger](agent.py#L288), [RateLimiter](agent.py#L307), [TracedProxy](agent.py#L340), [CatalogToolFacade](agent.py#L514), [LexicalIngressScanner](agent.py#L1311), [UniqueListingBuffer](agent.py#L1423), [RunwayClockMarks](agent.py#L1487), [SessionTape](agent.py#L1540), [PipeCtx](agent.py#L1544), [InferenceModelRegistry](agent.py#L1754), [AclTraceBuffer](agent.py#L1822), [ShopRateLimiter](agent.py#L1894), [ShopTracedProxy](agent.py#L1952), [ShopResult](agent.py#L3372), [ShopPipeCtx](agent.py#L3382) (first 16 classes).

Observed service route literals: `/search/find_product` (line 28), `/inference/chat/completions` (line 93), `/search/view_product_information` (line 546).

Observed model literals: `google/gemma-4-31B-turbo-TEE` (line 7184), `deepseek-ai/DeepSeek-V3.1-TEE` (line 7185), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 7186), `deepseek/deepseek-v3.2` (line 174), `google/gemma-4-31b-it` (line 174), `deepseek/deepseek-chat-v3.1` (line 174).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [google/gemma-4-31B-turbo-TEE, line 7184](agent.py#L7184); [deepseek-ai/DeepSeek-V3.1-TEE, line 7185](agent.py#L7185); [deepseek-ai/DeepSeek-V3-0324-TEE, line 7186](agent.py#L7186); [deepseek/deepseek-v3.2, line 174](agent.py#L174); [google/gemma-4-31b-it, line 174](agent.py#L174); [deepseek/deepseek-chat-v3.1, line 174](agent.py#L174).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [callApi, line 385](agent.py#L385); [voucherCallApi, line 4312](agent.py#L4312); [acquire, line 337](agent.py#L337); [acquire, line 1949](agent.py#L1949); [_sleep_backoff, line 2025](agent.py#L2025); [acquire, line 4264](agent.py#L4264); [block_until_slot, line 7159](agent.py#L7159); [run_tool, line 7165](agent.py#L7165).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_alt_choose_id_via_model, line 100](agent.py#L100); [safeScore, line 1209](agent.py#L1209); [mTopAlternativesForNarration, line 1286](agent.py#L1286); [pipeWeighSingle, line 1602](agent.py#L1602); [enrichListings, line 2284](agent.py#L2284); [shopSafeScore, line 2696](agent.py#L2696); [voucherEnrichListings, line 4500](agent.py#L4500); [voucherSafeScore, line 4912](agent.py#L4912).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 28](agent.py#L28); [/search/view_product_information, line 546](agent.py#L546).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_alt_deep_probe, line 113](agent.py#L113); [productProbeTimeOk, line 1481](agent.py#L1481); [productVerificationProbe, line 1614](agent.py#L1614); [catalogProbeIngestFind, line 1664](agent.py#L1664); [probeEdges, line 5138](agent.py#L5138); [probeEdgesBase, line 5141](agent.py#L5141); [probeEdgesShop, line 5159](agent.py#L5159); [score_listing_attribute_overlap, line 7856](agent.py#L7856).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
