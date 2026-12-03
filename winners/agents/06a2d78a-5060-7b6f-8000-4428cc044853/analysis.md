# G2 — version 3

Version: `06a2d78a-5060-7b6f-8000-4428cc044853`. SHA-256: `54b281da40bb07c95b0b71fba0841f199b14ab8b010787c42da04d6637eea3d4`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 5,157 lines, 386 function/method definitions and 42 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1326](agent.py#L1326).

Class structure: [BestScaffoldVault](agent.py#L38), [BestLatticeProbe](agent.py#L109), [BestEchoRegistry](agent.py#L144), [BestPhaseStencil](agent.py#L172), [KokoOpenRouterModelResolver](agent.py#L226), [_koko_AgentBenchSettings](agent.py#L249), [BestRateWindowKit](agent.py#L359), [BestProxyAuditLedger](agent.py#L391), [BestNormKit](agent.py#L498), [BestProductIdentityKit](agent.py#L577), [BestModelChainRegistry](agent.py#L614), [BestVoucherMathEngine](agent.py#L637), [BestListingAuditKit](agent.py#L701), [KokoProxyRoundtripJournal](agent.py#L751), [_koko_RequestPacingGate](agent.py#L770), [_koko_InstrumentedProxyClient](agent.py#L795) (first 16 classes).

Observed service route literals: `/search/find_product` (line 253), `/search/view_product_information` (line 874), `/inference/chat/completions` (line 1437).

Observed model literals: `deepseek/deepseek-v3.2` (line 223), `google/gemma-4-31b-it` (line 223), `deepseek/deepseek-chat-v3.1` (line 223).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 223](agent.py#L223); [google/gemma-4-31b-it, line 223](agent.py#L223); [deepseek/deepseek-chat-v3.1, line 223](agent.py#L223).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [koko_acquire, line 792](agent.py#L792); [_koko_sleep_catalog_inter_call_gap, line 3503](agent.py#L3503); [_koko_invoke_tool_with_backoff_retries, line 4740](agent.py#L4740).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_koko_safe_blended_match_score, line 5124](agent.py#L5124).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 253](agent.py#L253); [/search/view_product_information, line 874](agent.py#L874).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__getattr__, line 801](agent.py#L801); [koko_is_probe_deadline_open, line 1048](agent.py#L1048); [_koko_run_fast_accept_probe, line 3274](agent.py#L3274); [_koko_probe_price_band_boundary_hits, line 3581](agent.py#L3581); [_koko_probe_price_edges_for_requirement, line 3585](agent.py#L3585); [_koko_probe_price_edges_within_store, line 3604](agent.py#L3604); [_koko_probe_phase_within_deadline, line 3676](agent.py#L3676); [_koko_extra_probe_queries_for_requirement, line 3680](agent.py#L3680).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
