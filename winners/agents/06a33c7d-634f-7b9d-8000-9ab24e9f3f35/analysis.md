# radiant — version 1

Version: `06a33c7d-634f-7b9d-8000-9ab24e9f3f35`. SHA-256: `66ec766a89fff35004a9c6f9aabbcfb791c466f3d7282f17b3947cddd673f3d9`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,405 lines, 434 function/method definitions and 43 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6404](agent.py#L6404).

Class structure: [BibiModelCatalog](agent.py#L31), [PrismModelLattice](agent.py#L66), [PrismInferenceProfileSnapshot](agent.py#L98), [PrismChatRelay](agent.py#L111), [LotusIngressProbe](agent.py#L141), [LotusTelemetryLattice](agent.py#L146), [HelixLexiconRegistry](agent.py#L190), [HelixRuntimeManifest](agent.py#L207), [HelixConstantBridge](agent.py#L259), [PrismAuditTape](agent.py#L338), [_EventStore](agent.py#L409), [PrismThrottleCoordinator](agent.py#L436), [PrismTransportEnvelope](agent.py#L475), [BibiOpenRouterProfile](agent.py#L515), [BibiInferenceSession](agent.py#L528), [BibiToolGateway](agent.py#L539) (first 16 classes).

Observed service route literals: `/search/find_product` (line 211), `/inference/chat/completions` (line 873), `/search/view_product_information` (line 4780).

Observed model literals: `google/gemma-4-31B-turbo-TEE` (line 4632), `deepseek-ai/DeepSeek-V3.1-TEE` (line 4634), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 4636), `deepseek/deepseek-v3.2` (line 40), `deepseek/deepseek-chat-v3.1` (line 41), `google/gemma-4-31b-it` (line 42), `openai/gpt-oss-120b` (line 43).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [google/gemma-4-31B-turbo-TEE, line 4632](agent.py#L4632); [deepseek-ai/DeepSeek-V3.1-TEE, line 4634](agent.py#L4634); [deepseek-ai/DeepSeek-V3-0324-TEE, line 4636](agent.py#L4636); [deepseek/deepseek-v3.2, line 40](agent.py#L40); [deepseek/deepseek-chat-v3.1, line 41](agent.py#L41); [google/gemma-4-31b-it, line 42](agent.py#L42); [openai/gpt-oss-120b, line 43](agent.py#L43).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_throttle, line 127](agent.py#L127); [acquire, line 470](agent.py#L470); [_call_api, line 1101](agent.py#L1101); [block_until_slot, line 4610](agent.py#L4610); [run_tool, line 4616](agent.py#L4616); [cycle_llm_models_until_success, line 4735](agent.py#L4735); [_call_api, line 1113](agent.py#L1113); [run_tool, line 4627](agent.py#L4627).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_alt_host_probe, line 852](agent.py#L852); [_alt_host_model_pick, line 880](agent.py#L880); [_alt_hp_probe, line 6323](agent.py#L6323); [_alt_hp_model_pick, line 6351](agent.py#L6351); [complete, line 134](agent.py#L134); [_enrich_listings, line 1232](agent.py#L1232); [_safe_score, line 1710](agent.py#L1710); [_m_top_alternatives_for_narration, line 1833](agent.py#L1833).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 211](agent.py#L211); [/search/view_product_information, line 4780](agent.py#L4780).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_alt_host_probe, line 844](agent.py#L844); [score_listing_attribute_overlap, line 5200](agent.py#L5200); [measure_constraint_attribute_coverage, line 5643](agent.py#L5643); [single_product_probe_phase_has_time, line 5724](agent.py#L5724); [run_fast_accept_verification_probe, line 5837](agent.py#L5837); [_alt_hp_probe, line 6316](agent.py#L6316); [probe_payload, line 150](agent.py#L150); [_attr_score, line 1357](agent.py#L1357).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
