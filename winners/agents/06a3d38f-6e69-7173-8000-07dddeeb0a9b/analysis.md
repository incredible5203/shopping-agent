# coastline — version 1

Version: `06a3d38f-6e69-7173-8000-07dddeeb0a9b`. SHA-256: `545bfcae4de5abf1263ce144a4f3588e79f651cf355edcec95e0c421073a1c4e`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,447 lines, 840 function/method definitions and 63 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12429](agent.py#L12429).

Class structure: [_PipelinePhaseTimer](agent.py#L102), [_ModelProvider](agent.py#L125), [_RateLimiter](agent.py#L218), [Prompt](agent.py#L319), [Challenge](agent.py#L515), [Vocab](agent.py#L530), [JsonModel](agent.py#L541), [SubQuery](agent.py#L602), [VoucherOption](agent.py#L624), [QueryInfo](agent.py#L633), [SearchOption](agent.py#L641), [Product](agent.py#L703), [Weight](agent.py#L796), [MiscUtil](agent.py#L836), [ProxyUtil](agent.py#L927), [EngineUtil](agent.py#L1058) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3363), `/search/view_product_information` (line 300), `/inference/chat/completions` (line 2167).

Observed model literals: `deepseek/deepseek-chat-v3.1` (line 65), `deepseek/deepseek-chat-v3-0324` (line 65), `google/gemma-4-31b-it` (line 65), `deepseek/deepseek-v3.2` (line 66).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-chat-v3.1, line 65](agent.py#L65); [deepseek/deepseek-chat-v3-0324, line 65](agent.py#L65); [google/gemma-4-31b-it, line 65](agent.py#L65); [deepseek/deepseek-v3.2, line 66](agent.py#L66).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_tool_retry_sleep, line 263](agent.py#L263); [_respect_tool_gap, line 256](agent.py#L256); [acquire, line 244](agent.py#L244); [callApi, line 3568](agent.py#L3568); [voucherCallApi, line 6547](agent.py#L6547); [acquire, line 10964](agent.py#L10964); [acquire, line 11456](agent.py#L11456); [acquire, line 11778](agent.py#L11778).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_ground_term_in_product, line 1343](agent.py#L1343); [_ground_term_in_product, line 1351](agent.py#L1351); [P__pl2_llm_cycle_models_until, line 12163](agent.py#L12163); [P__pl2_rank_candidates, line 12183](agent.py#L12183); [P__pl2_product_final_judge_over_top, line 12196](agent.py#L12196); [promptfy_price, line 1266](agent.py#L1266); [add_tool_result, line 1379](agent.py#L1379); [__probe_unlisted__, line 2138](agent.py#L2138).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3363](agent.py#L3363); [/search/view_product_information, line 300](agent.py#L300).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_may_run_product_probe, line 188](agent.py#L188); [_build_hyde_probe_query, line 191](agent.py#L191); [__probe_unlisted__, line 2135](agent.py#L2135); [__broaden_product_probes__, line 2820](agent.py#L2820); [productProbeTimeOk, line 4291](agent.py#L4291); [productVerificationProbe, line 4378](agent.py#L4378); [catalogProbeIngestFind, line 4430](agent.py#L4430); [probeEdges, line 7373](agent.py#L7373).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
